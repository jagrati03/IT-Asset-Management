import streamlit as st
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from database import SessionLocal
from database.models import AssetCategory, BrandModel, AuditLog
from services.auth import require_write_access

user = require_write_access()
st.title("Brand & Model Master")
st.caption("Maintain a reusable catalogue of manufacturers and models for asset registration.")
with SessionLocal() as db:
    categories = db.scalars(select(AssetCategory).order_by(AssetCategory.name)).all()
with st.form("brand_model_form", clear_on_submit=True):
    brand = st.text_input("Brand / manufacturer *")
    model = st.text_input("Model *")
    category = st.selectbox("Applicable category", [None] + categories, format_func=lambda x: "— Any category —" if x is None else x.name)
    save = st.form_submit_button("Add brand and model", type="primary")
if save:
    if not brand.strip() or not model.strip():
        st.error("Brand and model are required.")
    else:
        try:
            with SessionLocal.begin() as db:
                record = BrandModel(brand=brand.strip(), model=model.strip(), category_id=category.id if category else None)
                db.add(record); db.flush()
                db.add(AuditLog(actor=str(user), action="CREATE", entity="BrandModel", entity_id=str(record.id), details=f"{brand.strip()} {model.strip()}"))
            st.success("Brand and model added.")
        except IntegrityError:
            st.error("This brand, model and category combination already exists.")
with SessionLocal() as db:
    rows = db.execute(select(BrandModel, AssetCategory.name).outerjoin(AssetCategory, BrandModel.category_id == AssetCategory.id).order_by(BrandModel.brand, BrandModel.model)).all()
    st.dataframe([{"Brand":b.brand,"Model":b.model,"Category":cat or "Any category"} for b,cat in rows], use_container_width=True, hide_index=True)
