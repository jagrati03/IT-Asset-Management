import streamlit as st
from sqlalchemy import select
from database import SessionLocal
from database.models import AuditLog
from services.auth import require_access
require_access(); st.title('Audit Log'); st.caption('Recent changes recorded by the application, including old and new values where available.')
with SessionLocal() as db: logs=db.scalars(select(AuditLog).order_by(AuditLog.created_at.desc(),AuditLog.id.desc()).limit(1000)).all()
col1,col2,col3=st.columns(3); entities=sorted({x.entity for x in logs}); actions=sorted({x.action for x in logs})
entity=col1.selectbox('Entity',['All']+entities); action=col2.selectbox('Action',['All']+actions); search=col3.text_input('Search record / actor')
filtered=[x for x in logs if (entity=='All' or x.entity==entity) and (action=='All' or x.action==action) and (not search or search.lower() in f'{x.entity_id} {x.actor} {x.details}'.lower())]
st.dataframe([{'Date/time':x.created_at,'Actor':x.actor,'Action':x.action,'Entity':x.entity,'Record ID':x.entity_id,'Details':x.details} for x in filtered],use_container_width=True,hide_index=True)
st.caption(f'Showing {len(filtered)} of {len(logs)} recent events.')
