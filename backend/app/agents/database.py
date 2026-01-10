"""
Database Design Agent - Schema optimization and database management.

Responsible for:
- Database schema design
- Migration scripts generation
- Query optimization
- Indexing strategies
- Data modeling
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


class DatabaseAgent(BaseAgent):
    """
    Agent specialized in database design and optimization.
    """

    def __init__(self):
        super().__init__(
            agent_type=AgentType.DATABASE,
            capabilities=[
                AgentCapability.DATABASE_DESIGN,
                AgentCapability.SCHEMA_OPTIMIZATION,
                AgentCapability.CODE_GENERATION,
                AgentCapability.REVIEW,
            ],
            default_complexity=TaskComplexity.MEDIUM,
        )

    async def execute(self, context: AgentContext) -> AgentResult:
        """
        Execute database design task.

        Args:
            context: Task execution context

        Returns:
            AgentResult with database design and implementation
        """
        task = context.task

        try:
            # Route to appropriate method based on task
            if "schema" in task.name.lower() or "design" in task.name.lower():
                result = await self._design_schema(context)
            elif "migration" in task.name.lower():
                result = await self._create_migration(context)
            elif "optimize" in task.name.lower() or "index" in task.name.lower():
                result = await self._optimize_queries(context)
            elif "model" in task.name.lower():
                result = await self._create_data_model(context)
            elif "review" in task.name.lower():
                result = await self._review_database(context)
            else:
                result = await self._design_schema(context)

            return result

        except Exception as e:
            return AgentResult(
                success=False,
                output="",
                error_message=f"Database design failed: {str(e)}",
            )

    async def _design_schema(self, context: AgentContext) -> AgentResult:
        """
        Design database schema.

        Args:
            context: Task execution context

        Returns:
            AgentResult with schema design
        """
        prompt = f"""
You are an expert database architect. Design a comprehensive database schema for:

Requirements: {context.task.description}

Database Type: {context.task_data.get('database_type', 'PostgreSQL')}

Provide a complete database schema design including:

1. **Entity-Relationship Diagram**
   - Entities and their attributes
   - Relationships (one-to-one, one-to-many, many-to-many)
   - Cardinality and participation
   - ER diagram in Mermaid format

2. **Table Definitions**
   - Table names (plural, snake_case)
   - Columns with data types
   - Primary keys
   - Foreign keys
   - Unique constraints
   - Check constraints
   - Default values

3. **Indexes**
   - Primary indexes
   - Foreign key indexes
   - Composite indexes
   - Unique indexes
   - Full-text indexes (if applicable)
   - Justification for each index

4. **Data Types**
   - Appropriate type selection
   - VARCHAR lengths
   - Numeric precision
   - Timestamp with/without timezone
   - JSON/JSONB usage

5. **Normalization**
   - Normalization level (1NF, 2NF, 3NF, BCNF)
   - Denormalization decisions (if any)
   - Justification

6. **Performance Considerations**
   - Partitioning strategy (if needed)
   - Sharding approach (if needed)
   - Caching strategy
   - Query patterns

7. **Security**
   - Row-level security
   - Column encryption (if needed)
   - Audit logging
   - Access control

8. **SQL DDL**
   - Complete CREATE TABLE statements
   - CREATE INDEX statements
   - Constraints
   - Sequences (for PostgreSQL)

