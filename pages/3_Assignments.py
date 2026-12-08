import streamlit as st
from datetime import date
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from database import SessionLocal, next_code
from database.models import Employee, Asset, Assignment, AuditLog
from services.auth import require_write_access

user = require_write_access()
st.title("Assignments")
with SessionLocal() as db:
    employees = db.scalars(select(Employee).where(Employee.employee_state == "Active").order_by(Employee.full_name)).all()
    active_asset_ids = set(db.scalars(select(Assignment.asset_id).where(Assignment.status == "Assigned")).all())
    assets = [a for a in db.scalars(select(Asset).where(Asset.operational_status == "In Stock").order_by(Asset.asset_id)).all() if a.asset_id not in active_asset_ids]
with st.form("assign_asset", clear_on_submit=True):
    emp = st.selectbox("Employee", employees, format_func=lambda x: f"{x.employee_id} — {x.full_name}") if employees else None
    asset = st.selectbox("Available asset", assets, format_func=lambda x: f"{x.asset_id} — {x.asset_type or 'Asset'}") if assets else None
    c1, c2 = st.columns(2)
    assigned = c1.date_input("Assignment date", value=date.today())
    expected = c2.date_input("Expected return date", value=None)
    reason = st.selectbox("Reason", ["New Joiner", "Replacement", "Upgrade", "Temporary Allocation", "Project Requirement", "Role Change", "Other"])
    by = st.text_input("Assigned by", value=str(user))
    issue_condition = st.selectbox("Condition at issue", ["New", "Good", "Fair", "Damaged", "Needs Repair"])
    notes = st.text_area("Assignment notes / accessories issued")
    save = st.form_submit_button("Confirm assignment", type="primary", disabled=not employees or not assets)
if not employees:
    st.info("Add an active employee before creating an assignment.")
if not assets:
    st.info("There are no assets currently marked In Stock.")
if save and emp and asset:
    try:
        with SessionLocal.begin() as db:
            assignment_id = next_code(db, "ASN", "assignments", "assignment_id")
            db.add(Assignment(assignment_id=assignment_id, asset_id=asset.asset_id, employee_id=emp.employee_id,
                assign_date=assigned, reason=reason, assigned_by=by.strip() or None, expected_return_date=expected,
                issue_condition=issue_condition, notes=notes.strip() or None, status="Assigned"))
            db.add(AuditLog(actor=str(user), action="ASSIGN", entity="Asset", entity_id=asset.asset_id, details=f"Assignment {assignment_id} to {emp.employee_id}"))
        st.success(f"Assignment {assignment_id} saved.")
    except IntegrityError:
        st.error("This asset already has an active assignment. Refresh and try again.")

st.subheader("Return an asset")
with SessionLocal() as db:
    active_rows = db.scalars(select(Assignment).where(Assignment.status == "Assigned").order_by(Assignment.assignment_id)).all()
options = {f"{x.assignment_id} | {x.asset_id} → {x.employee_id}": x.assignment_id for x in active_rows}
if options:
    chosen = st.selectbox("Active assignment", list(options))
    ret_date = st.date_input("Return date", value=date.today(), key="retdate")
    ret_cond = st.selectbox("Return condition", ["New", "Good", "Fair", "Damaged", "Needs Repair"], key="retcond")
    if st.button("Record return"):
        with SessionLocal.begin() as db:
            rec = db.get(Assignment, options[chosen]); rec.status = "Returned"; rec.return_date = ret_date; rec.return_condition = ret_cond
            asset_row = db.get(Asset, rec.asset_id); asset_row.condition = ret_cond
            asset_row.operational_status = "Under Repair" if ret_cond in ("Damaged", "Needs Repair") else "In Stock"
            db.add(AuditLog(actor=str(user), action="RETURN", entity="Asset", entity_id=rec.asset_id, details=f"Assignment {rec.assignment_id}; condition {ret_cond}"))
        st.success("Return recorded; assignment history retained.")
        st.rerun()
else:
    st.info("There are no active assignments to return.")
with SessionLocal() as db:
    rows = db.scalars(select(Assignment).order_by(Assignment.assignment_id.desc())).all()
    st.subheader("Assignment history")
    st.dataframe([{"Assignment":x.assignment_id,"Asset":x.asset_id,"Employee":x.employee_id,"Assigned":x.assign_date,
        "Issue condition":x.issue_condition,"Returned":x.return_date,"Return condition":x.return_condition,"Status":x.status} for x in rows], use_container_width=True, hide_index=True)

st.subheader('Transfer an assigned asset')
with SessionLocal() as db:
    active_transfers=db.scalars(select(Assignment).where(Assignment.status=='Assigned').order_by(Assignment.assignment_id)).all()
    active_employees=db.scalars(select(Employee).where(Employee.employee_state=='Active').order_by(Employee.full_name)).all()
if active_transfers and active_employees:
    transfer_opts={f'{a.assignment_id} | {a.asset_id} currently with {a.employee_id}':a.assignment_id for a in active_transfers}
    chosen_transfer=st.selectbox('Active assignment to transfer',list(transfer_opts),key='transfer_assignment')
    recipient=st.selectbox('Transfer to employee',active_employees,format_func=lambda e:f'{e.employee_id} — {e.full_name}',key='transfer_employee')
    transfer_date=st.date_input('Transfer date',value=date.today(),key='transfer_date')
    transfer_reason=st.text_input('Transfer reason',value='Employee / department transfer',key='transfer_reason')
    transfer_condition=st.selectbox('Condition at transfer',['New','Good','Fair','Damaged','Needs Repair'],key='transfer_condition')
    if st.button('Confirm asset transfer'):
        old_id=transfer_opts[chosen_transfer]
        with SessionLocal.begin() as db:
            old=db.get(Assignment,old_id)
            if old.employee_id==recipient.employee_id:
                st.error('Choose a different employee for the transfer.')
            else:
                old.status='Transferred'; old.return_date=transfer_date; old.return_condition=transfer_condition
                new_id=next_code(db,'ASN','assignments','assignment_id')
                db.add(Assignment(assignment_id=new_id,asset_id=old.asset_id,employee_id=recipient.employee_id,assign_date=transfer_date,reason=transfer_reason.strip() or 'Transfer',assigned_by=str(user),issue_condition=transfer_condition,status='Assigned'))
                db.add(AuditLog(actor=str(user),action='TRANSFER',entity='Asset',entity_id=old.asset_id,details=f'Previous assignment {old_id} from {old.employee_id}; new assignment {new_id} to {recipient.employee_id}; condition {transfer_condition}'))
        st.success('Asset transferred and assignment history retained.'); st.rerun()
elif not active_transfers:
    st.info('There are no active assignments to transfer.')
