"""
CI/CD Pipeline Generator.

Generates CI/CD configuration files for various platforms including
GitHub Actions, GitLab CI, Jenkins, and more.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional


class CICDPlatform(str, Enum):
    """Supported CI/CD platforms."""

    GITHUB_ACTIONS = "github_actions"
    GITLAB_CI = "gitlab_ci"
    JENKINS = "jenkins"
    CIRCLE_CI = "circle_ci"
    TRAVIS_CI = "travis_ci"


class DeploymentTarget(str, Enum):
    """Deployment target platforms."""

    AWS = "aws"
    GCP = "gcp"
    AZURE = "azure"
    DOCKER_HUB = "docker_hub"
    HEROKU = "heroku"
    VERCEL = "vercel"
    NETLIFY = "netlify"


@dataclass
class CICDConfig:
    """Configuration for CI/CD pipeline."""

    platform: CICDPlatform
    project_name: str
    language: str  # python, nodejs, rust, java, etc.
    test_command: str
    build_command: Optional[str] = None
    deploy_target: Optional[DeploymentTarget] = None
    docker_enabled: bool = False
    docker_image_name: Optional[str] = None
    environment_variables: Dict[str, str] = None
    branches: List[str] = None  # Branches to run CI on
    auto_deploy: bool = False  # Auto deploy on main branch

    def __post_init__(self):
        if self.environment_variables is None:
            self.environment_variables = {}
        if self.branches is None:
            self.branches = ["main", "develop"]


class CICDGenerator:
    """
    Generates CI/CD pipeline configurations for various platforms.
    """

    def generate(self, config: CICDConfig) -> Dict[str, str]:
        """
        Generate CI/CD configuration files.

        Args:
            config: CI/CD configuration

        Returns:
            Dictionary mapping file paths to file contents
        """
        if config.platform == CICDPlatform.GITHUB_ACTIONS:
            return self._generate_github_actions(config)
        elif config.platform == CICDPlatform.GITLAB_CI:
            return self._generate_gitlab_ci(config)
        elif config.platform == CICDPlatform.JENKINS:
            return self._generate_jenkins(config)
        elif config.platform == CICDPlatform.CIRCLE_CI:
            return self._generate_circle_ci(config)
        elif config.platform == CICDPlatform.TRAVIS_CI:
            return self._generate_travis_ci(config)
        else:
            raise ValueError(f"Unsupported platform: {config.platform}")

    def _generate_github_actions(self, config: CICDConfig) -> Dict[str, str]:
        """Generate GitHub Actions workflow."""

        # Determine language-specific setup
        setup_steps = self._get_language_setup_steps_github(config.language)

        # Build workflow YAML
        workflow = f"""name: CI/CD Pipeline

on:
  push:
    branches: {config.branches}
  pull_request:
    branches: {config.branches}

env:
{self._format_env_vars_github(config.environment_variables)}

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

{setup_steps}

      - name: Install dependencies
        run: {self._get_install_command(config.language)}

      - name: Run tests
        run: {config.test_command}

      - name: Generate coverage report
        run: {self._get_coverage_command(config.language)}

      - name: Upload coverage to Codecov
        uses: codecov/codecov-action@v3
        with:
          file: ./coverage.xml
          fail_ci_if_error: false
"""

        # Add build job if build command specified
        if config.build_command:
            workflow += f"""
  build:
    runs-on: ubuntu-latest
    needs: test

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

{setup_steps}

      - name: Install dependencies
        run: {self._get_install_command(config.language)}

      - name: Build project
        run: {config.build_command}

      - name: Upload build artifacts
        uses: actions/upload-artifact@v3
        with:
          name: build-artifacts
          path: {self._get_build_output_path(config.language)}
"""

        # Add Docker build if enabled
        if config.docker_enabled:
            workflow += f"""
  docker:
    runs-on: ubuntu-latest
    needs: test
    if: github.ref == 'refs/heads/main'

    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set up Docker Buildx
        uses: docker/setup-buildx-action@v3

      - name: Login to Docker Hub
        uses: docker/login-action@v3
        with:
          username: ${{{{ secrets.DOCKER_USERNAME }}}}
          password: ${{{{ secrets.DOCKER_PASSWORD }}}}

      - name: Build and push
        uses: docker/build-push-action@v5
        with:
          context: .
          push: true
          tags: {config.docker_image_name or f'{config.project_name}'}:latest,{config.docker_image_name or config.project_name}:${{{{ github.sha }}}}
          cache-from: type=registry,ref={config.docker_image_name or config.project_name}:buildcache
          cache-to: type=registry,ref={config.docker_image_name or config.project_name}:buildcache,mode=max
