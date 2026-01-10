"""
DevOps Agent - Deployment, CI/CD, and infrastructure automation.

Responsible for:
- Docker/Kubernetes configuration
- CI/CD pipeline generation (GitHub Actions, GitLab CI, Jenkins)
- Infrastructure-as-Code (Terraform, Pulumi, CloudFormation)
- Cloud deployment (AWS, GCP, Azure)
- Monitoring and logging setup
"""

import asyncio
from typing import Any, Dict, List

from app.agents.base import (
    AgentCapability,
    AgentContext,
    AgentResult,
    AgentType,
    BaseAgent,
)
from app.llm.base import TaskComplexity


class DevOpsAgent(BaseAgent):
    """
    Agent specialized in DevOps, deployment, and infrastructure.
    """

    def __init__(self):
        super().__init__(
            agent_type=AgentType.DEVOPS,
            capabilities=[
                AgentCapability.INFRASTRUCTURE,
                AgentCapability.DEPLOYMENT,
                AgentCapability.CODE_GENERATION,
                AgentCapability.REVIEW,
            ],
            default_complexity=TaskComplexity.MEDIUM,
        )

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute DevOps task.

        Args:
            context: Task execution context

        Returns:
            AgentResult with deployment/infrastructure configurations
        """
        task = context.task

        try:
            task_name_lower = task.name.lower()

            if "docker" in task_name_lower:
                result = await self._create_docker_config(context)
            elif "ci/cd" in task_name_lower or "pipeline" in task_name_lower:
                result = await self._create_cicd_pipeline(context)
            elif "terraform" in task_name_lower or "infrastructure" in task_name_lower:
                result = await self._create_infrastructure_code(context)
            elif "kubernetes" in task_name_lower or "k8s" in task_name_lower:
                result = await self._create_kubernetes_config(context)
            elif "deploy" in task_name_lower:
                result = await self._create_deployment_config(context)
            else:
                result = await self._create_docker_config(context)

            return result

        except Exception as e:
            return AgentResult(
                success=False,
                output="",
                error_message=f"DevOps task failed: {str(e)}",
            )

    async def _create_docker_config(self, context: AgentContext) -> AgentResult:
        """
        Create Docker configuration files.

        Args:
            context: Task execution context

        Returns:
            AgentResult with Docker files
        """
        prompt = f"""
You are a DevOps expert. Create Docker configuration for this project:

Project Details: {context.task.description}
Tech Stack: {context.task_data.get('tech_stack', 'Not specified')}

Generate the following Docker files:

1. **Dockerfile**
   - Multi-stage build for optimization
   - Proper caching layers
   - Security best practices (non-root user)
   - Health checks
   - Production-ready configuration

2. **docker-compose.yml**
   - All required services
   - Proper networking
   - Volume management
   - Environment variables
   - Health checks
   - Restart policies

3. **.dockerignore**
   - Exclude unnecessary files
   - Optimize build context

4. **Docker Best Practices Document**
   - Build instructions
   - Running instructions
   - Environment variable configuration
   - Troubleshooting tips

Provide complete, production-ready files with comments explaining key decisions.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        docker_config = llm_response.content
        files_created = [
            f"{context.project_path}/Dockerfile",
            f"{context.project_path}/docker-compose.yml",
            f"{context.project_path}/.dockerignore",
        ]

        return AgentResult(
            success=True,
            output=docker_config,
            files_created=files_created,
            metadata={
                "config_type": "docker",
                "files": files_created,
            },
            llm_response=llm_response,
        )

    async def _create_cicd_pipeline(self, context: AgentContext) -> AgentResult:
        """
        Create CI/CD pipeline configuration.

        Args:
            context: Task execution context

        Returns:
            AgentResult with CI/CD configuration
        """
        ci_platform = context.task_data.get("ci_platform", "github-actions")

        prompt = f"""
You are a DevOps expert. Create a CI/CD pipeline for this project:

Project Details: {context.task.description}
Tech Stack: {context.task_data.get('tech_stack', 'Not specified')}
CI Platform: {ci_platform}

Generate a complete CI/CD pipeline that includes:

1. **Build Stage**
   - Checkout code
   - Install dependencies
   - Build application
   - Cache optimization

2. **Test Stage**
   - Run unit tests
   - Run integration tests
   - Code coverage reporting
   - Lint and format checks

3. **Security Stage**
   - Dependency vulnerability scanning
   - Code security analysis
   - Container image scanning (if applicable)

4. **Deploy Stage**
   - Conditional deployment (main branch only)
   - Environment-specific deployments (dev, staging, prod)
   - Rollback capability
   - Deployment notifications

5. **Monitoring**
   - Build status notifications
   - Deployment success/failure alerts

Provide a complete, production-ready pipeline configuration with comments.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        pipeline_config = llm_response.content

        # Determine file path based on platform
        file_paths = {
            "github-actions": ".github/workflows/ci-cd.yml",
            "gitlab-ci": ".gitlab-ci.yml",
            "jenkins": "Jenkinsfile",
            "circleci": ".circleci/config.yml",
        }
        config_file = f"{context.project_path}/{file_paths.get(ci_platform, '.github/workflows/ci-cd.yml')}"

        return AgentResult(
            success=True,
            output=pipeline_config,
            files_created=[config_file],
            metadata={
                "config_type": "cicd",
                "platform": ci_platform,
                "file": config_file,
            },
            llm_response=llm_response,
        )

    async def _create_infrastructure_code(self, context: AgentContext) -> AgentResult:
        """
        Create Infrastructure-as-Code configuration.

        Args:
            context: Task execution context

        Returns:
            AgentResult with IaC files
        """
        iac_tool = context.task_data.get("iac_tool", "terraform")
        cloud_provider = context.task_data.get("cloud_provider", "aws")

        prompt = f"""
