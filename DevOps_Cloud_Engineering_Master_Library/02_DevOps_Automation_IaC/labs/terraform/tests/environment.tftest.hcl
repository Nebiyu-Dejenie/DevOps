run "defaults_are_good" {
  command = plan
  assert {
    condition     = module.environment["prod"].server_count == 2
    error_message = "prod must have two servers"
  }
}

run "one_prod_server_is_refused" {
  command = plan
  module { source = "./modules/environment" }
  variables {
    name     = "prod"
    servers  = ["192.0.2.21"]
    port     = 8085
    log_days = 90
    out_dir  = "./out/unit"
  }
  expect_failures = [local_file.inventory]
}
