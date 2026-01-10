"""
Security Agent - Vulnerability scanning and secure coding practices.

Responsible for:
- Security best practices enforcement
- Vulnerability scanning (OWASP, CVE)
- Secrets detection and management
- Authentication/authorization implementation
- Security audit reports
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


class SecurityAgent(BaseAgent):
    """
    Agent specialized in security, vulnerability scanning, and secure coding.
    """

    def __init__(self):
        super().__init__(
            agent_type=AgentType.SECURITY,
            capabilities=[
                AgentCapability.SECURITY_AUDIT,
                AgentCapability.VULNERABILITY_SCAN,
                AgentCapability.CODE_ANALYSIS,
                AgentCapability.REVIEW,
            ],
            default_complexity=TaskComplexity.HIGH,  # Security requires careful analysis
        )

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute security task.

        Args:
            context: Task execution context

        Returns:
            AgentResult with security analysis/fixes
        """
        task = context.task

        try:
            task_name_lower = task.name.lower()

            if "audit" in task_name_lower or "scan" in task_name_lower:
                result = await self._security_audit(context)
            elif "authentication" in task_name_lower or "auth" in task_name_lower:
                result = await self._implement_authentication(context)
            elif "secrets" in task_name_lower:
                result = await self._detect_secrets(context)
            elif "vulnerability" in task_name_lower:
                result = await self._scan_vulnerabilities(context)
            else:
                result = await self._security_audit(context)

            return result

        except Exception as e:
            return AgentResult(
                success=False,
                output="",
                error_message=f"Security task failed: {str(e)}",
            )

    async def _security_audit(self, context: AgentContext) -> AgentResult:
        """
        Perform comprehensive security audit.

        Args:
            context: Task execution context

        Returns:
            AgentResult with security audit report
        """
        prompt = f"""
You are a cybersecurity expert performing a security audit.

Project Details: {context.task.description}
Code Context: {context.task_data.get('code_context', 'Full project')}

Perform a comprehensive security audit covering:

1. **OWASP Top 10 Analysis**
   - Check for each OWASP Top 10 vulnerability:
     * Injection (SQL, NoSQL, Command, etc.)
     * Broken Authentication
     * Sensitive Data Exposure
     * XML External Entities (XXE)
     * Broken Access Control
     * Security Misconfiguration
     * Cross-Site Scripting (XSS)
     * Insecure Deserialization
     * Using Components with Known Vulnerabilities
     * Insufficient Logging & Monitoring

2. **Authentication & Authorization**
   - Authentication mechanism review
   - Session management security
   - Password policies
   - Token handling (JWT, OAuth, etc.)
   - Role-based access control (RBAC)

3. **Data Security**
   - Data encryption at rest
   - Data encryption in transit (TLS/SSL)
   - Sensitive data handling
   - PII protection
   - Database security

4. **API Security**
   - Rate limiting
   - Input validation
   - Output encoding
   - API authentication
   - CORS configuration

5. **Infrastructure Security**
   - Container security
   - Secret management
   - Network security
   - Firewall rules
   - Security groups

6. **Code Security**
   - Hardcoded credentials check
   - Unsafe functions usage
   - Buffer overflow risks
   - Race conditions
   - Error handling security

7. **Compliance**
   - GDPR considerations
   - PCI DSS (if applicable)
   - HIPAA (if applicable)
   - Data retention policies

For each issue found:
- Severity: Critical/High/Medium/Low
- Description: What the issue is
- Location: Where it occurs
- Impact: What could happen
- Remediation: How to fix it
- Code Example: Secure code snippet

Provide a detailed security audit report with actionable recommendations.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.HIGH,
        )

        audit_report = llm_response.content
        report_file = f"{context.workspace_path}/security/audit_report.md"

        return AgentResult(
            success=True,
            output=audit_report,
            files_created=[report_file],
            metadata={
                "report_type": "security_audit",
                "report_file": report_file,
            },
            llm_response=llm_response,
        )

    async def _implement_authentication(self, context: AgentContext) -> AgentResult:
        """
        Implement secure authentication system.

        Args:
            context: Task execution context

        Returns:
            AgentResult with authentication implementation
        """
        auth_type = context.task_data.get("auth_type", "jwt")
        tech_stack = context.task_data.get("tech_stack", "")

        prompt = f"""
You are a security expert implementing authentication.

Project Details: {context.task.description}
Authentication Type: {auth_type}
Tech Stack: {tech_stack}

Implement a secure authentication system including:

1. **User Registration**
   - Email validation
   - Strong password requirements
   - Password hashing (bcrypt, Argon2)
   - Email verification
   - Rate limiting

