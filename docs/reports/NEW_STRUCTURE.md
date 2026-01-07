# AutoCoder - New Organized Structure

## Proposed Clean Structure

```
AutoCoder/
├── backend/                    # Backend application
│   ├── app/                   # Main application code
│   ├── tests/                 # Test files
│   └── requirements.txt       # Python dependencies
│
├── frontend/                   # Frontend application
│   ├── src/                   # Source code
│   ├── public/                # Static assets
│   └── package.json           # Node dependencies
│
├── scripts/                    # All scripts organized here
│   ├── setup.sh              # Intelligent guided setup
│   ├── start.sh              # Start services
│   ├── stop.sh               # Stop services
│   ├── test.sh               # Run tests
│   └── utils/                # Utility scripts
│       ├── check-docker.sh
│       ├── check-ollama.sh
│       └── setup-ollama.sh
│
├── docker/                     # Docker configuration
│   ├── backend.Dockerfile
│   ├── frontend.Dockerfile
│   ├── docker-compose.yml
│   ├── docker-compose.dev.yml
│   └── nginx.conf
│
├── config/                     # Configuration files
│   ├── .env.example
│   ├── .env.template
│   └── settings/
│       ├── development.env
│       └── production.env
│
├── docs/                       # All documentation
│   ├── guides/
│   │   ├── DOCKER_GUIDE.md
│   │   ├── SETUP_GUIDE.md
│   │   └── DEVELOPMENT_GUIDE.md
│   ├── architecture/
│   │   ├── PLANNING.md
│   │   └── ARCHITECTURE.md
│   └── reports/
│       ├── COMPLETION_SUMMARY.md
│       └── TEST_REPORT.md
│
├── .github/                    # GitHub specific
│   └── workflows/
│
├── .gitignore
├── README.md                   # Main readme
└── LICENSE
```

## What Gets Moved

### To `scripts/`:
- start.sh → scripts/start.sh
- stop.sh → scripts/stop.sh
- run_tests.py → scripts/test.sh
- run_comprehensive_test.sh → scripts/test-comprehensive.sh
- RUN_TESTS.sh → scripts/test-interactive.sh
- test_quick_verify.py → scripts/verify.py
- test_integration.py → scripts/test-integration.py

### To `docker/`:
- Dockerfile → docker/backend.Dockerfile
- Dockerfile.frontend → docker/frontend.Dockerfile
- docker-compose.yml → docker/docker-compose.yml
- nginx.conf → docker/nginx.conf
- .dockerignore → docker/.dockerignore

### To `config/`:
- .env.example → config/.env.example
- .env → config/.env (user created)

### To `docs/`:
- PLANNING.md → docs/architecture/PLANNING.md
- ANALYSIS_REPORT.md → docs/reports/ANALYSIS_REPORT.md
- COMPLETION_SUMMARY.md → docs/reports/COMPLETION_SUMMARY.md
- FINAL_TEST_REPORT.md → docs/reports/FINAL_TEST_REPORT.md
- TEST_REPORT.md → docs/reports/TEST_REPORT.md
- DOCKER_GUIDE.md → docs/guides/DOCKER_GUIDE.md
- REORGANIZATION_SUMMARY.md → docs/reports/REORGANIZATION_SUMMARY.md
- NEXT_STEPS.md → docs/reports/NEXT_STEPS.md

### To Delete (redundant):
- test_project/ (moved to workspace)
- backend.log, backend_test.log, pytest_output.log
- test_results.txt
- Any .db files in root
