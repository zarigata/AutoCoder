## Docker Config Locations

AutoCoder now ships Docker configs at the repository root as the primary location. This `docker/` directory remains for backward compatibility—its contents mirror the root files.

- Root (preferred):
  - `Dockerfile`
  - `Dockerfile.frontend`
  - `docker-compose.yml`
  - `nginx.conf`
  - `.env.example`

- Legacy (still usable):
  - `docker/backend.Dockerfile`
  - `docker/frontend.Dockerfile`
  - `docker/docker-compose.yml`
  - `docker/nginx.conf`
  - `config/.env.example`

Both locations are functionally equivalent; choose root paths for current docs and scripts.