Provide production-ready SQL with detailed comments.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            complexity=TaskComplexity.HIGH,
            task_type="database_schema",
        )

        schema_design = llm_response.content

        database_type = context.task_data.get('database_type', 'PostgreSQL').lower()
        file_extension = 'sql'
        if 'mongo' in database_type:
            file_extension = 'js'

        return AgentResult(
            success=True,
            output=schema_design,
            files_created=[
                f"{context.workspace_path}/database/schema.{file_extension}",
                f"{context.workspace_path}/docs/database-design.md",
            ],
            metadata={
                "database_type": database_type,
                "design_type": "schema",
            },
            llm_response=llm_response,
        )

    async def _create_migration(self, context: AgentContext) -> AgentResult:
        """
        Create database migration script.

        Args:
            context: Task execution context

        Returns:
            AgentResult with migration script
        """
        prompt = f"""
You are a database migration expert. Create a migration script for:

Migration Description: {context.task.description}

Current Schema: {context.task_data.get('current_schema', 'Not provided')}

Target Changes: {context.task_data.get('target_changes', context.task.description)}

Database Type: {context.task_data.get('database_type', 'PostgreSQL')}

ORM/Migration Tool: {context.task_data.get('migration_tool', 'Raw SQL')}

Create a comprehensive migration including:

1. **Migration Metadata**
   - Migration version/timestamp
   - Description
   - Dependencies (previous migrations)

2. **Up Migration**
   - Schema changes (ALTER TABLE, CREATE TABLE, etc.)
   - Data transformations (if needed)
   - Index creation
   - Constraint additions
   - Proper ordering to avoid conflicts

3. **Down Migration (Rollback)**
   - Reverse all changes
   - Data restoration strategy
   - Index removal
   - Constraint removal

4. **Data Safety**
   - Backup recommendations
   - Transaction boundaries
   - Rollback strategy
   - Data validation queries

5. **Performance Considerations**
   - Estimated execution time
   - Locking concerns
   - Concurrent operations
   - Index creation (CONCURRENTLY if supported)

6. **Validation Queries**
   - Pre-migration checks
   - Post-migration verification
   - Data integrity checks

7. **Production Deployment Notes**
   - Downtime requirements
   - Blue-green deployment considerations
   - Rollback procedure
   - Communication plan

Provide complete, tested migration code with safeguards.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            complexity=TaskComplexity.HIGH,
            task_type="database_migration",
        )

        migration_script = llm_response.content

        # Generate timestamp-based migration filename
        import datetime
        timestamp = datetime.datetime.now().strftime("%Y%m%d%H%M%S")
        migration_name = context.task.name.lower().replace(" ", "_")

        return AgentResult(
            success=True,
            output=migration_script,
            files_created=[
                f"{context.workspace_path}/database/migrations/{timestamp}_{migration_name}.sql",
            ],
            metadata={
                "migration_timestamp": timestamp,
                "design_type": "migration",
            },
            llm_response=llm_response,
        )

    async def _optimize_queries(self, context: AgentContext) -> AgentResult:
        """
        Optimize database queries and indexes.

        Args:
            context: Task execution context

        Returns:
            AgentResult with optimization recommendations
        """
        prompt = f"""
You are a database performance optimization expert. Optimize:

Query/Queries: {context.task.description}

Current Query: {context.task_data.get('current_query', 'Not provided')}

Current Schema: {context.task_data.get('current_schema', 'Not provided')}

Database Type: {context.task_data.get('database_type', 'PostgreSQL')}

Provide comprehensive optimization including:

1. **Query Analysis**
   - Current execution plan (explain if provided)
   - Bottlenecks identified
   - Performance metrics (rows scanned, execution time)
   - N+1 query problems

2. **Optimized Query**
   - Rewritten query
   - Explanation of changes
   - Expected performance improvement
   - Alternative approaches

3. **Index Recommendations**
   - New indexes needed
   - Composite index suggestions
   - Covering indexes
   - Index maintenance considerations
   - CREATE INDEX statements

4. **Schema Optimizations**
   - Denormalization opportunities
   - Materialized views
   - Partitioning suggestions
   - Data type optimizations

5. **Query Patterns**
   - Use of EXISTS vs IN vs JOIN
   - Subquery optimization
   - CTE (Common Table Expression) usage
   - Window functions

6. **Caching Strategy**
   - Query results caching
   - Application-level caching
   - Database-level caching (query cache, buffer pool)
   - Cache invalidation strategy

7. **Monitoring**
   - Key metrics to track
   - Alert thresholds
   - Slow query logging
   - Query plan changes

8. **Testing**
   - Performance benchmarks
   - Load testing recommendations
   - Before/after comparisons
   - Regression testing