"""

        # Add deployment job if auto-deploy enabled
        if config.auto_deploy and config.deploy_target:
            workflow += self._get_deploy_job_github(config)

        return {".github/workflows/ci-cd.yml": workflow}

    def _generate_gitlab_ci(self, config: CICDConfig) -> Dict[str, str]:
        """Generate GitLab CI configuration."""

        stages = ["test"]
        if config.build_command:
            stages.append("build")
        if config.docker_enabled:
            stages.append("docker")
        if config.auto_deploy:
            stages.append("deploy")

        gitlab_ci = f"""stages:
{self._format_list_yaml(stages, indent=2)}

variables:
{self._format_env_vars_gitlab(config.environment_variables)}

# Test stage
test:
  stage: test
  image: {self._get_docker_image_for_language(config.language)}
  script:
    - {self._get_install_command(config.language)}
    - {config.test_command}
    - {self._get_coverage_command(config.language)}
  coverage: '/TOTAL.*\\s+(\\d+%)$/'
  artifacts:
    reports:
      coverage_report:
        coverage_format: cobertura
        path: coverage.xml
  only:
{self._format_list_yaml(config.branches, indent=4, prefix='- ')}
"""

        # Add build stage
        if config.build_command:
            gitlab_ci += f"""
# Build stage
build:
  stage: build
  image: {self._get_docker_image_for_language(config.language)}
  script:
    - {self._get_install_command(config.language)}
    - {config.build_command}
  artifacts:
    paths:
      - {self._get_build_output_path(config.language)}
    expire_in: 1 week
  only:
{self._format_list_yaml(config.branches, indent=4, prefix='- ')}
"""

        # Add Docker build stage
        if config.docker_enabled:
            gitlab_ci += f"""
# Docker build stage
docker:
  stage: docker
  image: docker:latest
  services:
    - docker:dind
  script:
    - docker login -u $DOCKER_USERNAME -p $DOCKER_PASSWORD
    - docker build -t {config.docker_image_name or config.project_name}:latest .
    - docker tag {config.docker_image_name or config.project_name}:latest {config.docker_image_name or config.project_name}:$CI_COMMIT_SHA
    - docker push {config.docker_image_name or config.project_name}:latest
    - docker push {config.docker_image_name or config.project_name}:$CI_COMMIT_SHA
  only:
    - main
"""

        # Add deployment stage
        if config.auto_deploy:
            gitlab_ci += self._get_deploy_job_gitlab(config)

        return {".gitlab-ci.yml": gitlab_ci}

    def _generate_jenkins(self, config: CICDConfig) -> Dict[str, str]:
        """Generate Jenkinsfile."""

        stages = []

        # Test stage
        test_stage = f"""        stage('Test') {{
            steps {{
                sh '{self._get_install_command(config.language)}'
                sh '{config.test_command}'
                sh '{self._get_coverage_command(config.language)}'
            }}
        }}"""
        stages.append(test_stage)

        # Build stage
        if config.build_command:
            build_stage = f"""        stage('Build') {{
            steps {{
                sh '{config.build_command}'
            }}
        }}"""
            stages.append(build_stage)

        # Docker stage
        if config.docker_enabled:
            docker_stage = f"""        stage('Docker') {{
            when {{
                branch 'main'
            }}
            steps {{
                script {{
                    docker.withRegistry('https://registry.hub.docker.com', 'docker-credentials') {{
                        def image = docker.build("{config.docker_image_name or config.project_name}:${{env.BUILD_ID}}")
                        image.push("latest")
                        image.push("${{env.BUILD_ID}}")
                    }}
                }}
            }}
        }}"""
            stages.append(docker_stage)

        # Deploy stage
        if config.auto_deploy:
            deploy_stage = self._get_deploy_job_jenkins(config)
            stages.append(deploy_stage)

        jenkinsfile = f"""pipeline {{
    agent any

    environment {{
{self._format_env_vars_jenkins(config.environment_variables)}
    }}

    stages {{
{chr(10).join(stages)}
    }}

    post {{
        always {{
            cleanWs()
        }}
        success {{
            echo 'Pipeline succeeded!'
        }}
        failure {{
            echo 'Pipeline failed!'
        }}
    }}
}}
"""

        return {"Jenkinsfile": jenkinsfile}

    def _generate_circle_ci(self, config: CICDConfig) -> Dict[str, str]:
        """Generate Circle CI configuration."""

        circle_ci = f"""version: 2.1

