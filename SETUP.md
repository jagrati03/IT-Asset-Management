# Setup and upgrade

## Local development

1. Install Python 3.12 and Docker Desktop.
2. Create and activate a virtual environment.
3. Install dependencies: `pip install -r requirements.txt`.
4. Start PostgreSQL: `docker compose up -d db`.
5. Set `DATABASE_URL` and `DEV_AUTH_BYPASS=true` for local-only development.
6. Run: `python -m streamlit run app.py`.

## Microsoft Entra ID setup

1. In Microsoft Entra admin centre, create an App registration for a single tenant (recommended for an internal company application).
2. Add a **Web** platform redirect URI: `http://localhost:8501/oauth2callback` for local testing. Add the eventual HTTPS application URL for deployment later.
3. Create a client secret and store it only in `.streamlit/secrets.toml` (or deployment secrets). Do not commit it or send it in chat.
4. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`; fill in tenant ID, client ID, client secret and a long random cookie secret.
5. Set `DEV_AUTH_BYPASS=false` and set `ADMIN_EMAILS` to the initial administrator email(s).
6. Restart Streamlit and sign in. Confirm the account is provisioned as Administrator, then use **User Access Management** to grant roles to other users.
7. Test sign-out and each role using separate company accounts.

The OIDC configuration requires the user's Microsoft identity to provide `email` or `preferred_username`. If neither claim is returned, adjust the Entra optional claims/token configuration or identity mapping before rollout. Avoid broad Microsoft Graph permissions; this app uses OIDC identity claims and does not require Graph access for sign-in.

## Upgrade an existing Milestone 3 database

1. Stop Streamlit.
2. Back up PostgreSQL before changing code:
   `docker compose exec -T db pg_dump -U asset_app -d it_asset_management > backup_before_milestone_4.sql`
3. Install dependencies: `pip install -r requirements.txt`.
4. This version adds `app_users`; the existing `database.init_db()` creates this new table without dropping or rewriting existing employee, asset, assignment, or audit rows.
5. Start the app in development mode first and confirm existing pages and data still load.
6. Configure Entra OIDC only after the local development smoke test passes.

### Alembic note

The repository includes a no-op `0001_baseline` representing the pre-existing schema and additive `0002_app_users`. Existing databases may not have an `alembic_version` table. Before using Alembic on an existing database, inspect the schema and, if it matches the baseline, run:

`alembic stamp 0001_baseline`

Then run:

`alembic upgrade head`

Do not stamp a database without confirming the baseline matches. Back up first. The application also retains its existing additive `create_all` initialization path for compatibility with the current local workflow.

## Docker troubleshooting

If Docker reports that `dockerDesktopLinuxEngine` cannot be found, open Docker Desktop, wait for the engine to become ready, then run `docker version` and confirm both Client and Server are shown. Start the database with `docker compose up -d db`.
