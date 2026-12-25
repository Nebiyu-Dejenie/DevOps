# terraform test: checks the design with a simulated provider. No account, no costs.
mock_provider "aws" {
  mock_data "aws_availability_zones" { defaults = { names = ["zone-a", "zone-b", "zone-c"] } }
  mock_resource "aws_db_instance" { defaults = { master_user_secret = [{ secret_arn = "arn:aws:secretsmanager:eu-central-1:111122223333:secret:x", kms_key_id = "k", secret_status = "active" }] } }
  mock_resource "aws_launch_template" { defaults = { id = "lt-0123456789abcdef0", latest_version = 1 } }
  mock_resource "aws_iam_instance_profile" { defaults = { arn = "arn:aws:iam::111122223333:instance-profile/x" } }
  mock_resource "aws_lb_target_group" { defaults = { arn = "arn:aws:elasticloadbalancing:eu-central-1:111122223333:targetgroup/x/0123456789abcdef" } }
  mock_resource "aws_lb" { defaults = { arn = "arn:aws:elasticloadbalancing:eu-central-1:111122223333:loadbalancer/app/x/0123456789abcdef" } }
}
variables {
  owner           = "platform@bank.lab"
  certificate_arn = "arn:aws:acm:eu-central-1:111122223333:certificate/00000000-0000-0000-0000-000000000000"
  image_id        = "ami-0123456789abcdef0"
}
run "production_survives_a_zone" {
  variables { environment = "prod" }
  assert {
    condition     = aws_db_instance.this.multi_az && aws_db_instance.this.deletion_protection && aws_db_instance.this.backup_retention_period == 35
    error_message = "The production database needs a second zone, deletion protection and 35 days of backup."
  }
  assert {
    condition     = length(aws_nat_gateway.this) == 2 && aws_autoscaling_group.app.min_size >= 2
    error_message = "Production needs two of everything."
  }
  assert {
    condition     = !contains(keys(aws_route_table_association.this), "data-0")
    error_message = "The database network must not have a route to the internet."
  }
}
run "test_environment_is_cheap" {
  variables { environment = "test" }
  assert {
    condition     = !aws_db_instance.this.multi_az && length(aws_nat_gateway.this) == 1
    error_message = "The test environment must not cost as much as production."
  }
}
run "wrong_environment_is_refused" {
  command = plan
  variables { environment = "production" }
  expect_failures = [var.environment]
}
