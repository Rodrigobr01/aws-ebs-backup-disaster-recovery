variable "availability_zone" {
  type = string
}
variable "instance_id" {
  type = string
}
variable "volume_type" {
  type = string
}
variable "size" {
  type = number
}
resource "aws_ebs_volume" "data" {
  availability_zone = var.availability_zone
  size              = var.size
  type              = var.volume_type
  encrypted         = true
  tags              = { Name = "My Volume", Purpose = "backup-source" }
}
resource "aws_volume_attachment" "data" {
  device_name = "/dev/sdf"
  volume_id   = aws_ebs_volume.data.id
  instance_id = var.instance_id
}
output "volume_id" {
  value = aws_ebs_volume.data.id
}
