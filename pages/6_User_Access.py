import streamlit as st
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from database import SessionLocal
from database.models import AppUser, AuditLog
from services.auth import require_access, ROLES

actor = require_access({"Administrator"})
st.title("User Access Management")
st.caption("Manage application roles and access. Microsoft accounts are provisioned on first sign-in.")
with SessionLocal() as db:
    users = db.scalars(select(AppUser).order_by(AppUser.email)).all()
st.dataframe([{"Email":u.email,"Name":u.display_name,"Role":u.role,"Access": "Active" if u.is_active else "Disabled","Created":u.created_at} for u in users], use_container_width=True, hide_index=True)
if users:
    selected = st.selectbox("Select user", users, format_func=lambda u:f"{u.email} — {u.role}")
    with st.form("user_access_update"):
        role = st.selectbox("Application role", ROLES, index=ROLES.index(selected.role))
        active = st.toggle("Application access enabled", value=selected.is_active)
        save = st.form_submit_button("Save access changes", type="primary")
    if save:
        if selected.email == actor and (not active or role != "Administrator"):
            st.error("You cannot disable your own access or remove your own Administrator role.")
        else:
            with SessionLocal.begin() as db:
                row = db.get(AppUser, selected.email)
                old = {"role":row.role,"is_active":row.is_active}
                row.role, row.is_active = role, active
                db.add(AuditLog(actor=actor, action="USER_ACCESS_UPDATE", entity="AppUser", entity_id=row.email,
                                details=f"Previous: {old}; New: {{'role': {role!r}, 'is_active': {active!r}}}"))
            st.success("User access updated.")
            st.rerun()
st.info("New users receive Read-only access by default. Add administrator email addresses to ADMIN_EMAILS before first sign-in for initial administrator provisioning.")
