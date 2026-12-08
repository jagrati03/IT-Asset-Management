# Architecture and Milestone 4

## Current structure

- `app.py`: Streamlit dashboard and application entry point.
- `pages/`: Streamlit multipage UI. Numbered filenames control sidebar ordering.
- `database/`: SQLAlchemy models, engine/session factory, and database initialization.
- `services/`: Authentication and authorization services.
- `migrations/`: Alembic migration environment and versioned schema changes.
- `.streamlit/`: Streamlit UI configuration and an example OIDC secrets file.

This refactor keeps the established page paths and database table names to avoid breaking Streamlit navigation, existing imports, or existing PostgreSQL data. Responsibilities remain separated by layer; no visual-only rename was performed.

## Authentication

Microsoft Entra ID uses Streamlit's native OIDC client (`st.login`, `st.user`, `st.logout`). Configure `.streamlit/secrets.toml` from `secrets.toml.example`. In Entra App Registration, use the Web redirect URI matching `redirect_uri`. Use a tenant-specific v2 metadata URL. The application requests `openid email profile` and expects an `email` or `preferred_username` claim.

## First administrator

Set `ADMIN_EMAILS` in the process environment to one or more exact company email addresses before those users first sign in. First sign-in creates an `app_users` profile. Allowlisted addresses receive Administrator; all other new users receive Read-only. Administrators can then change roles in **User Access Management**.

Roles:
- Administrator: all pages and user access management.
- IT Staff: employee, asset, brand/model, and assignment write pages; read access to audit/history.
- Manager: read-only dashboard, audit and history pages.
- Read-only: read-only dashboard, audit and history pages.

The current UI separates write pages from read-only pages. For production, enforce authorization again inside every mutation service/API as the project grows beyond Streamlit page scripts.

## Development mode

`DEV_AUTH_BYPASS=true` is for a local developer only. It bypasses Microsoft login and is intentionally not a production setting. Set it to `false` or remove it for Microsoft authentication. Never commit `.streamlit/secrets.toml`, `.env`, or credentials.

## Database and migrations

The `app_users` table is additive. `database.init_db()` creates missing tables for this app's established development workflow. Alembic revision `0002_app_users` is provided for controlled schema migration. Existing databases created before Alembic tracking should be baselined only after confirming their schema matches revision `0001_baseline`; do not run `alembic upgrade head` against an unbaselined database without reviewing `SETUP.md`.
