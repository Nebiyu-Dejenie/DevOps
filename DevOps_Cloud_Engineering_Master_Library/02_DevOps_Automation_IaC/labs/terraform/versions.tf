terraform {
  required_version = ">= 1.7"
  required_providers {
    local  = { source = "hashicorp/local", version = "~> 2.5" }
    random = { source = "hashicorp/random", version = "~> 3.6" }
    tls    = { source = "hashicorp/tls", version = "~> 4.0" }
  }
  # For a team, keep the state remote, encrypted and locked, for example:
  # backend "s3" { bucket = "..." key = "wallet/lab.tfstate" region = "..." encrypt = true use_lockfile = true }
}
