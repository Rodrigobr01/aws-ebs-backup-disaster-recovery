output "instance_id" {
  value = try(module.compute[0].instance_id, null)
}
output "data_volume_id" {
  value = try(module.storage[0].volume_id, null)
}
output "availability_zone" {
  value = var.availability_zone
}
