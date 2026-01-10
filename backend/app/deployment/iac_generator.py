"""
Infrastructure-as-Code (IaC) Generator.

Generates IaC configurations for Terraform, Kubernetes, Docker Compose,
and other infrastructure tools.
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional


class IaCPlatform(str, Enum):
    """Supported IaC platforms."""

    TERRAFORM = "terraform"
    KUBERNETES = "kubernetes"
    DOCKER_COMPOSE = "docker_compose"
    HELM = "helm"
    PULUMI = "pulumi"


class CloudProvider(str, Enum):
    """Cloud providers."""

    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"
    DIGITAL_OCEAN = "digitalocean"


@dataclass
class ServiceConfig:
    """Configuration for a service."""

    name: str
    image: str
    port: int
    environment: Dict[str, str] = field(default_factory=dict)
    volumes: List[str] = field(default_factory=list)
    replicas: int = 1
    cpu_limit: str = "500m"
    memory_limit: str = "512Mi"
    health_check_path: str = "/health"


@dataclass
class IaCConfig:
    """Configuration for Infrastructure-as-Code."""

    platform: IaCPlatform
    project_name: str
    services: List[ServiceConfig]
    cloud_provider: Optional[CloudProvider] = None
    region: str = "us-east-1"
    database: Optional[Dict[str, Any]] = None
    redis: bool = False
    load_balancer: bool = True
    ssl_enabled: bool = True
    domain: Optional[str] = None


class IaCGenerator:
    """
    Generates Infrastructure-as-Code configurations.
    """

    def generate(self, config: IaCConfig) -> Dict[str, str]:
        """
        Generate IaC configuration files.

        Args:
            config: IaC configuration

        Returns:
            Dictionary mapping file paths to file contents
        """
        if config.platform == IaCPlatform.TERRAFORM:
            return self._generate_terraform(config)
        elif config.platform == IaCPlatform.KUBERNETES:
            return self._generate_kubernetes(config)
        elif config.platform == IaCPlatform.DOCKER_COMPOSE:
            return self._generate_docker_compose(config)
        elif config.platform == IaCPlatform.HELM:
            return self._generate_helm(config)
        else:
            raise ValueError(f"Unsupported platform: {config.platform}")

    def _generate_terraform(self, config: IaCConfig) -> Dict[str, str]:
        """Generate Terraform configuration."""
        files = {}

        # Main configuration
        main_tf = self._generate_terraform_main(config)
        files["terraform/main.tf"] = main_tf

        # Variables
        variables_tf = self._generate_terraform_variables(config)
        files["terraform/variables.tf"] = variables_tf

        # Outputs
        outputs_tf = self._generate_terraform_outputs(config)
        files["terraform/outputs.tf"] = outputs_tf

        # Provider-specific configurations
        if config.cloud_provider == CloudProvider.AWS:
            files.update(self._generate_terraform_aws(config))
        elif config.cloud_provider == CloudProvider.GCP:
            files.update(self._generate_terraform_gcp(config))
        elif config.cloud_provider == CloudProvider.AZURE:
            files.update(self._generate_terraform_azure(config))

        return files

    def _generate_terraform_main(self, config: IaCConfig) -> str:
        """Generate Terraform main configuration."""
        provider_block = ""
        if config.cloud_provider == CloudProvider.AWS:
            provider_block = f"""
provider "aws" {{
  region = var.aws_region
}}
"""
        elif config.cloud_provider == CloudProvider.GCP:
            provider_block = f"""
provider "google" {{
  project = var.gcp_project_id
  region  = var.gcp_region
}}
"""
        elif config.cloud_provider == CloudProvider.AZURE:
            provider_block = f"""
provider "azurerm" {{
  features {{}}
}}
"""

        return f"""terraform {{
  required_version = ">= 1.0"

  required_providers {{
    {self._get_terraform_required_providers(config)}
  }}

  backend "s3" {{
    bucket = "{config.project_name}-terraform-state"
    key    = "terraform.tfstate"
    region = "{config.region}"
  }}
}}
{provider_block}

