## Overview

Fix critical blocking issues preventing users from starting AutoCoder via Docker or CLI.

## Scope

### In Scope

- Fix root-level Docker files (docker-compose.yml, Dockerfile, Dockerfile.frontend)
- Fix CLI entry point in pyproject.toml
- Populate root .env.example with complete configuration
- Verify both Docker and local development work
- Update documentation for both deployment methods

### Out of Scope

- New features or enhancements
- UI/UX improvements
- Performance optimization

## Current Issues

**Docker Issues**:

- Root-level `docker-compose.yml`, `Dockerfile`, `Dockerfile.frontend` are EMPTY
- Working files exist in `docker/` directory
- Users expect to run from root but files don't exist

**CLI Issues**:

- `pyproject.toml` has wrong entry point: `autocoder = "cli.main:app"` (should be `"cli.main:main"`)
- CLI not installable as a command

**Environment Issues**:

- Root `.env.example` is empty
- `config/.env.example` exists and is complete

## Acceptance Criteria

✅ Root-level `docker-compose.yml` works (either copy from docker/ or symlink)  
✅ Root-level `Dockerfile` and `Dockerfile.frontend` work  
✅ `docker-compose up` from root directory starts all services  
✅ Frontend accessible at `http://localhost:5173`  
✅ Backend accessible at `http://localhost:8000`  
✅ CLI installable via `pip install -e .`  
✅ `autocoder --help` command works  
✅ Root `.env.example` populated with all required variables  
✅ Both Docker and local development documented and tested

## Implementation Notes

**Docker Fix Options**:

1. Copy files from `docker/` to root
2. Create symlinks from root to `docker/`
3. Update docker-compose.yml to reference `docker/` directory

**CLI Fix**:

- Change `pyproject.toml` line 50: `autocoder = "cli.main:main"` (not `app`)

**Environment Fix**:

- Copy `config/.env.example` to root `.env.example`
- Ensure all variables documented

## References

- **Epic Brief**: spec:239555f7-7d67-4360-bd72-e944a23373b1/961abfc9-909a-4a81-926b-7cd7f59209a7 (Critical Blocking Issues section)
- **Files**: file:docker-compose.yml, file:Dockerfile, file:Dockerfile.frontend, file:backend/pyproject.toml, file:.env.example

## Dependencies

None - this is the first ticket to unblock all other work

## Estimated Effort

1-2 days