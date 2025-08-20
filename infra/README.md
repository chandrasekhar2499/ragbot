# Terraform — EKS + ECR + Helm

## Usage
```bash
cd infra
terraform init
terraform apply -auto-approve \
  -var 'image_tag=YOUR_TAG' \
  -var 'openai_api_key=sk-...' \
  -var 'aws_region=us-west-2'
```

Outputs include the `service_hostname` for your LoadBalancer.
