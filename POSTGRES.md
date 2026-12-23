# SAJHA on Windows with PostgreSQL and PostGIS

Docker Compose creates the local database on first start. No cloud account, manual cluster, global Flask installation or MySQL installation is needed for this option.

1. Extract the ZIP. Open Docker Desktop in Linux container mode and wait for the engine to start.
2. Open PowerShell in the extracted SAJHA folder. Run `docker info` and check for a Server section. If it reports access denied, use the Windows account running Docker Desktop, restart Docker Desktop and reopen PowerShell. If access is still denied, ask your machine administrator to check Docker access.
3. Run `.\Start-Postgres.cmd`. The first build requires internet access for images and Python dependencies. The launcher uses Python on Windows and runs Flask and its dependencies in a separate Python 3.13 container. The React build is included.
4. Wait for the launcher to confirm PostgreSQL and PostGIS via the API before opening [the local app](http://127.0.0.1:5206/). Choose a sample account or sign up locally.

## Checks

Run these in the same PowerShell folder.

- `.\Start-Postgres.cmd check` validates Compose configuration without starting the engine.
- `.\Start-Postgres.cmd test` runs integration tests in temporary schemas on the local PostgreSQL demo. This requires Docker engine access.
- `.\Start-Postgres.cmd logs` shows recent startup logs. Keep sensitive logs private.
- `.\Start-Postgres.cmd stop` stops both containers and keeps data.
- `python -B test_repository.py` and `python -B test_sajha.py` run offline repository checks and SQLite tests. These cannot confirm the live PostgreSQL connection.

## Data and limitations

Keep the generated instance/postgres-demo.json private and retain it for future starts. This setup uses named volumes for database records and uploads. Reuse the same extracted folder. A new copy with fresh credentials cannot sign into an existing volume with a different password.

The SQLite demo on port 5205 remains separate. Existing accounts, uploads and listings are not imported. The new database starts with sample data. Distance search uses approximate public pickup coordinates or a city centre when available. It does not measure travel distance.

This configuration is for local testing only. It enables sample accounts, simulated codes and simulated payments. The database uses a privileged initialization account. Do not expose the demo publicly. A production deployment needs separate credentials, a restricted database role, PostGIS provisioning, HTTPS, backups and tested external services.
