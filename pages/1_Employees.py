import streamlit as st
from datetime import date
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from database import SessionLocal, next_code
from database.models import Employee, Assignment, Asset, AuditLog
from services.auth import require_write_access

user=require_write_access(); st.title('Employees'); st.caption('Create, edit and review employee records. Deactivate leavers instead of deleting history.')
with SessionLocal() as db:
    managers=db.scalars(select(Employee).where(Employee.employee_state=='Active').order_by(Employee.full_name)).all()
with st.expander('Add employee', expanded=False):
    with st.form('new_employee',clear_on_submit=True):
        name=st.text_input('Full name *'); c1,c2=st.columns(2); department=c1.text_input('Department'); designation=c2.text_input('Designation')
        c3,c4=st.columns(2); email=c3.text_input('Work email'); phone=c4.text_input('Phone')
        c5,c6=st.columns(2); status=c5.selectbox('Employment status',['FTE','Probation FTE','Internship','Notice Period']); joined=c6.date_input('Join date',value=date.today())
        manager=st.selectbox('Reporting manager',[None]+managers,format_func=lambda x:'— None —' if x is None else f'{x.employee_id} — {x.full_name}')
        save=st.form_submit_button('Save employee',type='primary')
    if save:
        if not name.strip(): st.error('Full name is required.')
        else:
            try:
                with SessionLocal.begin() as db:
                    eid=next_code(db,'EMP','employees','employee_id'); db.add(Employee(employee_id=eid,full_name=name.strip(),department=department.strip() or None,designation=designation.strip() or None,email=email.strip().lower() or None,phone=phone.strip() or None,employment_status=status,join_date=joined,manager_employee_id=manager.employee_id if manager else None,employee_state='Active'))
                    db.add(AuditLog(actor=str(user),action='CREATE',entity='Employee',entity_id=eid,details=f'Created employee {name.strip()}'))
                st.success(f'Created {eid}'); st.rerun()
            except IntegrityError: st.error('That email address is already registered.')
with SessionLocal() as db: employees=db.scalars(select(Employee).order_by(Employee.employee_id)).all()
st.subheader('Employee directory')
query=st.text_input('Search employees',placeholder='Name, ID, department or email')
state_filter=st.selectbox('Employment state',['All','Active','Inactive'])
filtered=[e for e in employees if (state_filter=='All' or e.employee_state==state_filter) and (not query or query.lower() in ' '.join(str(v or '') for v in [e.employee_id,e.full_name,e.department,e.email]).lower())]
st.dataframe([{'Employee ID':e.employee_id,'Name':e.full_name,'Department':e.department,'Designation':e.designation,'Email':e.email,'Phone':e.phone,'Employment':e.employment_status,'State':e.employee_state,'Join date':e.join_date,'Exit date':e.exit_date} for e in filtered],use_container_width=True,hide_index=True)
if employees:
    st.subheader('Edit employee')
    selected=st.selectbox('Select employee to edit',employees,format_func=lambda e:f'{e.employee_id} — {e.full_name}',key='edit_emp_select')
    with st.form('edit_employee'):
        name=st.text_input('Full name *',selected.full_name); c1,c2=st.columns(2); dept=c1.text_input('Department',selected.department or ''); desig=c2.text_input('Designation',selected.designation or '')
        c3,c4=st.columns(2); email=c3.text_input('Work email',selected.email or ''); phone=c4.text_input('Phone',selected.phone or '')
        emp_status=st.selectbox('Employment status',['FTE','Probation FTE','Internship','Notice Period'],index=['FTE','Probation FTE','Internship','Notice Period'].index(selected.employment_status))
        join=st.date_input('Join date',selected.join_date or date.today()); active_managers=[m for m in managers if m.employee_id!=selected.employee_id]
        manager_opts=[None]+active_managers; manager_ids=[None]+[m.employee_id for m in active_managers]; current_mgr=selected.manager_employee_id if selected.manager_employee_id in manager_ids else None
        mgr=st.selectbox('Reporting manager',manager_opts,index=manager_ids.index(current_mgr),format_func=lambda x:'— None —' if x is None else f'{x.employee_id} — {x.full_name}')
        update=st.form_submit_button('Save employee changes',type='primary')
    if update:
        if not name.strip(): st.error('Full name is required.')
        else:
            try:
                with SessionLocal.begin() as db:
                    row=db.get(Employee,selected.employee_id); old={k:getattr(row,k) for k in ['full_name','department','designation','email','phone','employment_status','join_date','manager_employee_id']}
                    new={'full_name':name.strip(),'department':dept.strip() or None,'designation':desig.strip() or None,'email':email.strip().lower() or None,'phone':phone.strip() or None,'employment_status':emp_status,'join_date':join,'manager_employee_id':mgr.employee_id if mgr else None}
                    changes={k:{'old':str(old[k]) if old[k] is not None else None,'new':str(v) if v is not None else None} for k,v in new.items() if old[k]!=v}
                    for k,v in new.items(): setattr(row,k,v)
                    if changes: db.add(AuditLog(actor=str(user),action='UPDATE',entity='Employee',entity_id=row.employee_id,details=str(changes)))
                st.success('Employee updated.'); st.rerun()
            except IntegrityError: st.error('That email address is already registered to another employee.')
    st.subheader('Employee asset history')
    with SessionLocal() as db:
        history=db.execute(select(Assignment,Asset).join(Asset,Assignment.asset_id==Asset.asset_id).where(Assignment.employee_id==selected.employee_id).order_by(Assignment.assign_date.desc())).all()
    st.dataframe([{'Assignment':a.assignment_id,'Asset':a.asset_id,'Assigned':a.assign_date,'Returned':a.return_date,'Status':a.status,'Issue condition':a.issue_condition,'Return condition':a.return_condition} for a,_ in history],use_container_width=True,hide_index=True)
    if selected.employee_state=='Active':
        st.subheader('Deactivate employee')
        with SessionLocal() as db: active_count=db.scalar(select(Assignment).where(Assignment.employee_id==selected.employee_id,Assignment.status=='Assigned').limit(1))
        if active_count: st.warning('This employee currently has an assigned asset. Return or transfer all assigned assets before deactivation.')
        exit_dt=st.date_input('Exit date',value=date.today(),key='exit_date_edit')
        if st.button('Deactivate selected employee',disabled=bool(active_count)):
            with SessionLocal.begin() as db:
                row=db.get(Employee,selected.employee_id); row.employee_state='Inactive'; row.exit_date=exit_dt
                db.add(AuditLog(actor=str(user),action='DEACTIVATE',entity='Employee',entity_id=row.employee_id,details=f'Exit date: {exit_dt}'))
            st.success('Employee deactivated.'); st.rerun()
    else:
        if st.button('Reactivate selected employee'):
            with SessionLocal.begin() as db:
                row=db.get(Employee,selected.employee_id); row.employee_state='Active'; row.exit_date=None
                db.add(AuditLog(actor=str(user),action='REACTIVATE',entity='Employee',entity_id=row.employee_id,details='Employee reactivated'))
            st.success('Employee reactivated.'); st.rerun()
