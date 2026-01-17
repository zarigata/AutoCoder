# Contributing to AutoCoder V2.0

Thank you for your interest in contributing to AutoCoder! This document provides guidelines and instructions for contributing.

## 🚀 Getting Started

### Prerequisites

- Python 3.9 or higher
- Node.js 18+ (for frontend)
- Docker (optional, for containerized development)
- Ollama (for local LLM testing)

### Development Setup

1. **Clone the repository**
```bash
git clone https://github.com/autocoder/autocoder.git
cd autocoder
```

2. **Install dependencies**
```bash
make install
# or
pip install -e ".[dev]"
```

3. **Set up environment**
```bash
cp .env.example .env
# Edit .env with your configuration
```

4. **Run tests**
```bash
make test
```

## 📝 Development Workflow

### Code Style

We use the following tools to maintain code quality:

- **Black** for code formatting
- **Ruff** for linting
- **MyPy** for type checking

Run before committing:
```bash
make format
make lint
```

### Commit Messages

Follow conventional commits format:

```
<type>(<scope>): <subject>

<body>

<footer>
```

Types:
- `feat`: New feature
- `fix`: Bug fix
- `docs`: Documentation changes
- `style`: Code style changes (formatting, etc.)
- `refactor`: Code refactoring
- `test`: Adding or updating tests
- `chore`: Maintenance tasks

Example:
```
feat(agents): add optimizer agent for code performance

- Implement OptimizerAgent class
- Add performance profiling
- Integrate with agent orchestrator

Closes #123
```

### Branch Naming

- `feature/description` - New features
- `fix/description` - Bug fixes
- `docs/description` - Documentation
- `refactor/description` - Code refactoring

## 🧪 Testing

### Running Tests

```bash
# All tests
make test

# Specific test file
pytest tests/test_agents.py -v

# With coverage
pytest --cov=autocoder --cov-report=html
```

### Writing Tests

- Place tests in `tests/` directory
- Use descriptive test names: `test_<functionality>_<scenario>`
- Follow AAA pattern: Arrange, Act, Assert
- Mock external dependencies

Example:
```python
import pytest
from autocoder.agents.coder import CoderAgent

@pytest.mark.asyncio
async def test_coder_agent_generates_valid_code():
    # Arrange
    agent = CoderAgent(mock_llm_orchestrator)
    task = "Create a hello world function"
    
    # Act
    result = await agent.execute(task)
    
    # Assert
    assert result.status == AgentStatus.SUCCESS
    assert "def hello" in result.output["code"]
```

## 🏗️ Architecture

### Project Structure

```
autocoder/
├── src/autocoder/
│   ├── agents/          # Agent implementations
│   ├── cli/             # CLI interface
│   ├── core/            # Core configuration
│   ├── llm/             # LLM providers and orchestration
│   ├── rag/             # RAG system
│   ├── server/          # FastAPI server
│   └── mcp/             # MCP integrations
├── tests/               # Test suite
├── frontend/            # React web UI
└── docs/                # Documentation
```

### Adding a New Agent

1. Create agent file in `src/autocoder/agents/`
2. Inherit from `Agent` base class
3. Implement `execute()` method
4. Add to agent orchestrator
5. Write tests
6. Update documentation

Example:
```python
from autocoder.agents.base import Agent, AgentResult, AgentStatus

class MyAgent(Agent):
    def __init__(self, llm_orchestrator):
        super().__init__(
            name="MyAgent",
            description="what this agent does",
            llm_orchestrator=llm_orchestrator
        )
    
    async def execute(self, task: str, context: Optional[Dict] = None) -> AgentResult:
        # Implementation
        pass
```

### Adding a New LLM Provider

1. Create provider in `src/autocoder/llm/providers.py`
2. Inherit from `LLMProvider`
3. Implement required methods
4. Add to orchestrator initialization
5. Update configuration
6. Write tests

## 📚 Documentation

- Update README.md for user-facing changes
- Add docstrings to all public functions/classes
- Update API documentation for endpoint changes
- Add examples for new features

## 🐛 Bug Reports

When reporting bugs, include:

1. **Description**: Clear description of the issue
2. **Steps to reproduce**: Minimal steps to reproduce
3. **Expected behavior**: What should happen
4. **Actual behavior**: What actually happens
5. **Environment**: OS, Python version, AutoCoder version
6. **Logs**: Relevant error messages or logs

## 💡 Feature Requests

When suggesting features:

1. **Use case**: Describe the problem you're solving
2. **Proposed solution**: Your suggested implementation
3. **Alternatives**: Other approaches considered
4. **Additional context**: Screenshots, examples, etc.

## 🔍 Code Review Process

1. All changes require a pull request
2. At least one approval from maintainers
3. All tests must pass
4. Code coverage should not decrease
5. Documentation must be updated

## 📜 License

By contributing, you agree that your contributions will be licensed under the MIT License.

## 🙏 Recognition

Contributors will be recognized in:
- README.md contributors section
- Release notes
- Project documentation

## 💬 Communication

- **GitHub Issues**: Bug reports and feature requests
- **GitHub Discussions**: Questions and general discussion
- **Discord**: Real-time chat and support

## ❓ Questions?

If you have questions, feel free to:
- Open a GitHub Discussion
- Join our Discord server
- Email: dev@autocoder.dev

Thank you for contributing to AutoCoder! 🚀