orbs:
  node: circleci/node@5.1.0
  python: circleci/python@2.1.1

jobs:
  test:
    docker:
      - image: {self._get_docker_image_for_language(config.language)}
    steps:
      - checkout
      - run:
          name: Install dependencies
          command: {self._get_install_command(config.language)}
      - run:
          name: Run tests
          command: {config.test_command}
      - run:
          name: Generate coverage
          command: {self._get_coverage_command(config.language)}
"""

        if config.build_command:
            circle_ci += f"""
  build:
    docker:
      - image: {self._get_docker_image_for_language(config.language)}
    steps:
      - checkout
      - run:
          name: Install dependencies
          command: {self._get_install_command(config.language)}
      - run:
          name: Build
          command: {config.build_command}
      - persist_to_workspace:
          root: .
          paths:
            - {self._get_build_output_path(config.language)}
"""

        # Workflow
        circle_ci += """
workflows:
  version: 2
  test-and-build:
    jobs:
      - test
"""

        if config.build_command:
            circle_ci += """      - build:
          requires:
            - test
"""

        return {".circleci/config.yml": circle_ci}

    def _generate_travis_ci(self, config: CICDConfig) -> Dict[str, str]:
        """Generate Travis CI configuration."""

        travis_ci = f"""language: {self._get_travis_language(config.language)}

{self._get_travis_language_config(config.language)}

branches:
  only:
{self._format_list_yaml(config.branches, indent=4, prefix='- ')}

install:
  - {self._get_install_command(config.language)}

script:
  - {config.test_command}
"""

        if config.build_command:
            travis_ci += f"""  - {config.build_command}
"""

        travis_ci += f"""
after_success:
  - {self._get_coverage_command(config.language)}
"""

        if config.docker_enabled:
            travis_ci += f"""
services:
  - docker

after_script:
  - docker build -t {config.docker_image_name or config.project_name} .
  - echo "$DOCKER_PASSWORD" | docker login -u "$DOCKER_USERNAME" --password-stdin
  - docker push {config.docker_image_name or config.project_name}
