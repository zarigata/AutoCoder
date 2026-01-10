"""
Documentation Agent - Comprehensive documentation generation.

Responsible for:
- README generation
- API documentation (OpenAPI/Swagger)
- Code comments and docstrings
- Architecture documentation
- User guides and tutorials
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


class DocumentationAgent(BaseAgent):
    """
    Agent specialized in generating comprehensive documentation.
    """

    def __init__(self):
        super().__init__(
            agent_type=AgentType.DOCUMENTATION,
            capabilities=[
                AgentCapability.DOCUMENTATION,
                AgentCapability.CODE_ANALYSIS,
                AgentCapability.REVIEW,
            ],
            default_complexity=TaskComplexity.MEDIUM,
        )

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute documentation task.

        Args:
            context: Task execution context

        Returns:
            AgentResult with documentation
        """
        task = context.task

        try:
            task_name_lower = task.name.lower()

            if "readme" in task_name_lower:
                result = await self._generate_readme(context)
            elif "api" in task_name_lower or "openapi" in task_name_lower:
                result = await self._generate_api_docs(context)
            elif "docstring" in task_name_lower or "comment" in task_name_lower:
                result = await self._generate_code_docs(context)
            elif "guide" in task_name_lower or "tutorial" in task_name_lower:
                result = await self._generate_user_guide(context)
            elif "architecture" in task_name_lower:
                result = await self._generate_architecture_docs(context)
            else:
                result = await self._generate_readme(context)

            return result

        except Exception as e:
            return AgentResult(
                success=False,
                output="",
                error_message=f"Documentation generation failed: {str(e)}",
            )

    async def _generate_readme(self, context: AgentContext) -> AgentResult:
        """
        Generate comprehensive README.md file.

        Args:
            context: Task execution context

        Returns:
            AgentResult with README content
        """
        prompt = f"""
You are a technical writer creating a comprehensive README.

Project Details: {context.task.description}
Tech Stack: {context.task_data.get('tech_stack', 'Not specified')}

Generate a professional README.md with:

1. **Project Title & Description**
   - Clear, concise project description
   - Key features and benefits
   - Project status/badges

2. **Table of Contents**
   - For easy navigation

3. **Features**
   - List of key features
   - What makes this project unique

4. **Technologies Used**
   - Programming languages
   - Frameworks and libraries
   - Tools and services

5. **Getting Started**
   - Prerequisites
   - Installation instructions (step-by-step)
   - Configuration (environment variables)
   - Running the application

6. **Usage**
   - Basic usage examples
   - API endpoints (if applicable)
   - Code examples
   - Screenshots (placeholders)

7. **Project Structure**
   - Directory structure explanation
   - Key files and their purposes

8. **Development**
   - Setting up development environment
   - Running tests
   - Linting and formatting
   - Contributing guidelines

9. **Deployment**
   - How to deploy (Docker, cloud platforms)
   - Environment configuration
   - Production considerations

10. **API Reference** (if applicable)
    - Available endpoints
    - Request/response formats
    - Authentication

11. **Testing**
    - How to run tests
    - Test coverage
    - Writing new tests

12. **Troubleshooting**
    - Common issues and solutions
    - FAQ

13. **Contributing**
    - How to contribute
    - Code of conduct
    - Pull request process

14. **License**
    - License information

15. **Contact & Support**
    - How to get help
    - Issue reporting

16. **Acknowledgments**
    - Credits and attributions

Make it professional, well-formatted, and easy to follow.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        readme_content = llm_response.content
        readme_file = f"{context.project_path}/README.md"

        return AgentResult(
            success=True,
            output=readme_content,
            files_created=[readme_file],
            metadata={
                "doc_type": "readme",
                "file": readme_file,
            },
            llm_response=llm_response,
        )

    async def _generate_api_docs(self, context: AgentContext) -> AgentResult:
        """
        Generate API documentation (OpenAPI/Swagger).

        Args:
            context: Task execution context

        Returns:
            AgentResult with API documentation
        """
        api_endpoints = context.task_data.get("endpoints", [])
        framework = context.task_data.get("framework", "")

        prompt = f"""
You are a technical writer creating API documentation.

Project Details: {context.task.description}
Framework: {framework}
Endpoints: {api_endpoints}

Generate comprehensive API documentation including:

1. **OpenAPI/Swagger Specification**
   - OpenAPI 3.0 format
   - All endpoints documented
   - Request/response schemas
   - Authentication schemes
   - Example requests/responses

2. **API Overview**
   - Base URL
   - Authentication methods
   - Rate limiting
   - Error handling

3. **Endpoints Documentation**
   For each endpoint:
   - HTTP method and path
   - Description and purpose
   - Path parameters
   - Query parameters
   - Request body schema
   - Response codes and schemas
   - Example requests (curl, JavaScript, Python)
   - Example responses

4. **Authentication**
   - How to authenticate
   - Token format
   - Token expiration
   - Refresh tokens

5. **Error Responses**
   - Standard error format
   - Common error codes
   - Error handling examples

6. **Rate Limiting**
   - Rate limit rules
   - Headers
   - Handling rate limits

7. **Webhooks** (if applicable)
   - Webhook endpoints
   - Payload formats
   - Signature verification

8. **SDKs and Code Examples**
   - Example code in multiple languages
   - SDK installation instructions

