# Payment application in two availability zones: load balancer, application servers, database.
# Checked with "terraform validate", "terraform test" (simulated provider) and checkov. NOT applied to a real account.
terraform {
  required_version = ">= 1.7"
  required_providers { aws = { source = "hashicorp/aws", version = "~> 5.80" } }
}

provider "aws" {
  region = var.region
  default_tags { tags = { project = var.name, environment = var.environment, owner = var.owner, managed-by = "terraform" } } # the base of every cost report
}

locals {
  zones = slice(data.aws_availability_zones.this.names, 0, 2)
  prod  = var.environment == "prod"
}

data "aws_availability_zones" "this" { state = "available" }

# ---- Network: public (only the load balancer), app (no public address), data (no way to the internet) ----
resource "aws_vpc" "this" {
  cidr_block           = var.cidr
  enable_dns_hostnames = true
}

resource "aws_subnet" "this" {
  for_each          = { for i, p in setproduct(["public", "app", "data"], [0, 1]) : "${p[0]}-${p[1]}" => { tier = p[0], zone = local.zones[p[1]], n = i } }
  vpc_id            = aws_vpc.this.id
  availability_zone = each.value.zone
  cidr_block        = cidrsubnet(var.cidr, 8, each.value.n)
  tags              = { Name = "${var.name}-${each.key}", tier = each.value.tier }
}

resource "aws_internet_gateway" "this" { vpc_id = aws_vpc.this.id }

resource "aws_eip" "nat" {
  count  = local.prod ? 2 : 1 # one per zone in production, one in test: a decision about cost and risk
  domain = "vpc"
}

resource "aws_nat_gateway" "this" {
  count         = length(aws_eip.nat)
  allocation_id = aws_eip.nat[count.index].id
  subnet_id     = aws_subnet.this["public-${count.index}"].id
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.this.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.this.id
  }
}

resource "aws_route_table" "app" {
  count  = 2
  vpc_id = aws_vpc.this.id
  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.this[local.prod ? count.index : 0].id
  }
}

resource "aws_route_table_association" "this" {
  for_each       = { for k, s in aws_subnet.this : k => s if !startswith(k, "data") }
  subnet_id      = each.value.id
  route_table_id = startswith(each.key, "public") ? aws_route_table.public.id : aws_route_table.app[tonumber(split("-", each.key)[1])].id
}

# ---- Firewall rules refer to groups, not to addresses: internet -> lb -> app -> db ----
resource "aws_security_group" "this" {
  for_each    = toset(["lb", "app", "db"])
  name        = "${var.name}-${each.key}"
  description = "${each.key} of ${var.name}"
  vpc_id      = aws_vpc.this.id
}

resource "aws_vpc_security_group_ingress_rule" "https" {
  security_group_id = aws_security_group.this["lb"].id
  description       = "customers"
  cidr_ipv4         = "0.0.0.0/0"
  from_port         = 443
  to_port           = 443
  ip_protocol       = "tcp"
}

resource "aws_vpc_security_group_ingress_rule" "chain" {
  for_each                     = { app = { from = "lb", port = 8085 }, db = { from = "app", port = 5432 } }
  security_group_id            = aws_security_group.this[each.key].id
  referenced_security_group_id = aws_security_group.this[each.value.from].id
  description                  = "${each.value.from} to ${each.key}"
  from_port                    = each.value.port
  to_port                      = each.value.port
  ip_protocol                  = "tcp"
}

resource "aws_vpc_security_group_egress_rule" "chain" {
  for_each                     = { lb = { to = "app", port = 8085 }, app = { to = "db", port = 5432 } }
  security_group_id            = aws_security_group.this[each.key].id
  referenced_security_group_id = aws_security_group.this[each.value.to].id
  description                  = "${each.key} to ${each.value.to}"
  from_port                    = each.value.port
  to_port                      = each.value.port
  ip_protocol                  = "tcp"
}

resource "aws_vpc_security_group_egress_rule" "app_https" {
  security_group_id = aws_security_group.this["app"].id
  description       = "partner APIs and AWS services"
  cidr_ipv4         = "0.0.0.0/0"
  from_port         = 443
  to_port           = 443
  ip_protocol       = "tcp"
}

# ---- Load balancer ----
resource "aws_lb" "this" {
  name                       = var.name
  load_balancer_type         = "application"
  security_groups            = [aws_security_group.this["lb"].id]
  subnets                    = [aws_subnet.this["public-0"].id, aws_subnet.this["public-1"].id]
  drop_invalid_header_fields = true
  enable_deletion_protection = local.prod
}

