# RAG Streamlit + FAISS — K8s + Terraform + GitHub Actions

Everything you need:
- **Streamlit app** (single service)
- **Dockerfile**
- **Helm chart** (replicas=2, LoadBalancer service)
- **Terraform** to provision AWS **EKS**, **VPC**, **ECR**, and deploy Helm
- **GitHub Actions** to build & push to ECR and apply Terraform

## One-time setup
1) Create an AWS IAM role your GitHub repo can assume via OIDC. Grant permissions for:
   - ECR (push/pull)
   - EKS (create/read)
   - EC2/VPC/IAM (for EKS & VPC via Terraform)
2) In your repo **Secrets/Variables**:
   - `AWS_ROLE_TO_ASSUME` — the role ARN
   - `OPENAI_API_KEY` — your key

## Local test
```bash
docker build -t rag:dev .
docker run --rm -p 8501:8501 -e OPENAI_API_KEY=sk-... rag:dev
# open http://localhost:8501
```

## CI/CD
Push to `main`:
- Builds & pushes image to **ECR** (`APP_NAME`).
- Runs Terraform: provisions **EKS** + **ECR** (if first run) and deploys Helm with the new image tag.
- Output `service_hostname` shows your external address.

## Customize
- Helm values: `deploy/chart/values.yaml`
- Terraform variables: `infra/variables.tf`
- Region/name: Adjust in workflow `env:`.
