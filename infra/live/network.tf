# Address space only. No NAT, public workload, listener, or ECS task is created.
resource "aws_vpc" "live" {
  cidr_block           = "10.42.0.0/16"
  enable_dns_support   = true
  enable_dns_hostnames = true
}

resource "aws_internet_gateway" "live" { vpc_id = aws_vpc.live.id }

resource "aws_subnet" "public" {
  count                   = 2
  vpc_id                  = aws_vpc.live.id
  availability_zone       = data.aws_availability_zones.available.names[count.index]
  cidr_block              = cidrsubnet(aws_vpc.live.cidr_block, 8, count.index)
  map_public_ip_on_launch = false
}

resource "aws_subnet" "private" {
  count                   = 2
  vpc_id                  = aws_vpc.live.id
  availability_zone       = data.aws_availability_zones.available.names[count.index]
  cidr_block              = cidrsubnet(aws_vpc.live.cidr_block, 8, count.index + 2)
  map_public_ip_on_launch = false
}

resource "aws_route_table" "public" {
  vpc_id = aws_vpc.live.id
  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.live.id
  }
}

resource "aws_route_table_association" "public" {
  count          = 2
  subnet_id      = aws_subnet.public[count.index].id
  route_table_id = aws_route_table.public.id
}

output "private_subnet_ids" { value = aws_subnet.private[*].id }
output "public_subnet_ids" { value = aws_subnet.public[*].id }
output "web_bucket" { value = aws_s3_bucket.site.id }
output "web_url" { value = "https://${aws_cloudfront_distribution.site.domain_name}" }
output "repository_url" { value = aws_ecr_repository.live.repository_url }
output "cognito_issuer" { value = "https://${aws_cognito_user_pool.pilot.endpoint}" }
output "cognito_browser_client_id" { value = aws_cognito_user_pool_client.browser.id }