# Resources will be defined in separate files
"""

    def _generate_terraform_variables(self, config: IaCConfig) -> str:
        """Generate Terraform variables."""
        variables = f"""variable "project_name" {{
  description = "Project name"
  type        = string
  default     = "{config.project_name}"
}}

variable "environment" {{
  description = "Environment (dev, staging, prod)"
  type        = string
  default     = "prod"
}}
"""

        if config.cloud_provider == CloudProvider.AWS:
            variables += f"""
variable "aws_region" {{
  description = "AWS region"
  type        = string
  default     = "{config.region}"
}}
"""
        elif config.cloud_provider == CloudProvider.GCP:
            variables += f"""
variable "gcp_project_id" {{
  description = "GCP project ID"
  type        = string
}}

variable "gcp_region" {{
  description = "GCP region"
  type        = string
  default     = "{config.region}"
}}
"""

        if config.database:
            variables += """
variable "db_password" {
  description = "Database password"
  type        = string
  sensitive   = true
}
"""

        return variables

    def _generate_terraform_outputs(self, config: IaCConfig) -> str:
        """Generate Terraform outputs."""
        outputs = """# Outputs will be added based on resources created

output "application_url" {
  description = "Application URL"
  value       = "https://${var.project_name}.example.com"
}
"""
        return outputs

    def _generate_terraform_aws(self, config: IaCConfig) -> Dict[str, str]:
        """Generate AWS-specific Terraform files."""
        files = {}

        # ECS configuration
        ecs_tf = f"""# ECS Cluster
resource "aws_ecs_cluster" "main" {{
  name = "${{var.project_name}}-cluster"
}}

# ECS Task Definition
resource "aws_ecs_task_definition" "app" {{
  family                   = "${{var.project_name}}-task"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "256"
  memory                   = "512"

  container_definitions = jsonencode([
    {{
      name      = "${{var.project_name}}"
      image     = "{config.services[0].image if config.services else 'nginx:latest'}"
      cpu       = 256
      memory    = 512
      essential = true
      portMappings = [
        {{
          containerPort = {config.services[0].port if config.services else 80}
          hostPort      = {config.services[0].port if config.services else 80}
        }}
      ]
    }}
  ])
}}

# ECS Service
resource "aws_ecs_service" "main" {{
  name            = "${{var.project_name}}-service"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.app.arn
  desired_count   = {config.services[0].replicas if config.services else 1}
  launch_type     = "FARGATE"

  network_configuration {{
    subnets         = aws_subnet.private[*].id
    security_groups = [aws_security_group.ecs_tasks.id]
  }}

  load_balancer {{
    target_group_arn = aws_lb_target_group.app.arn
    container_name   = "${{var.project_name}}"
    container_port   = {config.services[0].port if config.services else 80}
  }}
}}
"""
        files["terraform/ecs.tf"] = ecs_tf

        # VPC configuration
        vpc_tf = """# VPC
resource "aws_vpc" "main" {
  cidr_block           = "10.0.0.0/16"
  enable_dns_hostnames = true
  enable_dns_support   = true

  tags = {
    Name = "${var.project_name}-vpc"
  }
}

# Internet Gateway
resource "aws_internet_gateway" "main" {
  vpc_id = aws_vpc.main.id

  tags = {
    Name = "${var.project_name}-igw"
  }
}

# Public Subnets
resource "aws_subnet" "public" {
  count             = 2
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.${count.index}.0/24"
  availability_zone = data.aws_availability_zones.available.names[count.index]

  map_public_ip_on_launch = true

  tags = {
    Name = "${var.project_name}-public-${count.index + 1}"
  }
}

# Private Subnets
resource "aws_subnet" "private" {
  count             = 2
  vpc_id            = aws_vpc.main.id
  cidr_block        = "10.0.${count.index + 10}.0/24"
  availability_zone = data.aws_availability_zones.available.names[count.index]

  tags = {
    Name = "${var.project_name}-private-${count.index + 1}"
  }
}