"""

        return {".travis.yml": travis_ci}

    # Helper methods
    def _get_language_setup_steps_github(self, language: str) -> str:
        """Get language setup steps for GitHub Actions."""
        if language == "python":
            return """      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'
          cache: 'pip'"""
        elif language in ["nodejs", "typescript"]:
            return """      - name: Set up Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'
          cache: 'npm'"""
        elif language == "rust":
            return """      - name: Set up Rust
        uses: actions-rs/toolchain@v1
        with:
          toolchain: stable
          profile: minimal"""
        elif language == "java":
            return """      - name: Set up JDK
        uses: actions/setup-java@v3
        with:
          java-version: '17'
          distribution: 'temurin'
          cache: maven"""
        else:
            return ""

    def _get_install_command(self, language: str) -> str:
        """Get dependency installation command."""
        commands = {
            "python": "pip install -r requirements.txt",
            "nodejs": "npm ci",
            "typescript": "npm ci",
            "rust": "cargo build",
            "java": "mvn install -DskipTests",
            "go": "go mod download",
        }
        return commands.get(language, "echo 'No install command'")

    def _get_coverage_command(self, language: str) -> str:
        """Get coverage generation command."""
        commands = {
            "python": "pytest --cov=. --cov-report=xml",
            "nodejs": "npm run test:coverage",
            "typescript": "npm run test:coverage",
            "rust": "cargo tarpaulin --out Xml",
            "java": "mvn test jacoco:report",
        }
        return commands.get(language, "echo 'No coverage'")

    def _get_build_output_path(self, language: str) -> str:
        """Get build output path."""
        paths = {
            "python": "dist/",
            "nodejs": "dist/",
            "typescript": "dist/",
            "rust": "target/release/",
            "java": "target/",
        }
        return paths.get(language, "build/")

    def _get_docker_image_for_language(self, language: str) -> str:
        """Get Docker image for language."""
        images = {
            "python": "python:3.11",
            "nodejs": "node:20",
            "typescript": "node:20",
            "rust": "rust:latest",
            "java": "maven:3.9-eclipse-temurin-17",
        }
        return images.get(language, "ubuntu:latest")

    def _get_travis_language(self, language: str) -> str:
        """Get Travis CI language name."""
        mapping = {
            "python": "python",
            "nodejs": "node_js",
            "typescript": "node_js",
            "rust": "rust",
            "java": "java",
        }
        return mapping.get(language, "generic")

    def _get_travis_language_config(self, language: str) -> str:
        """Get Travis CI language-specific config."""
        if language == "python":
            return "python:\n  - '3.11'"
        elif language in ["nodejs", "typescript"]:
            return "node_js:\n  - '20'"
        elif language == "java":
            return "jdk:\n  - openjdk17"
        return ""

    def _format_env_vars_github(self, env_vars: Dict[str, str]) -> str:
        """Format environment variables for GitHub Actions."""
        if not env_vars:
            return "  # No environment variables"
        return "\n".join(f"  {key}: {value}" for key, value in env_vars.items())

    def _format_env_vars_gitlab(self, env_vars: Dict[str, str]) -> str:
        """Format environment variables for GitLab CI."""
        if not env_vars:
            return "  # No environment variables"
        return "\n".join(f"  {key}: \"{value}\"" for key, value in env_vars.items())

    def _format_env_vars_jenkins(self, env_vars: Dict[str, str]) -> str:
        """Format environment variables for Jenkins."""
        if not env_vars:
            return "        // No environment variables"
        return "\n".join(f"        {key} = '{value}'" for key, value in env_vars.items())

    def _format_list_yaml(self, items: List[str], indent: int = 0, prefix: str = "  - ") -> str:
        """Format list for YAML."""
        spaces = " " * indent
        return "\n".join(f"{spaces}{prefix}{item}" for item in items)

    def _get_deploy_job_github(self, config: CICDConfig) -> str:
        """Get deployment job for GitHub Actions."""
        if config.deploy_target == DeploymentTarget.AWS:
            return """
  deploy:
    runs-on: ubuntu-latest
    needs: [test, build]
    if: github.ref == 'refs/heads/main'

    steps:
      - name: Configure AWS credentials
        uses: aws-actions/configure-aws-credentials@v4
        with:
          aws-access-key-id: ${{ secrets.AWS_ACCESS_KEY_ID }}
          aws-secret-access-key: ${{ secrets.AWS_SECRET_ACCESS_KEY }}
          aws-region: us-east-1

      - name: Deploy to AWS
        run: |
          # Add AWS deployment commands here
          echo "Deploying to AWS..."
"""
        elif config.deploy_target == DeploymentTarget.VERCEL:
            return """
  deploy:
    runs-on: ubuntu-latest
    needs: [test, build]
    if: github.ref == 'refs/heads/main'

    steps:
      - name: Deploy to Vercel
        uses: amondnet/vercel-action@v25
        with:
          vercel-token: ${{ secrets.VERCEL_TOKEN }}
          vercel-org-id: ${{ secrets.VERCEL_ORG_ID }}
          vercel-project-id: ${{ secrets.VERCEL_PROJECT_ID }}
          vercel-args: '--prod'
"""
        else:
            return ""

    def _get_deploy_job_gitlab(self, config: CICDConfig) -> str:
        """Get deployment job for GitLab CI."""
        return """
# Deploy stage
deploy:
  stage: deploy
  script:
    - echo "Deploying application..."
    # Add deployment commands here
  only:
    - main
  environment:
    name: production
"""

    def _get_deploy_job_jenkins(self, config: CICDConfig) -> str:
        """Get deployment stage for Jenkins."""
        return """        stage('Deploy') {
            when {
                branch 'main'
            }
            steps {
                echo 'Deploying application...'
                // Add deployment commands here
            }
        }"""


# Create singleton instance
def get_cicd_generator() -> CICDGenerator:
    """Get CI/CD generator instance."""
    return CICDGenerator()
