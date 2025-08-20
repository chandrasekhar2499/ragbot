output "cluster_name" { value = module.eks.cluster_name }
output "ecr_repository_url" { value = aws_ecr_repository.app.repository_url }
output "service_hostname" {
  value = try(data.kubernetes_service.rag.status[0].load_balancer_ingress[0].hostname, "")
}
