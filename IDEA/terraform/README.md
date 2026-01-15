# Terraform Infrastructure as Code

> **Declarative infrastructure for AutoCoder V2.0**

## 🎯 Purpose

Automate deployment of AutoCoder infrastructure using Terraform, enabling:
- Reproducible deployments
- Multi-environment support
- Scalable architecture
- Disaster recovery
- Cost optimization

---

## 📁 Folder Structure

```
terraform/
├── README.md                      # This file
├── backend/                      # Backend infrastructure
│   ├── main.tf                # Main configuration
│   ├── database.tf             # PostgreSQL setup
│   ├── redis.tf                # Redis cache
│   ├── observability.tf       # Monitoring stack
│   └── variables.tf            # Environment variables
├── frontend/                     # Frontend infrastructure
│   ├── main.tf                # Vite frontend
│   ├── cdn.tf                # CloudFront/CDN
│   └── variables.tf            # Environment variables
├── monitoring/                    # Observability
│   ├── prometheus.tf          # Prometheus metrics
│   ├── grafana.tf            # Grafana dashboards
│   └── alerts.tf              # Alert rules
├── ci_cd/                       # CI/CD pipelines
│   ├── github_actions.tf        # GitHub Actions workflows
│   └── gitlab_ci.tf          # GitLab CI (alternative)
├── security/                     # Security tools
│   ├── waf.tf                # Web Application Firewall
│   └── secrets.tf             # Secrets management
└── modules/                      # Reusable Terraform modules
    ├── postgresql/              # PostgreSQL patterns
    ├── kubernetes/              # K8s patterns
    └── aws/                    # AWS patterns
```

---

## 🎯 Target Environments

### Development
```
Local development with:
- Docker Compose
- SQLite database (for speed)
- Local Ollama
- Hot reloading enabled
- Debug logging
```

### Staging
```
Production-like environment:
- PostgreSQL (read replica)
- Redis cache
- Full observability
- CI/CD from main branch
```

### Production
```
Highly available deployment:
- PostgreSQL (read replicas, write leader)
- Redis cache cluster
- Prometheus + Grafana
- Sentry error tracking
- GitHub Actions CI/CD
- Auto-scaling based on load
- Blue-green deployments
- Disaster recovery plan
```

---

## 🔧 Key Components

### 1. Backend Infrastructure (`backend/main.tf`)

**Compute**
- ECS Fargate (serverless)
- Container definitions
- Task definitions
- Auto-scaling rules
- Cost optimization (Fargate Spot)

**Database**
- RDS PostgreSQL (managed)
- Read replicas (3)
- Multi-AZ deployment
- Automated backups
- Parameter groups
- Subnet isolation

**Cache**
- ElastiCache Redis (or self-hosted)
- Cluster mode
- Automatic failover
- Connection pooling

**Storage**
- S3 buckets (artifacts, logs, backups)
- Lifecycle policies
- Encryption at rest
- Versioning enabled

### 2. Frontend Infrastructure (`frontend/main.tf`)

**CDN**
- CloudFront (AWS)
- Global edge locations
- Custom domains support
- Automatic invalidation
- Lambda@Edge for API routes

**Application**
- Application Load Balancer
- SSL certificate (ACM)
- Health checks

### 3. Monitoring Stack (`monitoring/`)

**Metrics**
- Prometheus
- Alertmanager integration
- Custom exporters
- Retention policy (15 days)

**Dashboards**
- Grafana
- Pre-built dashboards
- Real-time alerting
- User authentication (SAML/OAuth 2.0)

**Alerting**
- Alertmanager
- Slack/Discord integration
- PagerDuty integration (future)

### 4. CI/CD Pipelines (`ci_cd/`)

**GitHub Actions**
- Main workflow
- Build and test
- Deploy to staging
- Manual approval for production
- Rollback capabilities

**Features**
- Parallel job execution
- Caching for speed
- Artifact storage
- Matrix strategy (multi-version)

### 5. Security (`security/`)

**WAF**
- AWS WAF
- Rate limiting
- IP filtering
- Bot protection

**Secrets**
- AWS Secrets Manager
- Automatic rotation
- Environment variables
- CI/CD integration

---

## 🚀 Usage

### Local Development
```bash
# Initialize Terraform
terraform init

# Plan changes
terraform plan

# Apply changes
terraform apply

# Destroy when done
terraform destroy
```

### Staging Deployment
```bash
export TF_VAR_environment=staging
terraform plan -var-file=staging.tfvars
terraform apply -var-file=staging.tfvars
```

