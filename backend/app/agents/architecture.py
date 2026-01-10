"""
Architecture Agent - System design and architectural decisions.

Responsible for:
- Designing system architecture
- Selecting design patterns
- Making technology stack recommendations
- Creating architectural diagrams
- Planning scalability and microservices design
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


class ArchitectureAgent(BaseAgent):
    """
    Agent specialized in system architecture and design decisions.
    """

    def __init__(self):
        super().__init__(
            agent_type=AgentType.ARCHITECTURE,
            capabilities=[
                AgentCapability.ARCHITECTURE_DESIGN,
                AgentCapability.SYSTEM_DESIGN,
                AgentCapability.REVIEW,
                AgentCapability.PLANNING,
            ],
            default_complexity=TaskComplexity.HIGH,  # Architecture requires deep thinking
        )

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute architecture design task.

        Args:
            context: Task execution context

        Returns:
            AgentResult with design decisions and diagrams
        """
        task = context.task

        try:
            # Analyze requirements and design architecture
            if "design" in task.name.lower() or "architecture" in task.name.lower():
                result = await self._design_architecture(context)
            elif "review" in task.name.lower():
                result = await self._review_architecture(context)
            elif "diagram" in task.name.lower():
                result = await self._create_diagram(context)
            else:
                result = await self._design_architecture(context)

            return result

        except Exception as e:
            return AgentResult(
                success=False,
                output="",
                error_message=f"Architecture design failed: {str(e)}",
            )

    async def _design_architecture(self, context: AgentContext) -> AgentResult:
        """
        Design system architecture from requirements.

        Args:
            context: Task execution context

        Returns:
            AgentResult with architecture design
        """
        prompt = f"""
You are an expert system architect. Design a comprehensive architecture for the following requirements:

Requirements: {context.task.description}

Provide a detailed architecture design including:

1. **System Overview**
   - High-level architecture description
   - Key components and their responsibilities
   - Communication patterns between components

2. **Technology Stack**
   - Backend technologies and frameworks (with justification)
   - Frontend technologies (if applicable)
   - Database selection and rationale
   - Infrastructure and deployment platform

3. **Design Patterns**
   - Architectural patterns (e.g., microservices, monolith, layered)
   - Design patterns to be used (e.g., MVC, Repository, Factory)
   - Why these patterns are appropriate

4. **Scalability Strategy**
   - Horizontal vs vertical scaling approach
   - Load balancing strategy
   - Caching layers
   - Database scaling (sharding, read replicas, etc.)

5. **Data Flow**
   - How data moves through the system
   - Data storage strategy
   - Data consistency approach

6. **Security Architecture**
   - Authentication and authorization approach
   - Data encryption strategy
   - API security

7. **Infrastructure**
   - Deployment architecture (Docker, Kubernetes, serverless)
   - Cloud provider recommendations
   - CI/CD pipeline structure

8. **Diagrams**
   - Provide Mermaid diagram code for:
     a) System architecture diagram
     b) Data flow diagram
     c) Deployment architecture

Format your response as structured markdown with clear sections.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.HIGH,
        )

        # Extract architecture design
        architecture_design = llm_response.content

        # Save architecture document
        architecture_file = f"{context.workspace_path}/docs/architecture.md"

        return AgentResult(
            success=True,
            output=architecture_design,
            files_created=[architecture_file],
            metadata={
                "architecture_file": architecture_file,
                "design_type": "system_architecture",
            },
            llm_response=llm_response,
        )

    async def _review_architecture(self, context: AgentContext) -> AgentResult:
        """
        Review existing architecture for improvements.

        Args:
            context: Task execution context

        Returns:
            AgentResult with architecture review
        """
        prompt = f"""
You are an expert system architect reviewing an existing architecture.

Current Architecture: {context.task_data.get('current_architecture', 'Not provided')}

Review Requirements: {context.task.description}

Provide a comprehensive architecture review including:

1. **Strengths**
   - What works well in the current architecture
   - Good design decisions

2. **Weaknesses**
   - Areas that need improvement
   - Potential bottlenecks
   - Technical debt

3. **Scalability Assessment**
   - Can the architecture scale?
   - What are the scaling limitations?

4. **Security Assessment**
   - Security strengths and vulnerabilities
   - Compliance considerations

5. **Recommendations**
   - Specific improvements with priorities (High/Medium/Low)
   - Migration path if major changes needed
   - Incremental improvement steps

6. **Modern Best Practices**
   - How the architecture compares to current industry standards
   - Technologies to consider adopting

Format your response as a detailed review document in markdown.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.HIGH,
        )

        review = llm_response.content

        return AgentResult(
            success=True,
            output=review,
            metadata={
                "review_type": "architecture_review",
            },
            llm_response=llm_response,
        )

    async def _create_diagram(self, context: AgentContext) -> AgentResult:
        """
        Create architectural diagrams.

        Args:
            context: Task execution context

        Returns:
            AgentResult with diagram code
        """
        prompt = f"""
Create Mermaid diagram code for the following architecture:

Description: {context.task.description}

Provide Mermaid diagrams for:

1. **System Architecture Diagram**
   - Show all major components
   - Show data flow between components
   - Include external systems

2. **Deployment Diagram**
   - Show deployment structure
   - Include infrastructure components
   - Show network boundaries

3. **Data Flow Diagram**
   - Show how data moves through the system
   - Include data stores
   - Show transformations

Provide clean, well-formatted Mermaid code that can be rendered directly.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            context=context,
            complexity=TaskComplexity.MEDIUM,
        )

        diagrams = llm_response.content

        return AgentResult(
            success=True,
            output=diagrams,
            metadata={
                "diagram_type": "architecture_diagrams",
            },
            llm_response=llm_response,
        )


# Create singleton instance
architecture_agent = ArchitectureAgent()
