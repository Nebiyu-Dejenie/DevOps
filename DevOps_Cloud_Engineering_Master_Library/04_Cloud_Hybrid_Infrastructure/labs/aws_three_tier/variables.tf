variable "name" { default = "wallet" }
variable "region" { default = "eu-central-1" }
variable "environment" {
  type = string
  validation {
    condition     = contains(["test", "prod"], var.environment)
    error_message = "Use test or prod."
  }
}
variable "owner" { description = "E-mail address of the responsible team" }
variable "cidr" { default = "10.40.0.0/16" }
variable "certificate_arn" { type = string }
variable "image_id" { type = string }
variable "instance_type" { default = "t3.small" }
variable "db_class" { default = "db.t3.medium" }
variable "max_servers" { default = 6 }
variable "monthly_budget_usd" { default = "400" }

output "address" { value = aws_lb.this.dns_name }