resource "aws_lb_target_group" "this" {
  name                 = var.name
  port                 = 8085
  protocol             = "HTTP"
  vpc_id               = aws_vpc.this.id
  deregistration_delay = 30
  health_check { path = "/health/ready" }
}

resource "aws_lb_listener" "https" {
  load_balancer_arn = aws_lb.this.arn
  port              = 443
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-TLS13-1-2-2021-06"
  certificate_arn   = var.certificate_arn
  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.this.arn
  }
}

# ---- Application servers: no SSH port, no fixed keys. Access with Session Manager, rights through a role ----
resource "aws_iam_role" "app" {
  name               = "${var.name}-app"
  assume_role_policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Action = "sts:AssumeRole", Principal = { Service = "ec2.amazonaws.com" } }] })
}

resource "aws_iam_role_policy_attachment" "ssm" {
  role       = aws_iam_role.app.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore"
}

resource "aws_iam_role_policy" "secret" {
  name   = "read-own-database-secret"
  role   = aws_iam_role.app.id
  policy = jsonencode({ Version = "2012-10-17", Statement = [{ Effect = "Allow", Action = "secretsmanager:GetSecretValue", Resource = aws_db_instance.this.master_user_secret[0].secret_arn }] })
}

resource "aws_iam_instance_profile" "app" {
  name = "${var.name}-app"
  role = aws_iam_role.app.name
}

resource "aws_launch_template" "app" {
  name_prefix            = "${var.name}-"
  image_id               = var.image_id # your own hardened image. x86-64 and ARM64 images are different
  instance_type          = var.instance_type
  vpc_security_group_ids = [aws_security_group.this["app"].id]
  iam_instance_profile { arn = aws_iam_instance_profile.app.arn }
  metadata_options { http_tokens = "required" } # IMDSv2: protects the role against request forgery (SSRF)
  block_device_mappings {
    device_name = "/dev/sda1"
    ebs { encrypted = true }
  }
}

resource "aws_autoscaling_group" "app" {
  name                = var.name
  min_size            = 2
  max_size            = var.max_servers
  vpc_zone_identifier = [aws_subnet.this["app-0"].id, aws_subnet.this["app-1"].id]
  target_group_arns   = [aws_lb_target_group.this.arn]
  health_check_type   = "ELB"
  launch_template {
    id      = aws_launch_template.app.id
    version = aws_launch_template.app.latest_version
  }
  instance_refresh { strategy = "Rolling" }
  tag {
    key                 = "Name"
    value               = "${var.name}-app"
    propagate_at_launch = true
  }
}

resource "aws_autoscaling_policy" "cpu" {
  name                   = "cpu-55"
  autoscaling_group_name = aws_autoscaling_group.app.name
  policy_type            = "TargetTrackingScaling"
  target_tracking_configuration {
    target_value = 55
    predefined_metric_specification { predefined_metric_type = "ASGAverageCPUUtilization" }
  }
}

# ---- Database ----
resource "aws_db_subnet_group" "this" {
  name       = var.name
  subnet_ids = [aws_subnet.this["data-0"].id, aws_subnet.this["data-1"].id]
}

resource "aws_db_instance" "this" {
  identifier                          = var.name
  engine                              = "postgres"
  engine_version                      = "16"
  instance_class                      = var.db_class
  allocated_storage                   = 100
  max_allocated_storage               = 500
  storage_encrypted                   = true
  username                            = "wallet_admin"
  manage_master_user_password         = true # AWS creates the password. It is in no file and not in the state
  multi_az                            = local.prod
  db_subnet_group_name                = aws_db_subnet_group.this.name
  vpc_security_group_ids              = [aws_security_group.this["db"].id]
  backup_retention_period             = local.prod ? 35 : 7
  copy_tags_to_snapshot               = true
  auto_minor_version_upgrade          = true
  performance_insights_enabled        = true
  iam_database_authentication_enabled = true
  enabled_cloudwatch_logs_exports     = ["postgresql"]
  deletion_protection                 = local.prod
  skip_final_snapshot                 = !local.prod
  final_snapshot_identifier           = "${var.name}-final"
}

# ---- Cost: an e-mail at 80 % of the budget, as forecast ----
resource "aws_budgets_budget" "this" {
  name         = var.name
  budget_type  = "COST"
  limit_amount = var.monthly_budget_usd
  limit_unit   = "USD"
  time_unit    = "MONTHLY"
  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 80
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = [var.owner]
  }
}
