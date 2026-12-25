module "environment" {
  source   = "./modules/environment"
  for_each = var.environments

  name     = each.key
  servers  = each.value.servers
  port     = each.value.port
  log_days = each.value.log_days
  out_dir  = "${path.root}/out/${each.key}"
}

output "inventories" { value = { for k, m in module.environment : k => m.inventory } }
