terraform {
  required_providers {
    local  = { source = "hashicorp/local" }
    random = { source = "hashicorp/random" }
    tls    = { source = "hashicorp/tls" }
  }
}

variable "name" { type = string }
variable "servers" { type = list(string) }
variable "port" { type = number }
variable "log_days" { type = number }
variable "out_dir" { type = string }

variable "min_prod_servers" {
  type    = number
  default = 2
}

resource "random_password" "callback" {
  length  = 32
  special = false
}

resource "tls_private_key" "web" { algorithm = "ECDSA" }

resource "tls_self_signed_cert" "web" { # lab only: production uses the company CA or ACME
  private_key_pem       = tls_private_key.web.private_key_pem
  validity_period_hours = 720
  early_renewal_hours   = 168
  allowed_uses          = ["server_auth", "digital_signature"]
  dns_names             = ["wallet-${var.name}.bank.lab"]
  subject { common_name = "wallet-${var.name}.bank.lab" }
}

resource "local_file" "inventory" {
  filename        = "${var.out_dir}/inventory.ini"
  file_permission = "0644"
  content         = templatefile("${path.module}/inventory.tftpl", { name = var.name, servers = var.servers, port = var.port, log_days = var.log_days })

  lifecycle {
    precondition {
      condition     = var.name != "prod" || length(var.servers) >= var.min_prod_servers
      error_message = "prod needs at least ${var.min_prod_servers} servers, so that one can fail."
    }
  }
}

resource "local_sensitive_file" "secret" {
  filename        = "${var.out_dir}/callback_secret"
  file_permission = "0600"
  content         = random_password.callback.result
}

resource "local_file" "cert" {
  filename        = "${var.out_dir}/web.crt"
  file_permission = "0644"
  content         = tls_self_signed_cert.web.cert_pem
}

output "inventory" { value = local_file.inventory.filename }
output "server_count" { value = length(var.servers) }
