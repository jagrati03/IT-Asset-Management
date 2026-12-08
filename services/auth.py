"""Microsoft Entra authentication and database-backed role authorization."""
import os
import streamlit as st
from sqlalchemy import select
from database import SessionLocal
from database.models import AppUser, AuditLog

ROLES = ("Administrator", "IT Staff", "Manager", "Read-only")
READ_ROLES = {"Administrator", "IT Staff", "Manager", "Read-only"}
WRITE_ROLES = {"Administrator", "IT Staff"}


def _email_from_identity():
    return (getattr(st.user, "email", None) or getattr(st.user, "preferred_username", None) or "").strip().lower()


def require_login():
    if os.getenv("DEV_AUTH_BYPASS", "false").lower() == "true":
        st.sidebar.warning("Development authentication bypass is enabled")
        return os.getenv("DEV_AUTH_USER", "local-dev").strip().lower()
    if not st.user.is_logged_in:
        st.title("IT Asset Management")
        st.write("Sign in using your company Microsoft account.")
        if st.button("Sign in with Microsoft", type="primary"):
            st.login()
        st.stop()
    email = _email_from_identity()
    if not email:
        st.error("Microsoft sign-in did not return an email or preferred_username claim. Check Entra token claims.")
        st.stop()
    admin_emails = {x.strip().lower() for x in os.getenv("ADMIN_EMAILS", "").split(",") if x.strip()}
    with SessionLocal.begin() as db:
        user = db.scalar(select(AppUser).where(AppUser.email == email))
        if user is None:
            user = AppUser(email=email, display_name=getattr(st.user, "name", None) or email,
                           role="Administrator" if email in admin_emails else "Read-only", is_active=True)
            db.add(user)
            db.flush()
            db.add(AuditLog(actor=email, action="USER_PROVISION", entity="AppUser", entity_id=email,
                            details=f"Automatically provisioned with role {user.role}"))
        elif email in admin_emails and user.role != "Administrator":
            user.role = "Administrator"
        if not user.is_active:
            st.error("Your application access has been disabled. Contact an application administrator.")
            st.stop()
        role = user.role
    st.sidebar.caption(f"Signed in: {email}")
    st.sidebar.caption(f"Application role: {role}")
    if st.sidebar.button("Sign out"):
        st.logout()
    return email


def require_access(allowed_roles=READ_ROLES):
    email = require_login()
    if email == "local-dev":
        return email
    with SessionLocal() as db:
        user = db.scalar(select(AppUser).where(AppUser.email == email))
        role = user.role if user else "Read-only"
    if role not in allowed_roles:
        st.error("You do not have permission to access this page. Contact an application administrator.")
        st.stop()
    return email


def require_write_access():
    return require_access(WRITE_ROLES)
