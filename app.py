import streamlit as st
from sqlalchemy import select, func
from database import init_db, SessionLocal
from database.models import Employee, Asset, Assignment
from services.auth import require_access

st.set_page_config(page_title="IT Asset Management", page_icon="💻", layout="wide")
init_db()
user = require_access()
st.title("IT Asset Management")
st.caption(f"Signed in: {user}")
with SessionLocal() as db:
    total = db.scalar(select(func.count()).select_from(Asset)) or 0
    employees = db.scalar(select(func.count()).select_from(Employee).where(Employee.employee_state == "Active")) or 0
    assigned = db.scalar(select(func.count()).select_from(Assignment).where(Assignment.status == "Assigned")) or 0
    available = db.scalar(select(func.count()).select_from(Asset).where(Asset.operational_status == "In Stock")) or 0
    repair = db.scalar(select(func.count()).select_from(Asset).where(Asset.operational_status == "Under Repair")) or 0
    retired = db.scalar(select(func.count()).select_from(Asset).where(Asset.operational_status.in_(["Retired", "Disposed", "Lost"]))) or 0
cols = st.columns(6)
for col, label, value in zip(cols, ["Total assets", "Available", "Assigned", "Active employees", "Under repair", "Retired / lost"], [total, available, assigned, employees, repair, retired]):
    col.metric(label, value)
st.info("Use the sidebar to manage employees, assets, brand/model records, assignments, returns and audit history.")
