"""
Documentation Generator.

Automatically generates comprehensive documentation including README files,
API documentation, user guides, and architecture documentation.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Any, Dict, List, Optional


class DocType(str, Enum):
    """Types of documentation."""

    README = "readme"
    API = "api"
    USER_GUIDE = "user_guide"
    ARCHITECTURE = "architecture"
    DEPLOYMENT = "deployment"
    CHANGELOG = "changelog"


@dataclass
class ProjectInfo:
    """Project information for documentation."""

    name: str
    description: str
    version: str = "0.1.0"
    author: str = ""
    license: str = "MIT"
    repository: str = ""
    homepage: str = ""
    language: str = "python"
    framework: str = ""


class DocumentationGenerator:
    """
    Generates comprehensive project documentation.
    """

    def generate_readme(self, project: ProjectInfo, **kwargs) -> str:
        """Generate README.md file."""
        features = kwargs.get("features", [])
        installation_steps = kwargs.get("installation_steps", [])
        usage_examples = kwargs.get("usage_examples", [])

        readme = f"""# {project.name}

{project.description}

## Features

"""
        if features:
            for feature in features:
                readme += f"- {feature}\n"
        else:
            readme += "- Modern architecture\n"
            readme += "- Easy to use\n"
            readme += "- Well documented\n"
            readme += "- Comprehensive testing\n"

        readme += f"""
## Installation

"""
        if installation_steps:
            for i, step in enumerate(installation_steps, 1):
                readme += f"{i}. {step}\n"
        else:
            if project.language == "python":
                readme += """1. Clone the repository:
   ```bash
   git clone {repository}
   cd {name}
   ```

2. Create virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\\Scripts\\activate
   ```

3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

4. Configure environment:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```
""".format(repository=project.repository or f"https://github.com/yourorg/{project.name.lower().replace(' ', '-')}", name=project.name.lower().replace(" ", "-"))

            elif project.language in ["typescript", "javascript"]:
                readme += """1. Clone the repository:
   ```bash
   git clone {repository}
   cd {name}
   ```

2. Install dependencies:
   ```bash
   npm install
   ```

