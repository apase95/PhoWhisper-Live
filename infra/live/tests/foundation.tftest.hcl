mock_provider "aws" {}

override_data {
  target = data.aws_caller_identity.current
  values = { account_id = "123456789012" }
}

override_data {
  target = data.aws_availability_zones.available
  values = { names = ["ap-southeast-1a", "ap-southeast-1b"] }
}

override_resource {
  target = aws_cloudfront_distribution.site
  values = { domain_name = "d123example.cloudfront.net", arn = "arn:aws:cloudfront::123456789012:distribution/EEXAMPLE" }
}

run "private_pilot_foundation" {
  command = plan
  assert {
    condition     = aws_s3_bucket_public_access_block.site.block_public_policy && aws_s3_bucket_public_access_block.site.restrict_public_buckets
    error_message = "Static origin bucket must block public access."
  }
  assert {
    condition     = aws_cognito_user_pool.pilot.admin_create_user_config[0].allow_admin_create_user_only && !aws_cognito_user_pool_client.browser.generate_secret && toset(aws_cognito_user_pool_client.browser.allowed_oauth_flows) == toset(["code"])
    error_message = "Pilot must be invite-only and use a public authorization code client."
  }
  assert {
    condition     = alltrue([for subnet in concat(aws_subnet.public, aws_subnet.private) : !subnet.map_public_ip_on_launch]) && length(aws_subnet.private) == 2
    error_message = "The network needs two private subnets and no automatic public workload addresses."
  }
  assert {
    condition     = aws_ecr_repository.live.image_tag_mutability == "IMMUTABLE" && aws_cloudfront_distribution.site.default_cache_behavior[0].viewer_protocol_policy == "redirect-to-https"
    error_message = "Image tags must be immutable and the site must require HTTPS."
  }
}