2. **User Login**
   - Secure credential verification
   - Brute force protection
   - Account lockout mechanism
   - Failed login tracking
   - Multi-factor authentication (optional)

3. **Session Management**
   - Secure token generation (JWT, session tokens)
   - Token expiration
   - Token refresh mechanism
   - Secure storage
   - Logout functionality

4. **Password Management**
   - Password reset flow
   - Secure reset token generation
   - Token expiration
   - Password change functionality

5. **Authorization**
   - Role-based access control
   - Permission checking middleware
   - Resource-level authorization
   - API endpoint protection

6. **Security Best Practices**
   - HTTPS enforcement
   - Secure cookie settings
   - CSRF protection
   - XSS prevention
   - SQL injection prevention

7. **Testing**
   - Unit tests for auth functions
   - Integration tests for auth flows
   - Security test cases

Provide complete, production-ready authentication code with security comments.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.HIGH,
        )

        auth_implementation = llm_response.content
        files_created = [
            f"{context.project_path}/auth/authentication.py",
            f"{context.project_path}/auth/authorization.py",
            f"{context.project_path}/tests/test_auth.py",
        ]

        return AgentResult(
            success=True,
            output=auth_implementation,
            files_created=files_created,
            metadata={
                "implementation_type": "authentication",
                "auth_type": auth_type,
            },
            llm_response=llm_response,
        )

    async def _detect_secrets(self, context: AgentContext) -> AgentResult:
        """
        Detect and report hardcoded secrets.

        Args:
            context: Task execution context

        Returns:
            AgentResult with secrets detection report
        """
        prompt = f"""
You are a security expert detecting hardcoded secrets and credentials.

Project Path: {context.project_path}
Scope: {context.task.description}

Scan for hardcoded secrets including:

1. **API Keys & Tokens**
   - AWS access keys
   - API tokens
   - OAuth tokens
   - GitHub tokens
   - Third-party API keys

2. **Database Credentials**
   - Database passwords
   - Connection strings with credentials
   - Database URLs

3. **Encryption Keys**
   - Private keys
   - Encryption secrets
   - JWT secrets
   - Session secrets

4. **Passwords**
   - Hardcoded passwords
   - Default passwords
   - Test passwords in production code

5. **Certificates**
   - SSL/TLS certificates
   - Private certificate keys

For each secret found:
- Type: What kind of secret
- Location: File path and line number
- Severity: Critical/High/Medium
- Recommendation: How to fix (environment variables, secret managers)
- Example: Secure alternative

Also provide:
- .gitignore recommendations
- Environment variable setup guide
- Secret management best practices

Generate a comprehensive secrets detection report.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        secrets_report = llm_response.content
        report_file = f"{context.workspace_path}/security/secrets_report.md"

        return AgentResult(
            success=True,
            output=secrets_report,
            files_created=[report_file],
            metadata={
                "report_type": "secrets_detection",
                "report_file": report_file,
            },
            llm_response=llm_response,
        )

    async def _scan_vulnerabilities(self, context: AgentContext) -> AgentResult:
        """
        Scan for known vulnerabilities in dependencies.

        Args:
            context: Task execution context

        Returns:
            AgentResult with vulnerability report
        """
        prompt = f"""
You are a security expert scanning for vulnerabilities.

Project Details: {context.task.description}
Dependencies: {context.task_data.get('dependencies', 'Check package files')}

Perform vulnerability scanning including:

1. **Dependency Vulnerabilities**
   - Check for known CVEs in dependencies
   - Check for outdated packages
   - Check for packages with known security issues
   - Recommend secure alternatives

2. **Dependency Risk Assessment**
   - Analyze dependency tree depth
   - Check for abandoned packages
   - Assess maintainer activity
   - License compliance issues

3. **Version Recommendations**
   - Suggest secure version updates
   - Breaking change warnings
   - Update priority (Critical/High/Medium/Low)

4. **Remediation Steps**
   - How to update safely
   - Alternative packages if needed
   - Configuration changes required

5. **Automated Scanning**
   - Recommend scanning tools
   - CI/CD integration for ongoing scanning
   - Alerting setup

Generate a detailed vulnerability report with remediation steps.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        vuln_report = llm_response.content
        report_file = f"{context.workspace_path}/security/vulnerability_report.md"

        return AgentResult(
            success=True,
            output=vuln_report,
            files_created=[report_file],
            metadata={
                "report_type": "vulnerability_scan",
                "report_file": report_file,
            },
            llm_response=llm_response,
        )


# Create singleton instance
security_agent = SecurityAgent()