You are a DevOps expert. Create Infrastructure-as-Code for this project:

Project Details: {context.task.description}
Cloud Provider: {cloud_provider}
IaC Tool: {iac_tool}

Generate complete infrastructure code including:

1. **Core Infrastructure**
   - VPC and networking
   - Security groups
   - Load balancers
   - Auto-scaling groups

2. **Compute Resources**
   - Application servers
   - Worker nodes
   - Appropriate instance types

3. **Database**
   - Managed database service
   - Read replicas (if needed)
   - Backup configuration

4. **Storage**
   - Object storage (S3, GCS, etc.)
   - Persistent volumes

5. **Monitoring & Logging**
   - CloudWatch/Stackdriver setup
   - Log aggregation
   - Alerting

6. **Variables and Outputs**
   - Parameterized configuration
   - Output important values

Provide modular, reusable infrastructure code with comments.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.HIGH,
        )

        iac_config = llm_response.content
        files_created = [
            f"{context.project_path}/infrastructure/main.tf",
            f"{context.project_path}/infrastructure/variables.tf",
            f"{context.project_path}/infrastructure/outputs.tf",
        ]

        return AgentResult(
            success=True,
            output=iac_config,
            files_created=files_created,
            metadata={
                "config_type": "infrastructure",
                "tool": iac_tool,
                "cloud": cloud_provider,
            },
            llm_response=llm_response,
        )

    async def _create_kubernetes_config(self, context: AgentContext) -> AgentResult:
        """
        Create Kubernetes configuration files.

        Args:
            context: Task execution context

        Returns:
            AgentResult with K8s manifests
        """
        prompt = f"""
You are a Kubernetes expert. Create K8s manifests for this project:

Project Details: {context.task.description}
Tech Stack: {context.task_data.get('tech_stack', 'Not specified')}

Generate complete Kubernetes configuration including:

1. **Deployment**
   - Replica configuration
   - Resource limits
   - Health checks (liveness, readiness)
   - Rolling update strategy

2. **Service**
   - LoadBalancer or ClusterIP
   - Port configuration
   - Selector labels

3. **ConfigMap**
   - Application configuration
   - Environment-specific settings

4. **Secret**
   - Sensitive data (template)
   - Security best practices

5. **Ingress**
   - Routing rules
   - TLS configuration
   - Host-based routing

6. **HorizontalPodAutoscaler**
   - CPU/memory-based scaling
   - Min/max replicas

Provide production-ready manifests with YAML comments.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        k8s_config = llm_response.content
        files_created = [
            f"{context.project_path}/k8s/deployment.yml",
            f"{context.project_path}/k8s/service.yml",
            f"{context.project_path}/k8s/configmap.yml",
            f"{context.project_path}/k8s/ingress.yml",
        ]

        return AgentResult(
            success=True,
            output=k8s_config,
            files_created=files_created,
            metadata={
                "config_type": "kubernetes",
                "files": files_created,
            },
            llm_response=llm_response,
        )

    async def _create_deployment_config(self, context: AgentContext) -> AgentResult:
        """
        Create general deployment configuration.

        Args:
            context: Task execution context

        Returns:
            AgentResult with deployment scripts
        """
        deployment_target = context.task_data.get("deployment_target", "docker")

        prompt = f"""
You are a DevOps expert. Create deployment scripts for this project:

Project Details: {context.task.description}
Deployment Target: {deployment_target}

Generate deployment automation including:

1. **Deployment Script**
   - Pre-deployment checks
   - Build process
   - Deploy process
   - Post-deployment verification
   - Rollback procedure

2. **Environment Configuration**
   - Development environment setup
   - Staging environment setup
   - Production environment setup

3. **Monitoring & Health Checks**
   - Health check endpoints
   - Monitoring setup
   - Alerting configuration

4. **Deployment Documentation**
   - Step-by-step deployment guide
   - Troubleshooting common issues
   - Rollback procedures

Provide complete, tested deployment scripts with error handling.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        deployment_config = llm_response.content
        files_created = [
            f"{context.project_path}/scripts/deploy.sh",
            f"{context.project_path}/docs/deployment.md",
        ]

        return AgentResult(
            success=True,
            output=deployment_config,
            files_created=files_created,
            metadata={
                "config_type": "deployment",
                "target": deployment_target,
            },
            llm_response=llm_response,
        )


# Create singleton instance
devops_agent = DevOpsAgent()