### Production Deployment
```bash
export TF_VAR_environment=production
terraform plan -var-file=production.tfvars
terraform apply -var-file=production.tfvars
```

---

## 📊 Cost Optimization

### Compute Savings
- Use Fargate Spot (70% savings)
- Scale to zero at night
- Right-size containers
- Priority: 🟡 **High**

### Database Savings
- Use reserved instances with 20% discount
- Auto-scale based on traffic
- Storage optimization
- Priority: 🟡 **High**

### Data Transfer
- CloudFront caching (85% hit rate)
- Optimized image formats
- Compression enabled
- Priority: 🟡 **High**

---

## 🔒 Security Best Practices

### 1. Infrastructure
- [ ] Private subnets for all resources
- [ ] Security groups (least privilege)
- [ ] No public endpoints except API
- [ ] VPC endpoints with WAF
- [ ] TLS 1.2+ everywhere
- [ ] API Gateway authentication

### 2. Application
- [ ] Secrets never in code/repo
- [ ] Secrets Manager rotation every 90 days
- [ ] MFA for admin users
- [ ] Rate limiting per user
- [ ] Input validation and sanitization

### 3. Data
- [ ] Encryption at rest and in transit
- [ ] Backups encrypted
- [ ] Automatic deletion after 30 days
- [ ] Compliance logging (GDPR)

### 4. Monitoring
- [ ] Detect and alert on anomalies
- [ ] Track failed login attempts
- [ ] Monitor unusual API usage patterns
- [ ] Integration with security tools

---

## 🚦 Disaster Recovery

### Backup Strategy
- Automated daily backups (database + artifacts)
- Point-in-time recovery
- Multi-region backup (critical data)
- Backup encryption

### Failover
- Multi-AZ deployment
- DNS failover (Route 53)
- Database read replicas
- Cache failover

### Recovery Plan
- RTO (Recovery Time Objective): 15 min (infrastructure)
- RTO (Recovery Time Objective): 1 hour (application)
- Runbook procedures
- Regular drills

---

## 📝 Migration from V1

### State Migration
```python
# V1 state format
{
  "projects": [...],
  "executions": [...],
  "tasks": [...]
}

# V2 state format
{
  "projects": [...],
  "executions": [...],
  "tasks": [...],
  "checkpoints": [...],
  "state_events": [...]
}
```

### Data Migration
```python
# Migrate from SQLite to PostgreSQL
# Migrate codebase structure
# Migrate task dependencies
# Create migration scripts
# Backward compatibility
```

### API Compatibility
- Maintain V1 API endpoints
- Add V2 endpoints with versioning
- Deprecation timeline (6 months)
- Migration guide for users

---

## 🎯 Next Steps

1. **Phase 1 (Immediate)**
   - Create Terraform structure
   - Write initial modules (PostgreSQL, Redis)
   - Set up monitoring stack
   - Document deployment procedures

2. **Phase 2 (1-2 months)**
   - Implement backend infrastructure
   - Implement frontend CD
   - Set up CI/CD
   - Test in staging environment

3. **Phase 3 (Ongoing)**
   - Optimize costs
   - Add more modules (Kubernetes, etc.)
   - Improve observability
   - Add more security features

---

## 📊 Estimated Costs

### Development Environment
- Developer time: ~$500/mo
- Infrastructure: ~$200/mo
- **Total: ~$700/mo**

### Staging Environment
- Infrastructure: ~$500/mo
- Monitoring: ~$100/mo
- **Total: ~$600/mo**

### Production Environment (per 10K users)
- Compute: ~$1,000/mo
- Database: ~$500/mo
- Storage: ~$200/mo
- Monitoring: ~$200/mo
- CDN: ~$100/mo
- **Total: ~$2,000/mo**

### Cost Optimization Potential
- Fargate Spot: -30% compute cost
- Better caching: -20% bandwidth cost
- Right-sizing: -15% database cost
- **Total savings: ~40%**

---

## 📝 Notes

### Key Decisions
1. Start with AWS (mature, good ecosystem)
2. Use managed services (less运维)
3. Terraform for IaC (reproducibility)
4. Gradual migration (don't rush)
5. Focus on reliability over cost (initially)

### Alternatives Considered
- **Google Cloud**: Good, but AWS is more mature
- **Azure**: Good, but Azure is more expensive
- **DigitalOcean**: Good for small projects
- **Self-hosted**: Too much运维 initially
- **Heroku**: Too expensive, too inflexible

---

**Status**: Terraform structure defined
**Date**: 2026-01-13
**Next**: Write actual Terraform modules
