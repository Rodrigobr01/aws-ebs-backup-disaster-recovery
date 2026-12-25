variable "region" {
  type    = string
  default = "us-west-2"
}
variable "availability_zone" {
  type    = string
  default = "us-west-2a"
}
variable "deploy" {
  description = "Explicit opt-in: resources can incur charges."
  type        = bool
  default     = false
}
variable "cost_acknowledgment" {
  type      = string
  default   = ""
  sensitive = true
}
variable "volume_type" {
  type    = string
  default = "gp3"
  validation {
    condition     = contains(["gp2", "gp3"], var.volume_type)
    error_message = "Use gp2 or gp3."
  }
}
variable "data_size_gib" {
  type    = number
  default = 1
  validation {
    condition     = var.data_size_gib >= 1 && var.data_size_gib <= 10 && floor(var.data_size_gib) == var.data_size_gib
    error_message = "Academic volume must be an integer between 1 and 10 GiB."
  }
}
