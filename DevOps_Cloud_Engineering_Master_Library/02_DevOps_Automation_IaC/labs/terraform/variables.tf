variable "environments" {
  description = "One entry per environment. No cloud account is needed: this lab writes files."
  type        = map(object({ servers = list(string), port = optional(number, 8085), log_days = optional(number, 7) }))
  default = {
    test = { servers = ["192.0.2.11"] }
    prod = { servers = ["192.0.2.21", "192.0.2.22"], log_days = 90 }
  }
  validation {
    condition     = alltrue([for e in var.environments : length(e.servers) > 0])
    error_message = "Each environment needs at least one server."
  }
}