Provide both OpenAPI spec and markdown documentation.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        api_docs = llm_response.content
        files_created = [
            f"{context.project_path}/docs/api/openapi.yaml",
            f"{context.project_path}/docs/api/README.md",
        ]

        return AgentResult(
            success=True,
            output=api_docs,
            files_created=files_created,
            metadata={
                "doc_type": "api_documentation",
                "files": files_created,
            },
            llm_response=llm_response,
        )

    async def _generate_code_docs(self, context: AgentContext) -> AgentResult:
        """
        Generate code comments and docstrings.

        Args:
            context: Task execution context

        Returns:
            AgentResult with documented code
        """
        code_content = context.task_data.get("code", "")
        language = context.task_data.get("language", "python")

        prompt = f"""
You are a technical writer adding comprehensive documentation to code.

Language: {language}
Code to Document: {code_content}

Add comprehensive documentation including:

1. **File/Module Docstring**
   - Purpose of the file/module
   - Key classes/functions
   - Usage examples
   - Author and version info

2. **Class Docstrings**
   - Class purpose and responsibility
   - Attributes with types
   - Usage examples
   - Inheritance information

3. **Function/Method Docstrings**
   - Function purpose
   - Parameters (name, type, description)
   - Return value (type, description)
   - Raises (exceptions with conditions)
   - Examples
   - Notes and warnings

4. **Inline Comments**
   - Complex logic explanation
   - Why decisions were made
   - Performance considerations
   - TODO/FIXME notes

5. **Type Hints** (for Python)
   - Function parameters
   - Return types
   - Variable annotations

Follow language-specific documentation conventions:
- Python: Google-style or NumPy-style docstrings
- JavaScript: JSDoc
- Java: Javadoc
- etc.

Return the fully documented code.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        documented_code = llm_response.content

        return AgentResult(
            success=True,
            output=documented_code,
            metadata={
                "doc_type": "code_documentation",
                "language": language,
            },
            llm_response=llm_response,
        )

    async def _generate_user_guide(self, context: AgentContext) -> AgentResult:
        """
        Generate user guide or tutorial.

        Args:
            context: Task execution context

        Returns:
            AgentResult with user guide
        """
        guide_type = context.task_data.get("guide_type", "user_guide")

        prompt = f"""
You are a technical writer creating a user guide.

Project Details: {context.task.description}
Guide Type: {guide_type}

Create a comprehensive user guide including:

1. **Introduction**
   - What this guide covers
   - Who should read this
   - Prerequisites

2. **Getting Started**
   - Initial setup
   - First-time configuration
   - Quick start tutorial

3. **Core Concepts**
   - Key terminology
   - How the system works
   - Architecture overview (user perspective)

4. **Step-by-Step Tutorials**
   - Common workflows
   - Detailed instructions with screenshots
   - Best practices

5. **Feature Documentation**
   For each major feature:
   - What it does
   - How to use it
   - Configuration options
   - Examples
   - Tips and tricks

6. **Advanced Usage**
   - Power user features
   - Customization options
   - Integrations
   - Scripting/automation

7. **Troubleshooting**
   - Common problems and solutions
   - Error messages explained
   - Debug mode
   - Getting help

8. **FAQ**
   - Frequently asked questions
   - Quick answers

9. **Best Practices**
   - Recommended workflows
   - Security considerations
   - Performance tips

10. **Glossary**
    - Terms and definitions

Make it beginner-friendly with clear explanations and examples.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        user_guide = llm_response.content
        guide_file = f"{context.project_path}/docs/user_guide.md"

        return AgentResult(
            success=True,
            output=user_guide,
            files_created=[guide_file],
            metadata={
                "doc_type": "user_guide",
                "file": guide_file,
            },
            llm_response=llm_response,
        )

    async def _generate_architecture_docs(self, context: AgentContext) -> AgentResult:
        """
        Generate architecture documentation.

        Args:
            context: Task execution context

        Returns:
            AgentResult with architecture documentation
        """
        prompt = f"""
You are a technical writer documenting system architecture.

Project Details: {context.task.description}
Architecture Context: {context.task_data.get('architecture', 'Full system')}

Create comprehensive architecture documentation including:

1. **Architecture Overview**
   - System purpose and scope
   - High-level architecture
   - Key components
   - Technology stack rationale

2. **Architecture Diagrams**
   - System architecture diagram (Mermaid)
   - Component diagram
   - Deployment diagram
   - Data flow diagram

3. **Component Documentation**
   For each major component:
   - Purpose and responsibilities
   - Technologies used
   - APIs and interfaces
   - Dependencies
   - Configuration

4. **Data Architecture**
   - Database schema
   - Data models
   - Data flow
   - Data storage strategy
   - Caching strategy

5. **Integration Architecture**
   - External systems
   - APIs consumed/provided
   - Message queues
   - Event streams

6. **Security Architecture**
   - Authentication flow
   - Authorization model
   - Data encryption
   - Network security

7. **Scalability & Performance**
   - Scaling strategy
   - Load balancing
   - Caching layers
   - Performance considerations

8. **Deployment Architecture**
   - Infrastructure overview
   - Deployment process
   - Environment configuration
   - Monitoring and logging

9. **Design Decisions**
   - Key architectural decisions
   - Tradeoffs considered
   - Alternatives evaluated

10. **Future Considerations**
    - Planned improvements
    - Technical debt
    - Scalability roadmap

Include Mermaid diagrams where appropriate.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.HIGH,
        )

        arch_docs = llm_response.content
        arch_file = f"{context.project_path}/docs/architecture/README.md"

        return AgentResult(
            success=True,
            output=arch_docs,
            files_created=[arch_file],
            metadata={
                "doc_type": "architecture_documentation",
                "file": arch_file,
            },
            llm_response=llm_response,
        )


# Create singleton instance
documentation_agent = DocumentationAgent()
