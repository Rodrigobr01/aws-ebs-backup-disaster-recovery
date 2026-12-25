variable "instance_id" {
  type = string
}
resource "aws_cloudwatch_metric_alarm" "status" {
  alarm_name          = "ebs-dr-status-${var.instance_id}"
  alarm_description   = "EC2 status failure; inspect manually (no notification configured)"
  namespace           = "AWS/EC2"
  metric_name         = "StatusCheckFailed"
  statistic           = "Maximum"
  period              = 300
  evaluation_periods  = 2
  threshold           = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  treat_missing_data  = "missing"
  dimensions          = { InstanceId = var.instance_id }
}
