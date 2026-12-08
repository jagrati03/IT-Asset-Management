import streamlit as st
from sqlalchemy import select
from database import SessionLocal
from database.models import Asset,AssetCategory,BrandModel,Assignment,Employee,AuditLog
from services.auth import require_access
require_access(); st.title('Asset & Employee History'); st.caption('Review an asset’s complete assignment and change history, or view an employee’s asset history.')
with SessionLocal() as db:
    assets=db.scalars(select(Asset).order_by(Asset.asset_id)).all(); employees=db.scalars(select(Employee).order_by(Employee.employee_id)).all()
if not assets: st.info('No assets have been registered yet.')
else:
    asset=st.selectbox('Choose asset',assets,format_func=lambda a:f'{a.asset_id} — {a.asset_type or "Asset"}')
    with SessionLocal() as db:
        category=db.get(AssetCategory,asset.category_id); bm=db.get(BrandModel,asset.brand_model_id) if asset.brand_model_id else None
        assignments=db.scalars(select(Assignment).where(Assignment.asset_id==asset.asset_id).order_by(Assignment.assign_date.desc())).all()
        logs=db.scalars(select(AuditLog).where(AuditLog.entity=='Asset',AuditLog.entity_id==asset.asset_id).order_by(AuditLog.created_at.desc())).all()
    st.subheader(f'{asset.asset_id} — {asset.asset_type or "Asset"}')
    st.write(f'**Category:** {category.name if category else "—"}  |  **Brand/model:** {((bm.brand+" "+bm.model) if bm else "—")}  |  **Status:** {asset.operational_status}  |  **Condition:** {asset.condition}')
    st.markdown('**Assignment history**')
    st.dataframe([{'Assignment':a.assignment_id,'Employee':a.employee_id,'Assigned':a.assign_date,'Returned':a.return_date,'Status':a.status,'Issue condition':a.issue_condition,'Return condition':a.return_condition,'Reason':a.reason} for a in assignments],use_container_width=True,hide_index=True)
    st.markdown('**Asset audit history**')
    st.dataframe([{'Date/time':x.created_at,'Actor':x.actor,'Action':x.action,'Details':x.details} for x in logs],use_container_width=True,hide_index=True)
st.divider(); st.subheader('Employee asset history')
if employees:
    emp=st.selectbox('Choose employee',employees,format_func=lambda e:f'{e.employee_id} — {e.full_name}')
    with SessionLocal() as db:
        assignments=db.scalars(select(Assignment).where(Assignment.employee_id==emp.employee_id).order_by(Assignment.assign_date.desc())).all()
        logs=db.scalars(select(AuditLog).where(AuditLog.entity=='Employee',AuditLog.entity_id==emp.employee_id).order_by(AuditLog.created_at.desc())).all()
    st.dataframe([{'Assignment':a.assignment_id,'Asset':a.asset_id,'Assigned':a.assign_date,'Returned':a.return_date,'Status':a.status,'Issue condition':a.issue_condition,'Return condition':a.return_condition} for a in assignments],use_container_width=True,hide_index=True)
    st.markdown('**Employee audit history**'); st.dataframe([{'Date/time':x.created_at,'Actor':x.actor,'Action':x.action,'Details':x.details} for x in logs],use_container_width=True,hide_index=True)
