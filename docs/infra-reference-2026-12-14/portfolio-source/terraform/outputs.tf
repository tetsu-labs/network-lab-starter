output "vpc_id" {
  description = "Created VPC ID"
  value       = aws_vpc.main.id
}

output "web_instance_id" {
  description = "EC2 instance ID"
  value       = aws_instance.web.id
}

output "web_public_ip" {
  description = "Public IP address of web instance"
  value       = aws_instance.web.public_ip
}

output "web_url" {
  description = "HTTP URL for testing"
  value       = "http://${aws_instance.web.public_ip}"
}