data "aws_availability_zones" "available" {
  state = "available"
}
"""
        files["terraform/vpc.tf"] = vpc_tf

        # Load Balancer
        if config.load_balancer:
            alb_tf = f"""# Application Load Balancer
resource "aws_lb" "main" {{
  name               = "${{var.project_name}}-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [aws_security_group.alb.id]
  subnets            = aws_subnet.public[*].id

  enable_deletion_protection = false
}}

# Target Group
resource "aws_lb_target_group" "app" {{
  name        = "${{var.project_name}}-tg"
  port        = {config.services[0].port if config.services else 80}
  protocol    = "HTTP"
  vpc_id      = aws_vpc.main.id
  target_type = "ip"

  health_check {{
    healthy_threshold   = 2
    interval            = 30
    protocol            = "HTTP"
    matcher             = "200"
    timeout             = 5
    path                = "{config.services[0].health_check_path if config.services else '/health'}"
    unhealthy_threshold = 2
  }}
}}

# ALB Listener
resource "aws_lb_listener" "http" {{
  load_balancer_arn = aws_lb.main.arn
  port              = "80"
  protocol          = "HTTP"

  default_action {{
    type             = "forward"
    target_group_arn = aws_lb_target_group.app.arn
  }}
}}

# Security Groups
resource "aws_security_group" "alb" {{
  name        = "${{var.project_name}}-alb-sg"
  description = "Allow inbound traffic to ALB"
  vpc_id      = aws_vpc.main.id

  ingress {{
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }}

  egress {{
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }}
}}

resource "aws_security_group" "ecs_tasks" {{
  name        = "${{var.project_name}}-ecs-tasks-sg"
  description = "Allow inbound traffic from ALB"
  vpc_id      = aws_vpc.main.id

  ingress {{
    from_port       = {config.services[0].port if config.services else 80}
    to_port         = {config.services[0].port if config.services else 80}
    protocol        = "tcp"
    security_groups = [aws_security_group.alb.id]
  }}

  egress {{
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }}
}}
"""
            files["terraform/alb.tf"] = alb_tf

        return files

    def _generate_kubernetes(self, config: IaCConfig) -> Dict[str, str]:
        """Generate Kubernetes manifests."""
        files = {}

        # Generate manifests for each service
        for service in config.services:
            # Deployment
            deployment = self._generate_k8s_deployment(service, config)
            files[f"k8s/{service.name}-deployment.yaml"] = deployment

            # Service
            svc = self._generate_k8s_service(service)
            files[f"k8s/{service.name}-service.yaml"] = svc

        # Ingress
        if config.load_balancer:
            ingress = self._generate_k8s_ingress(config)
            files["k8s/ingress.yaml"] = ingress

        # ConfigMap
        configmap = self._generate_k8s_configmap(config)
        files["k8s/configmap.yaml"] = configmap

        # Secrets (template)
        secrets = self._generate_k8s_secrets(config)
        files["k8s/secrets.yaml"] = secrets

        return files

    def _generate_k8s_deployment(self, service: ServiceConfig, config: IaCConfig) -> str:
        """Generate Kubernetes Deployment."""
        env_vars = "\n".join([
            f"            - name: {key}\n              value: \"{value}\""
            for key, value in service.environment.items()
        ])

        return f"""apiVersion: apps/v1
kind: Deployment
metadata:
  name: {service.name}
  labels:
    app: {service.name}
    project: {config.project_name}
spec:
  replicas: {service.replicas}
  selector:
    matchLabels:
      app: {service.name}
  template:
    metadata:
      labels:
        app: {service.name}
    spec:
      containers:
        - name: {service.name}
          image: {service.image}
          ports:
            - containerPort: {service.port}
          env:
{env_vars if env_vars else "            # No environment variables"}
          resources:
            limits:
              cpu: {service.cpu_limit}
              memory: {service.memory_limit}
            requests:
              cpu: "250m"
              memory: "256Mi"
          livenessProbe:
            httpGet:
              path: {service.health_check_path}
              port: {service.port}
            initialDelaySeconds: 30
            periodSeconds: 10
          readinessProbe:
            httpGet:
              path: {service.health_check_path}
              port: {service.port}
            initialDelaySeconds: 5
            periodSeconds: 5
