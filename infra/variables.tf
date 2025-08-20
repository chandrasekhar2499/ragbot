variable "app_name" { type = string default = "rag-streamlit-faiss" }
variable "aws_region" { type = string default = "us-west-2" }
variable "cluster_version" { type = string default = "1.29" }
variable "node_instance_types" { type = list(string) default = ["t3.medium"] }
variable "min_size" { type = number default = 2 }
variable "max_size" { type = number default = 3 }
variable "desired_size" { type = number default = 2 }

variable "image_tag" { type = string description = "Docker image tag to deploy" }
variable "openai_api_key" { type = string sensitive = true }
