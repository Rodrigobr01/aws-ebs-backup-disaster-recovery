mock_provider "aws" {}
run "default_no_cloud_resources" {
  command = plan
  assert {
    condition     = length(module.network) + length(module.compute) + length(module.storage) + length(module.monitoring) == 0
    error_message = "Default configuration must not deploy AWS resources."
  }
}
run "block_unapproved_deploy" {
  command = plan
  variables {
    deploy = true
  }
  expect_failures = [terraform_data.cost_guard]
}
run "block_invalid_zone" {
  command = plan
  variables {
    availability_zone = "eu-west-1a"
  }
  expect_failures = [terraform_data.cost_guard]
}