3. Configure environment:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```
""".format(repository=project.repository or f"https://github.com/yourorg/{project.name.lower().replace(' ', '-')}", name=project.name.lower().replace(" ", "-"))

        readme += f"""
## Usage

"""
        if usage_examples:
            for example in usage_examples:
                readme += f"{example}\n\n"
        else:
            if project.language == "python":
                readme += """Start the application:
```bash
python main.py
```

Run tests:
```bash
pytest
```

Run with Docker:
```bash
docker-compose up
```
"""
            elif project.language in ["typescript", "javascript"]:
                readme += """Start development server:
```bash
npm run dev
```

Build for production:
```bash
npm run build
```

Run tests:
```bash
npm test
```
"""

        readme += f"""
## Documentation

For more detailed documentation, see:

- [User Guide](docs/user-guide.md)
- [API Documentation](docs/api.md)
- [Architecture](docs/architecture.md)
- [Deployment Guide](docs/deployment.md)

## Contributing

Contributions are welcome! Please read our [Contributing Guide](CONTRIBUTING.md) for details.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the {project.license} License - see the [LICENSE](LICENSE) file for details.

## Authors

- {project.author or 'Your Name'}

## Acknowledgments

- Built with ❤️ using {project.framework or project.language}
"""
        if project.repository:
            readme += f"- Repository: {project.repository}\n"
        if project.homepage:
            readme += f"- Homepage: {project.homepage}\n"

        return readme

    def generate_api_docs(self, project: ProjectInfo, endpoints: List[Dict[str, Any]]) -> str:
        """Generate API documentation."""
        api_docs = f"""# {project.name} - API Documentation

Version: {project.version}

## Base URL

```
http://localhost:8000/api/v1
```

## Authentication

All API requests require authentication unless otherwise specified.

### API Key

Include your API key in the request header:

```
Authorization: Bearer YOUR_API_KEY
```

## Endpoints

"""

        for endpoint in endpoints:
            method = endpoint.get("method", "GET")
            path = endpoint.get("path", "/")
            description = endpoint.get("description", "")
            parameters = endpoint.get("parameters", [])
            request_body = endpoint.get("request_body", {})
            responses = endpoint.get("responses", {})

            api_docs += f"""### {method} {path}

{description}

"""

            if parameters:
                api_docs += "**Parameters:**\n\n"
                api_docs += "| Name | Type | Required | Description |\n"
                api_docs += "|------|------|----------|-------------|\n"
                for param in parameters:
                    api_docs += f"| {param.get('name', '')} | {param.get('type', '')} | {param.get('required', False)} | {param.get('description', '')} |\n"
                api_docs += "\n"

            if request_body:
                api_docs += "**Request Body:**\n\n"
                api_docs += "```json\n"
                api_docs += str(request_body) + "\n"
                api_docs += "```\n\n"

            if responses:
                api_docs += "**Responses:**\n\n"
                for status_code, response in responses.items():
                    api_docs += f"**{status_code}** - {response.get('description', '')}\n\n"
                    if "example" in response:
                        api_docs += "```json\n"
                        api_docs += str(response["example"]) + "\n"
                        api_docs += "```\n\n"

            api_docs += "---\n\n"

        api_docs += """
## Error Codes

| Code | Description |
|------|-------------|
| 200 | Success |
| 201 | Created |
| 400 | Bad Request |
| 401 | Unauthorized |
| 403 | Forbidden |
| 404 | Not Found |
| 500 | Internal Server Error |

## Rate Limiting

API requests are rate limited to:
- 100 requests per minute per API key
- 1000 requests per hour per API key

## SDK Examples

### Python

```python
import requests

api_key = "YOUR_API_KEY"
base_url = "http://localhost:8000/api/v1"

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json"
}

response = requests.get(f"{base_url}/endpoint", headers=headers)
print(response.json())
```

### JavaScript

```javascript
const apiKey = "YOUR_API_KEY";
const baseUrl = "http://localhost:8000/api/v1";

const headers = {
    "Authorization": `Bearer ${apiKey}`,
    "Content-Type": "application/json"
};

fetch(`${baseUrl}/endpoint`, { headers })
    .then(response => response.json())
    .then(data => console.log(data));
```

## Support

For API support, please contact: support@example.com
"""

        return api_docs

    def generate_architecture_doc(self, project: ProjectInfo, **kwargs) -> str:
        """Generate architecture documentation."""
        components = kwargs.get("components", [])
        layers = kwargs.get("layers", [])

        arch_docs = f"""# {project.name} - Architecture Documentation

## Overview

{project.description}

## Architecture Style

This project follows a **{kwargs.get('architecture_style', 'layered architecture')}** pattern.

## System Components

"""

        if components:
            for component in components:
                arch_docs += f"""### {component.get('name', 'Component')}

**Purpose:** {component.get('purpose', '')}

**Responsibilities:**
{self._format_list(component.get('responsibilities', []))}

**Technologies:** {', '.join(component.get('technologies', []))}

"""
        else:
            arch_docs += """### Frontend
- User interface
- State management
- API client

### Backend
- Business logic
- Data access
- API endpoints

### Database
- Data persistence
- Caching

### External Services
- Third-party integrations
- Cloud services
"""

        arch_docs += """
## Architecture Layers

"""

        if layers:
            for layer in layers:
                arch_docs += f"""### {layer.get('name', 'Layer')}

{layer.get('description', '')}

**Components:** {', '.join(layer.get('components', []))}

"""
        else:
            arch_docs += """### Presentation Layer
- User interfaces
- View models
- Controllers

### Business Logic Layer
- Services
- Domain models
- Business rules

### Data Access Layer
- Repositories
- Data models
- Database context

### Infrastructure Layer
- Logging
- Configuration
- External services
"""

        arch_docs += f"""
## Data Flow

1. Client sends request to API
2. API validates request and authenticates user
3. Business logic processes request
4. Data is persisted/retrieved from database
5. Response is formatted and returned to client

## Security

- **Authentication:** {kwargs.get('authentication', 'JWT tokens')}
- **Authorization:** {kwargs.get('authorization', 'Role-based access control (RBAC)')}
- **Data Encryption:** {kwargs.get('encryption', 'TLS 1.3 for data in transit, AES-256 for data at rest')}

## Scalability

- **Horizontal Scaling:** Load balancer distributes traffic across multiple instances
- **Database Scaling:** {kwargs.get('db_scaling', 'Read replicas for read-heavy workloads')}
- **Caching:** {kwargs.get('caching', 'Redis for frequently accessed data')}

## Deployment

- **Environment:** {kwargs.get('deployment_env', 'Kubernetes cluster')}
- **CI/CD:** {kwargs.get('cicd', 'GitHub Actions for automated testing and deployment')}
- **Monitoring:** {kwargs.get('monitoring', 'Prometheus and Grafana')}

## Diagrams

### System Architecture

```mermaid
graph TD
    Client[Client] --> LB[Load Balancer]
    LB --> API1[API Server 1]
    LB --> API2[API Server 2]
    API1 --> Cache[Redis Cache]
    API2 --> Cache
    API1 --> DB[(Database)]
    API2 --> DB
    DB --> Replica[(Read Replica)]
```

### Data Flow

```mermaid
sequenceDiagram
    Client->>API: HTTP Request
    API->>Auth: Validate Token
    Auth->>API: Token Valid
    API->>Service: Process Request
    Service->>Database: Query Data
    Database->>Service: Return Data
    Service->>API: Formatted Response
    API->>Client: HTTP Response
```

## Future Improvements

- Microservices architecture
- Event-driven communication
- Advanced caching strategies
- Machine learning integration
"""

        return arch_docs

    def generate_deployment_guide(self, project: ProjectInfo, **kwargs) -> str:
        """Generate deployment guide."""
        deployment_docs = f"""# {project.name} - Deployment Guide

## Prerequisites

- Docker and Docker Compose
- Cloud provider account (AWS/GCP/Azure)
- Domain name (optional)
- SSL certificate (optional)

## Environment Configuration

1. Copy environment template:
   ```bash
   cp .env.example .env
   ```

2. Configure environment variables:
   ```
   # Application
   APP_ENV=production
   APP_PORT=8000

   # Database
   DATABASE_URL=postgresql://user:password@host:5432/dbname

   # Security
   SECRET_KEY=your-secure-secret-key

   # External Services
   API_KEY=your-api-key
   ```

## Docker Deployment

### Build and Run

```bash
# Build images
docker-compose build

# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Production Configuration

Update `docker-compose.yml` for production:

```yaml
version: '3.8'

services:
  app:
    image: {project.name.lower().replace(' ', '-')}:latest
    restart: always
    environment:
      - APP_ENV=production
    ports:
      - "80:8000"
    depends_on:
      - db

  db:
    image: postgres:15
    restart: always
    volumes:
      - postgres_data:/var/lib/postgresql/data
    environment:
      - POSTGRES_PASSWORD=secure_password

volumes:
  postgres_data:
```

## Kubernetes Deployment

### Deploy to Kubernetes

```bash
# Create namespace
kubectl create namespace {project.name.lower().replace(' ', '-')}

# Apply configurations
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/ingress.yaml

# Check status
kubectl get pods -n {project.name.lower().replace(' ', '-')}
```

## Cloud Deployment

### AWS (ECS)

1. Create ECR repository:
   ```bash
   aws ecr create-repository --repository-name {project.name.lower().replace(' ', '-')}
   ```

2. Build and push image:
   ```bash
   docker build -t {project.name.lower().replace(' ', '-')} .
   docker tag {project.name.lower().replace(' ', '-')}:latest AWS_ACCOUNT_ID.dkr.ecr.REGION.amazonaws.com/{project.name.lower().replace(' ', '-')}:latest
   docker push AWS_ACCOUNT_ID.dkr.ecr.REGION.amazonaws.com/{project.name.lower().replace(' ', '-')}:latest
   ```

3. Deploy to ECS using Terraform configurations in `terraform/` directory

### GCP (Cloud Run)

```bash
# Build and push to Container Registry
gcloud builds submit --tag gcr.io/PROJECT_ID/{project.name.lower().replace(' ', '-')}

# Deploy to Cloud Run
gcloud run deploy {project.name.lower().replace(' ', '-')} \\
  --image gcr.io/PROJECT_ID/{project.name.lower().replace(' ', '-')} \\
  --platform managed \\
  --region us-central1 \\
  --allow-unauthenticated
```

### Azure (Container Instances)

```bash
# Create resource group
az group create --name {project.name.lower().replace(' ', '-')}-rg --location eastus

# Create container
az container create \\
  --resource-group {project.name.lower().replace(' ', '-')}-rg \\
  --name {project.name.lower().replace(' ', '-')} \\
  --image {project.name.lower().replace(' ', '-')}:latest \\
  --dns-name-label {project.name.lower().replace(' ', '-')} \\
  --ports 80
```

## SSL/TLS Configuration

### Using Let's Encrypt with Certbot

```bash
# Install certbot
sudo apt-get install certbot

# Generate certificate
sudo certbot certonly --standalone -d your-domain.com

# Configure nginx
sudo nano /etc/nginx/sites-available/default
```

Nginx configuration:

```nginx
server {{
    listen 80;
    server_name your-domain.com;
    return 301 https://$server_name$request_uri;
}}

server {{
    listen 443 ssl;
    server_name your-domain.com;

    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;

    location / {{
        proxy_pass http://localhost:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }}
}}
```

## Monitoring and Logging

### Application Logging

Logs are written to:
- Docker: `docker-compose logs -f`
- Kubernetes: `kubectl logs -f deployment/{project.name.lower().replace(' ', '-')}`
- Cloud: Check respective cloud provider's logging service

### Health Checks

Health check endpoint: `GET /health`

Expected response:
```json
{{
    "status": "healthy",
    "version": "{project.version}",
    "uptime": "24h"
}}
```

## Backup and Recovery

### Database Backup

```bash
# PostgreSQL backup
pg_dump -h hostname -U username dbname > backup.sql

# Restore
psql -h hostname -U username dbname < backup.sql
```

### Automated Backups

Configure automated backups using cloud provider tools:
- AWS: RDS automated backups
- GCP: Cloud SQL automated backups
- Azure: SQL Database automated backups

## Scaling

### Horizontal Scaling

```bash
# Kubernetes
kubectl scale deployment/{project.name.lower().replace(' ', '-')} --replicas=5

# Docker Swarm
docker service scale {project.name.lower().replace(' ', '-')}=5
```

### Load Balancing

Use cloud provider load balancers:
- AWS: Application Load Balancer (ALB)
- GCP: Cloud Load Balancing
- Azure: Application Gateway

## Troubleshooting

### Common Issues

1. **Application won't start**
   - Check logs for errors
   - Verify environment variables
   - Ensure database is accessible

2. **High memory usage**
   - Check for memory leaks
   - Increase container memory limits
   - Enable memory profiling

3. **Slow performance**
   - Enable caching
   - Add database indexes
   - Scale horizontally

### Support

For deployment support:
- Email: devops@example.com
- Slack: #deployment-support
"""

        return deployment_docs

    def _format_list(self, items: List[str]) -> str:
        """Format list items as markdown bullets."""
        if not items:
            return "- None specified\n"
        return "\n".join(f"- {item}" for item in items) + "\n"


# Create singleton instance
def get_documentation_generator() -> DocumentationGenerator:
    """Get documentation generator instance."""
    return DocumentationGenerator()
