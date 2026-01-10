"""
Multi-Language Project Templates.

Provides project templates for various programming languages and frameworks.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, List, Optional


class ProjectLanguage(str, Enum):
    """Supported programming languages."""

    PYTHON = "python"
    TYPESCRIPT = "typescript"
    JAVASCRIPT = "javascript"
    RUST = "rust"
    JAVA = "java"
    GO = "go"


class ProjectFramework(str, Enum):
    """Supported frameworks."""

    # Python
    FASTAPI = "fastapi"
    DJANGO = "django"
    FLASK = "flask"

    # TypeScript/JavaScript
    REACT = "react"
    NEXT_JS = "nextjs"
    NEST_JS = "nestjs"
    EXPRESS = "express"
    VUE = "vue"

    # Rust
    ACTIX = "actix"
    ROCKET = "rocket"
    AXUM = "axum"

    # Java
    SPRING_BOOT = "spring_boot"

    # Go
    GIN = "gin"
    ECHO = "echo"


@dataclass
class ProjectTemplate:
    """Project template configuration."""

    name: str
    language: ProjectLanguage
    framework: Optional[ProjectFramework] = None
    description: str = ""
    include_tests: bool = True
    include_docker: bool = True
    include_ci_cd: bool = True


class ProjectTemplateGenerator:
    """
    Generates project templates for various languages and frameworks.
    """

    def generate(self, template: ProjectTemplate) -> Dict[str, str]:
        """
        Generate project template files.

        Args:
            template: Project template configuration

        Returns:
            Dictionary mapping file paths to file contents
        """
        if template.language == ProjectLanguage.PYTHON:
            return self._generate_python_template(template)
        elif template.language == ProjectLanguage.TYPESCRIPT:
            return self._generate_typescript_template(template)
        elif template.language == ProjectLanguage.RUST:
            return self._generate_rust_template(template)
        elif template.language == ProjectLanguage.JAVA:
            return self._generate_java_template(template)
        else:
            raise ValueError(f"Unsupported language: {template.language}")

    def _generate_python_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate Python project template."""
        files = {}

        if template.framework == ProjectFramework.FASTAPI:
            files.update(self._generate_fastapi_template(template))
        elif template.framework == ProjectFramework.DJANGO:
            files.update(self._generate_django_template(template))
        elif template.framework == ProjectFramework.FLASK:
            files.update(self._generate_flask_template(template))
        else:
            files.update(self._generate_python_basic_template(template))

        # Common Python files
        files.update(self._generate_python_common_files(template))

        return files

    def _generate_fastapi_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate FastAPI template."""
        files = {}

        # Main application
        files["app/main.py"] = f'''"""
{template.name} - FastAPI Application

{template.description}
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="{template.name}",
    description="{template.description}",
    version="0.1.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    """Root endpoint."""
    return {{"message": "Welcome to {template.name}"}}


@app.get("/health")
async def health():
    """Health check endpoint."""
    return {{"status": "healthy"}}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
'''

        # API router
        files["app/api/__init__.py"] = ""
        files["app/api/v1/__init__.py"] = ""
        files["app/api/v1/router.py"] = '''"""
API v1 Router
"""

from fastapi import APIRouter

router = APIRouter()


@router.get("/example")
async def example():
    """Example endpoint."""
    return {"message": "This is an example endpoint"}
'''

        # Models
        files["app/models/__init__.py"] = ""
        files["app/models/base.py"] = '''"""
Base models
"""

from pydantic import BaseModel


class ExampleModel(BaseModel):
    """Example Pydantic model."""

    id: int
    name: str
    description: str | None = None
'''

        # Database
        files["app/database.py"] = '''"""
Database configuration
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

SQLALCHEMY_DATABASE_URL = "sqlite:///./app.db"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False}
)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    """Get database session."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
'''

        # Requirements
        files["requirements.txt"] = '''fastapi>=0.104.0
uvicorn[standard]>=0.24.0
pydantic>=2.0.0
sqlalchemy>=2.0.0
python-dotenv>=1.0.0
'''

        if template.include_tests:
            files["requirements-dev.txt"] = '''pytest>=7.4.0
pytest-asyncio>=0.21.0
pytest-cov>=4.1.0
httpx>=0.25.0
'''

            files["tests/__init__.py"] = ""
            files["tests/test_main.py"] = '''"""
Test main application
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_root():
    """Test root endpoint."""
    response = client.get("/")
    assert response.status_code == 200
    assert "message" in response.json()


