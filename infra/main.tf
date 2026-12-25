resource "terraform_data" "cost_guard" {
  lifecycle {
    precondition {
      condition     = !var.deploy || var.cost_acknowledgment == "I_ACCEPT_AWS_CHARGES"
      error_message = "Deployment requires explicit acknowledgment of possible AWS charges."
    }
    precondition {
      condition     = startswith(var.availability_zone, var.region)
      error_message = "Availability zone must belong to the selected region."
    }
  }
}
module "network" {
  count             = var.deploy ? 1 : 0
  source            = "./modules/network"
  availability_zone = var.availability_zone
  depends_on        = [terraform_data.cost_guard]
}
module "compute" {
  count     = var.deploy ? 1 : 0
  source    = "./modules/compute"
  subnet_id = module.network[0].subnet_id
  vpc_id    = module.network[0].vpc_id
}
module "storage" {
  count             = var.deploy ? 1 : 0
  source            = "./modules/storage"
  availability_zone = var.availability_zone
  instance_id       = module.compute[0].instance_id
  volume_type       = var.volume_type
  size              = var.data_size_gib
}
module "monitoring" {
  count       = var.deploy ? 1 : 0
  source      = "./modules/monitoring"
  instance_id = module.compute[0].instance_id
}