"""

    def _generate_k8s_service(self, service: ServiceConfig) -> str:
        """Generate Kubernetes Service."""
        return f"""apiVersion: v1
kind: Service
metadata:
  name: {service.name}
  labels:
    app: {service.name}
spec:
  type: ClusterIP
  ports:
    - port: {service.port}
      targetPort: {service.port}
      protocol: TCP
  selector:
    app: {service.name}
"""

    def _generate_k8s_ingress(self, config: IaCConfig) -> str:
        """Generate Kubernetes Ingress."""
        rules = []
        for service in config.services:
            rules.append(f"""      - path: /
        pathType: Prefix
        backend:
          service:
            name: {service.name}
            port:
              number: {service.port}""")

        return f"""apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: {config.project_name}-ingress
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: "letsencrypt-prod"
spec:
  tls:
    - hosts:
        - {config.domain or f'{config.project_name}.example.com'}
      secretName: {config.project_name}-tls
  rules:
    - host: {config.domain or f'{config.project_name}.example.com'}
      http:
        paths:
{chr(10).join(rules)}
"""

    def _generate_k8s_configmap(self, config: IaCConfig) -> str:
        """Generate Kubernetes ConfigMap."""
        return f"""apiVersion: v1
kind: ConfigMap
metadata:
  name: {config.project_name}-config
data:
  PROJECT_NAME: "{config.project_name}"
  ENVIRONMENT: "production"
  # Add more configuration here
"""

    def _generate_k8s_secrets(self, config: IaCConfig) -> str:
        """Generate Kubernetes Secrets template."""
        return f"""apiVersion: v1
kind: Secret
metadata:
  name: {config.project_name}-secrets
type: Opaque
stringData:
  # Add secrets here (base64 encoded in production)
  DATABASE_URL: "postgresql://user:password@host:5432/db"
  API_KEY: "your-api-key-here"
"""

    def _generate_docker_compose(self, config: IaCConfig) -> Dict[str, str]:
        """Generate Docker Compose configuration."""
        services_yaml = []

        for service in config.services:
            env_vars = "\n".join([f"      - {key}={value}" for key, value in service.environment.items()])

            service_yaml = f"""  {service.name}:
    image: {service.image}
    container_name: {config.project_name}-{service.name}
    ports:
      - "{service.port}:{service.port}"
    environment:
{env_vars if env_vars else "      # No environment variables"}
    restart: unless-stopped
    networks:
      - {config.project_name}-network
"""
            services_yaml.append(service_yaml)

        # Add database if specified
        if config.database:
            db_service = self._generate_docker_compose_database(config)
            services_yaml.append(db_service)

        # Add Redis if specified
        if config.redis:
            redis_service = f"""  redis:
    image: redis:7-alpine
    container_name: {config.project_name}-redis
    ports:
      - "6379:6379"
    restart: unless-stopped
    networks:
      - {config.project_name}-network
"""
            services_yaml.append(redis_service)

        docker_compose = f"""version: '3.8'

services:
{chr(10).join(services_yaml)}

networks:
  {config.project_name}-network:
    driver: bridge

volumes:
  {config.project_name}-data:
"""

        return {"docker-compose.yml": docker_compose}

    def _generate_docker_compose_database(self, config: IaCConfig) -> str:
        """Generate database service for Docker Compose."""
        db_config = config.database
        db_type = db_config.get("type", "postgres")

        if db_type == "postgres":
            return f"""  postgres:
    image: postgres:15-alpine
    container_name: {config.project_name}-postgres
    environment:
      - POSTGRES_DB={db_config.get('database', config.project_name)}
      - POSTGRES_USER={db_config.get('user', 'postgres')}
      - POSTGRES_PASSWORD={db_config.get('password', 'changeme')}
    ports:
      - "5432:5432"
    volumes:
      - {config.project_name}-data:/var/lib/postgresql/data
    restart: unless-stopped
    networks:
      - {config.project_name}-network