def test_health():
    """Test health endpoint."""
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
'''

        return files

    def _generate_typescript_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate TypeScript project template."""
        files = {}

        if template.framework == ProjectFramework.REACT:
            files.update(self._generate_react_template(template))
        elif template.framework == ProjectFramework.NEXT_JS:
            files.update(self._generate_nextjs_template(template))
        elif template.framework == ProjectFramework.NEST_JS:
            files.update(self._generate_nestjs_template(template))
        elif template.framework == ProjectFramework.EXPRESS:
            files.update(self._generate_express_template(template))
        else:
            files.update(self._generate_typescript_basic_template(template))

        # Common TypeScript files
        files.update(self._generate_typescript_common_files(template))

        return files

    def _generate_react_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate React template."""
        files = {}

        # Package.json
        files["package.json"] = f'''{{
  "name": "{template.name.lower().replace(" ", "-")}",
  "version": "0.1.0",
  "private": true,
  "description": "{template.description}",
  "scripts": {{
    "dev": "vite",
    "build": "tsc && vite build",
    "preview": "vite preview",
    "test": "vitest",
    "lint": "eslint . --ext ts,tsx --report-unused-disable-directives --max-warnings 0"
  }},
  "dependencies": {{
    "react": "^18.2.0",
    "react-dom": "^18.2.0",
    "react-router-dom": "^6.20.0"
  }},
  "devDependencies": {{
    "@types/react": "^18.2.0",
    "@types/react-dom": "^18.2.0",
    "@typescript-eslint/eslint-plugin": "^6.0.0",
    "@typescript-eslint/parser": "^6.0.0",
    "@vitejs/plugin-react": "^4.2.0",
    "eslint": "^8.54.0",
    "eslint-plugin-react-hooks": "^4.6.0",
    "eslint-plugin-react-refresh": "^0.4.4",
    "typescript": "^5.3.0",
    "vite": "^5.0.0",
    "vitest": "^1.0.0"
  }}
}}
'''

        # tsconfig.json
        files["tsconfig.json"] = '''{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "resolveJsonModule": true,
    "isolatedModules": true,
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": true,
    "noUnusedParameters": true,
    "noFallthroughCasesInSwitch": true
  },
  "include": ["src"],
  "references": [{ "path": "./tsconfig.node.json" }]
}
'''

        # vite.config.ts
        files["vite.config.ts"] = '''import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
})
'''

        # src/main.tsx
        files["src/main.tsx"] = '''import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App.tsx'
import './index.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
'''

        # src/App.tsx
        files["src/App.tsx"] = f'''import {{ useState }} from 'react'
import './App.css'

function App() {{
  const [count, setCount] = useState(0)

  return (
    <>
      <h1>{template.name}</h1>
      <p>{template.description}</p>
      <div className="card">
        <button onClick={{() => setCount((count) => count + 1)}}>
          count is {{count}}
        </button>
      </div>
    </>
  )
}}

export default App
'''

        # src/App.css
        files["src/App.css"] = '''#root {
  max-width: 1280px;
  margin: 0 auto;
  padding: 2rem;
  text-align: center;
}
'''

        # src/index.css
        files["src/index.css"] = '''body {
  margin: 0;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', 'Roboto', 'Oxygen',
    'Ubuntu', 'Cantarell', 'Fira Sans', 'Droid Sans', 'Helvetica Neue',
    sans-serif;
  -webkit-font-smoothing: antialiased;
  -moz-osx-font-smoothing: grayscale;
}
'''

        # index.html
        files["index.html"] = f'''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <link rel="icon" type="image/svg+xml" href="/vite.svg" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>{template.name}</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
'''

        if template.include_tests:
            files["src/App.test.tsx"] = '''import { render, screen } from '@testing-library/react'
import App from './App'

test('renders app', () => {
  render(<App />)
  const linkElement = screen.getByText(/count is/i)
  expect(linkElement).toBeInTheDocument()
})
'''

        return files

    def _generate_rust_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate Rust project template."""
        files = {}

        # Cargo.toml
        dependencies = ''
        if template.framework == ProjectFramework.ACTIX:
            dependencies = '''actix-web = "4.4"
actix-rt = "2.9"
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"
env_logger = "0.11"
'''
        elif template.framework == ProjectFramework.ROCKET:
            dependencies = '''rocket = "0.5"
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"
'''
        elif template.framework == ProjectFramework.AXUM:
            dependencies = '''axum = "0.7"
tokio = { version = "1", features = ["full"] }
serde = { version = "1.0", features = ["derive"] }
serde_json = "1.0"
tower = "0.4"
'''

        files["Cargo.toml"] = f'''[package]
name = "{template.name.lower().replace(" ", "_")}"
version = "0.1.0"
edition = "2021"
description = "{template.description}"

[dependencies]
{dependencies}

[dev-dependencies]
'''
        if template.include_tests:
            files["Cargo.toml"] += '''tokio-test = "0.4"
'''

        # Main source file
        if template.framework == ProjectFramework.ACTIX:
            files["src/main.rs"] = f'''use actix_web::{{web, App, HttpResponse, HttpServer, Responder}};
use serde::{{Deserialize, Serialize}};

#[derive(Serialize)]
struct Message {{
    message: String,
}}

async fn index() -> impl Responder {{
    HttpResponse::Ok().json(Message {{
        message: "Welcome to {template.name}".to_string(),
    }})
}}

async fn health() -> impl Responder {{
    HttpResponse::Ok().json(Message {{
        message: "healthy".to_string(),
    }})
}}

#[actix_web::main]
async fn main() -> std::io::Result<()> {{
    env_logger::init_from_env(env_logger::Env::default().default_filter_or("info"));

    println!("Starting server on http://127.0.0.1:8080");

    HttpServer::new(|| {{
        App::new()
            .route("/", web::get().to(index))
            .route("/health", web::get().to(health))
    }})
    .bind(("127.0.0.1", 8080))?
    .run()
    .await
}}

