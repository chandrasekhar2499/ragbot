module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "~> 5.0"

  name            = "${var.app_name}-vpc"
  cidr            = "10.0.0.0/16"
  azs             = ["${var.aws_region}a", "${var.aws_region}b"]
  private_subnets = ["10.0.1.0/24", "10.0.2.0/24"]
  public_subnets  = ["10.0.101.0/24", "10.0.102.0/24"]

  enable_nat_gateway = true
  single_nat_gateway = true

  public_subnet_tags = { "kubernetes.io/role/elb" = 1 }
  private_subnet_tags = { "kubernetes.io/role/internal-elb" = 1 }
}

module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 20.0"

  cluster_name    = "${var.app_name}-eks"
  cluster_version = var.cluster_version

  cluster_endpoint_public_access = true

  vpc_id     = module.vpc.vpc_id
  subnet_ids = concat(module.vpc.private_subnets, module.vpc.public_subnets)

  eks_managed_node_groups = {
    default = {
      instance_types = var.node_instance_types
      min_size       = var.min_size
      max_size       = var.max_size
      desired_size   = var.desired_size
    }
  }

  enable_cluster_creator_admin_permissions = true
}

# ECR repo for the app image
resource "aws_ecr_repository" "app" {
  name = "${var.app_name}"
  image_scanning_configuration { scan_on_push = true }
  force_delete = true
}

# Kube + Helm providers (auth to cluster)
provider "kubernetes" {
  host                   = module.eks.cluster_endpoint
  cluster_ca_certificate = base64decode(module.eks.cluster_certificate_authority_data)

  exec {
    api_version = "client.authentication.k8s.io/v1beta1"
    command     = "aws"
    args        = ["eks", "get-token", "--cluster-name", module.eks.cluster_name]
  }
}

provider "helm" {
  kubernetes {
    host                   = module.eks.cluster_endpoint
    cluster_ca_certificate = base64decode(module.eks.cluster_certificate_authority_data)
    exec {
      api_version = "client.authentication.k8s.io/v1beta1"
      command     = "aws"
      args        = ["eks", "get-token", "--cluster-name", module.eks.cluster_name]
    }
  }
}

# Secret for OpenAI API key
resource "kubernetes_secret" "openai" {
  metadata {
    name = "rag-openai"
  }
  data = {
    OPENAI_API_KEY = var.openai_api_key
  }
  type = "Opaque"
}

# Deploy Helm chart
resource "helm_release" "rag" {
  name       = "rag-streamlit"
  chart      = "${path.module}/../deploy/chart"
  namespace  = "default"
  wait       = true
  timeout    = 600

  values = [yamlencode({
    replicaCount = 2
    image = {
      repository = aws_ecr_repository.app.repository_url
      tag        = var.image_tag
      pullPolicy = "IfNotPresent"
    }
    secrets = {
      openaiSecretName = kubernetes_secret.openai.metadata[0].name
    }
  })]

  depends_on = [kubernetes_secret.openai]
}

# Fetch service to output address
data "kubernetes_service" "rag" {
  metadata {
    name      = "rag-streamlit"
    namespace = "default"
  }
  depends_on = [helm_release.rag]
}