"""
        elif db_type == "mysql":
            return f"""  mysql:
    image: mysql:8
    container_name: {config.project_name}-mysql
    environment:
      - MYSQL_DATABASE={db_config.get('database', config.project_name)}
      - MYSQL_USER={db_config.get('user', 'mysql')}
      - MYSQL_PASSWORD={db_config.get('password', 'changeme')}
      - MYSQL_ROOT_PASSWORD={db_config.get('root_password', 'rootchangeme')}
    ports:
      - "3306:3306"
    volumes:
      - {config.project_name}-data:/var/lib/mysql
    restart: unless-stopped
    networks:
      - {config.project_name}-network
"""
        else:
            return ""

    def _generate_helm(self, config: IaCConfig) -> Dict[str, str]:
        """Generate Helm chart."""
        files = {}

        # Chart.yaml
        chart = f"""apiVersion: v2
name: {config.project_name}
description: A Helm chart for {config.project_name}
type: application
version: 0.1.0
appVersion: "1.0"
"""
        files["helm/Chart.yaml"] = chart

        # values.yaml
        values = self._generate_helm_values(config)
        files["helm/values.yaml"] = values

        # templates/deployment.yaml
        files["helm/templates/deployment.yaml"] = """{{- range $service := .Values.services }}
---
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {{ include "chart.fullname" $ }}-{{ $service.name }}
  labels:
    {{- include "chart.labels" $ | nindent 4 }}
    app: {{ $service.name }}
spec:
  replicas: {{ $service.replicaCount }}
  selector:
    matchLabels:
      app: {{ $service.name }}
  template:
    metadata:
      labels:
        app: {{ $service.name }}
    spec:
      containers:
        - name: {{ $service.name }}
          image: "{{ $service.image.repository }}:{{ $service.image.tag }}"
          imagePullPolicy: {{ $service.image.pullPolicy }}
          ports:
            - containerPort: {{ $service.service.port }}
          resources:
            {{- toYaml $service.resources | nindent 12 }}
{{- end }}
"""

        return files

    def _generate_helm_values(self, config: IaCConfig) -> str:
        """Generate Helm values.yaml."""
        services = []
        for service in config.services:
            services.append(f"""  - name: {service.name}
    replicaCount: {service.replicas}
    image:
      repository: {service.image.split(':')[0]}
      tag: {service.image.split(':')[1] if ':' in service.image else 'latest'}
      pullPolicy: IfNotPresent
    service:
      type: ClusterIP
      port: {service.port}
    resources:
      limits:
        cpu: {service.cpu_limit}
        memory: {service.memory_limit}
      requests:
        cpu: 250m
        memory: 256Mi
""")

        return f"""# Helm values
replicaCount: 1

services:
{chr(10).join(services)}

ingress:
  enabled: {str(config.load_balancer).lower()}
  className: nginx
  hosts:
    - host: {config.domain or f'{config.project_name}.example.com'}
      paths:
        - path: /
          pathType: Prefix
  tls:
    - secretName: {config.project_name}-tls
      hosts:
        - {config.domain or f'{config.project_name}.example.com'}
"""

    def _get_terraform_required_providers(self, config: IaCConfig) -> str:
        """Get required Terraform providers."""
        if config.cloud_provider == CloudProvider.AWS:
            return """aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }"""
        elif config.cloud_provider == CloudProvider.GCP:
            return """google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }"""
        elif config.cloud_provider == CloudProvider.AZURE:
            return """azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.0"
    }"""
        return ""


# Create singleton instance
def get_iac_generator() -> IaCGenerator:
    """Get IaC generator instance."""
    return IaCGenerator()