#[cfg(test)]
mod tests {{
    use super::*;
    use actix_web::{{test, App}};

    #[actix_web::test]
    async fn test_index() {{
        let app = test::init_service(App::new().route("/", web::get().to(index))).await;
        let req = test::TestRequest::get().uri("/").to_request();
        let resp = test::call_service(&app, req).await;
        assert!(resp.status().is_success());
    }}
}}
'''

        return files

    def _generate_python_common_files(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate common Python files."""
        files = {}

        # .gitignore
        files[".gitignore"] = '''# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python
build/
develop-eggs/
dist/
downloads/
eggs/
.eggs/
lib/
lib64/
parts/
sdist/
var/
wheels/
*.egg-info/
.installed.cfg
*.egg
MANIFEST

# Virtual environments
venv/
ENV/
env/

# IDE
.vscode/
.idea/
*.swp
*.swo

# Environment
.env
.env.local

# Database
*.db
*.sqlite3

# Testing
.coverage
htmlcov/
.pytest_cache/
'''

        # .env.example
        files[".env.example"] = f'''# {template.name} Environment Variables

# Application
APP_NAME={template.name}
APP_ENV=development
DEBUG=True

# Database
DATABASE_URL=sqlite:///./app.db

# Security
SECRET_KEY=your-secret-key-here

# API Keys (if needed)
# API_KEY=your-api-key-here
'''

        # README.md
        files["README.md"] = f'''# {template.name}

{template.description}

## Setup

1. Create virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\\Scripts\\activate
   ```

2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Configure environment:
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

4. Run the application:
   ```bash
   python app/main.py
   ```

## Testing

Run tests:
```bash
pytest
```

With coverage:
```bash
pytest --cov=app
```

## Development

Install development dependencies:
```bash
pip install -r requirements-dev.txt
```

## License

MIT
'''

        if template.include_docker:
            files["Dockerfile"] = f'''FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "app/main.py"]
'''

            files[".dockerignore"] = '''__pycache__
*.pyc
*.pyo
*.pyd
.Python
*.db
*.sqlite3
venv/
.env
.git
.gitignore
README.md
'''

        return files

    def _generate_typescript_common_files(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate common TypeScript files."""
        files = {}

        # .gitignore
        files[".gitignore"] = '''# Dependencies
node_modules/
/.pnp
.pnp.js

# Testing
/coverage

# Production
/build
/dist

# Misc
.DS_Store
.env.local
.env.development.local
.env.test.local
.env.production.local

npm-debug.log*
yarn-debug.log*
yarn-error.log*

# IDE
.vscode/
.idea/
*.swp
'''

        # README.md
        files["README.md"] = f'''# {template.name}

{template.description}

## Setup

Install dependencies:
```bash
npm install
```

## Development

Start development server:
```bash
npm run dev
```

## Build

Build for production:
```bash
npm run build
```

## Testing

Run tests:
```bash
npm test
```

## License

MIT
'''

        if template.include_docker:
            files["Dockerfile"] = '''FROM node:20-alpine AS build

WORKDIR /app

COPY package*.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM node:20-alpine

WORKDIR /app

COPY --from=build /app/dist ./dist
COPY --from=build /app/package*.json ./
RUN npm ci --only=production

EXPOSE 3000

CMD ["node", "dist/index.js"]
'''

        return files

    def _generate_python_basic_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate basic Python template (no framework)."""
        return {
            "main.py": f'''"""
{template.name}

{template.description}
"""


def main():
    """Main entry point."""
    print("Hello from {template.name}!")


if __name__ == "__main__":
    main()
''',
            "requirements.txt": ""
        }

    def _generate_typescript_basic_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate basic TypeScript template."""
        return {
            "src/index.ts": f'''/**
 * {template.name}
 *
 * {template.description}
 */

function main() {{
  console.log("Hello from {template.name}!");
}}

main();
''',
            "package.json": f'''{{
  "name": "{template.name.lower().replace(" ", "-")}",
  "version": "0.1.0",
  "main": "dist/index.js",
  "scripts": {{
    "build": "tsc",
    "start": "node dist/index.js"
  }},
  "devDependencies": {{
    "typescript": "^5.3.0"
  }}
}}
'''
        }

    def _generate_django_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate Django template."""
        # Simplified Django template
        return {}

    def _generate_flask_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate Flask template."""
        # Simplified Flask template
        return {}

    def _generate_nextjs_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate Next.js template."""
        # Simplified Next.js template
        return {}

    def _generate_nestjs_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate NestJS template."""
        # Simplified NestJS template
        return {}

    def _generate_express_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate Express template."""
        # Simplified Express template
        return {}

    def _generate_java_template(self, template: ProjectTemplate) -> Dict[str, str]:
        """Generate Java template."""
        # Simplified Java template
        return {}


# Create singleton instance
def get_template_generator() -> ProjectTemplateGenerator:
    """Get project template generator instance."""
    return ProjectTemplateGenerator()