Provide specific, actionable optimizations with expected impact.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            complexity=TaskComplexity.HIGH,
            task_type="query_optimization",
        )

        optimization_plan = llm_response.content

        return AgentResult(
            success=True,
            output=optimization_plan,
            metadata={
                "optimization_type": "query_and_index",
                "design_type": "optimization",
            },
            llm_response=llm_response,
        )

    async def _create_data_model(self, context: AgentContext) -> AgentResult:
        """
        Create data models/ORM classes.

        Args:
            context: Task execution context

        Returns:
            AgentResult with data model code
        """
        prompt = f"""
You are a data modeling expert. Create data models for:

Requirements: {context.task.description}

Schema: {context.task_data.get('schema', 'Design from requirements')}

Language/ORM: {context.task_data.get('orm', 'SQLAlchemy (Python)')}

Database Type: {context.task_data.get('database_type', 'PostgreSQL')}

Create comprehensive data models including:

1. **Model Classes**
   - Class definitions
   - Field/column definitions
   - Data types
   - Constraints (nullable, unique, etc.)
   - Default values

2. **Relationships**
   - One-to-many relationships
   - Many-to-many relationships
   - One-to-one relationships
   - Lazy vs eager loading
   - Cascade behaviors

3. **Validations**
   - Field-level validators
   - Model-level validators
   - Custom validation methods
   - Error messages

4. **Methods**
   - Instance methods
   - Class methods
   - Properties
   - Query methods

5. **Serialization**
   - To dict/JSON methods
   - From dict/JSON methods
   - API serializers
   - Nested serialization

6. **Indexes and Constraints**
   - Model-level index definitions
   - Unique constraints
   - Check constraints
   - Composite indexes

7. **Migration Support**
   - Automatic migration generation
   - Custom migration hints
   - Default data

8. **Documentation**
   - Docstrings
   - Field descriptions
   - Usage examples
   - Relationship documentation

Provide production-ready model code with comprehensive documentation.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            complexity=TaskComplexity.MEDIUM,
            task_type="data_modeling",
        )

        model_code = llm_response.content

        # Determine file path based on language/ORM
        orm = context.task_data.get('orm', 'SQLAlchemy').lower()
        if 'sqlalchemy' in orm or 'python' in orm:
            file_path = f"{context.workspace_path}/models/{context.task.name}.py"
        elif 'django' in orm:
            file_path = f"{context.workspace_path}/models.py"
        elif 'typeorm' in orm or 'prisma' in orm:
            file_path = f"{context.workspace_path}/models/{context.task.name}.ts"
        else:
            file_path = f"{context.workspace_path}/models/{context.task.name}.py"

        return AgentResult(
            success=True,
            output=model_code,
            files_created=[file_path],
            metadata={
                "orm": orm,
                "design_type": "data_model",
            },
            llm_response=llm_response,
        )

    async def _review_database(self, context: AgentContext) -> AgentResult:
        """
        Review database design and implementation.

        Args:
            context: Task execution context

        Returns:
            AgentResult with review feedback
        """
        prompt = f"""
You are a senior database architect reviewing a database design. Review:

Schema/Models: {context.task.description}

Current Implementation: {context.task_data.get('current_implementation', 'Not provided')}

Provide a comprehensive database review including:

1. **Schema Design**
   - Normalization level appropriateness
   - Table structure quality
   - Naming conventions
   - Data type selections

2. **Relationships**
   - Foreign key integrity
   - Relationship cardinality
   - Cascade behaviors
   - Orphaned records prevention

3. **Indexes**
   - Index coverage
   - Missing indexes
   - Redundant indexes
   - Index selectivity

4. **Performance**
   - Query performance concerns
   - Scalability issues
   - Partitioning needs
   - Caching opportunities

5. **Data Integrity**
   - Constraints (PK, FK, unique, check)
   - NULL handling
   - Default values
   - Triggers (if any)

6. **Security**
   - Sensitive data handling
   - Encryption needs
   - Access control
   - Audit logging

7. **Maintenance**
   - Migration strategy
   - Backup/restore considerations
   - Archival strategy
   - Monitoring approach

8. **Best Practices**
   - Industry standards compliance
   - Common anti-patterns
   - Documentation quality
   - Testing coverage

9. **Recommendations**
   - Critical issues (fix immediately)
   - Important improvements (fix soon)
   - Nice-to-have enhancements
   - Future considerations

Rate each category (1-5) and provide specific, actionable recommendations.
        """

        llm_response = await self.generate_with_llm(
            prompt=prompt,
            complexity=TaskComplexity.HIGH,
            task_type="database_review",
        )

        review = llm_response.content

        return AgentResult(
            success=True,
            output=review,
            metadata={
                "review_type": "database",
            },
            llm_response=llm_response,
        )


# Create singleton instance
database_agent = DatabaseAgent()
