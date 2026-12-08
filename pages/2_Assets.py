import streamlit as st
from datetime import date
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from database import SessionLocal,next_code
from database.models import Asset,AssetCategory,BrandModel,Assignment,AuditLog
from services.auth import require_write_access

user=require_write_access(); st.title('Assets'); st.caption('Register, edit and track assets through their lifecycle.')
categories=['Computer / Laptop','Mobile / Tablet','Monitor','Printer / Scanner','Network Equipment','Peripheral','Software License','Furniture','Other']
with SessionLocal.begin() as db:
    for n in categories:
        if not db.scalar(select(AssetCategory).where(AssetCategory.name==n)): db.add(AssetCategory(name=n))
with SessionLocal() as db: cats=db.scalars(select(AssetCategory).order_by(AssetCategory.name)).all(); brands=db.scalars(select(BrandModel).order_by(BrandModel.brand,BrandModel.model)).all()
with st.expander('Register new asset'):
    with st.form('new_asset',clear_on_submit=True):
        cat=st.selectbox('Asset category *',cats,format_func=lambda x:x.name); bm=st.selectbox('Brand and model',[None]+brands,format_func=lambda x:'— Not specified —' if x is None else f'{x.brand} {x.model}')
        serial=st.text_input('Manufacturer serial number (optional)'); c1,c2=st.columns(2); desc=c1.text_input('Asset description / type'); loc=c2.text_input('Location')
        c3,c4=st.columns(2); processor=c3.text_input('Processor / specification'); ram=c4.text_input('RAM'); storage=st.text_input('Storage')
        c5,c6=st.columns(2); purchase=c5.date_input('Purchase date',value=None); warranty=c6.date_input('Warranty expiry',value=None)
        c7,c8=st.columns(2); cost=c7.number_input('Purchase cost (AED)',min_value=0.0,step=100.0); vendor=c8.text_input('Vendor')
        condition=st.selectbox('Condition',['New','Good','Fair','Damaged','Needs Repair']); notes=st.text_area('Notes'); save=st.form_submit_button('Save asset',type='primary')
    if save:
        try:
            with SessionLocal.begin() as db:
                aid=next_code(db,'AST','assets','asset_id'); db.add(Asset(asset_id=aid,category_id=cat.id,brand_model_id=bm.id if bm else None,asset_type=desc.strip() or None,serial_number=serial.strip() or None,purchase_date=purchase,purchase_cost=cost or None,vendor=vendor.strip() or None,warranty_expiry=warranty,operational_status='In Stock',condition=condition,location=loc.strip() or None,processor=processor.strip() or None,ram=ram.strip() or None,storage=storage.strip() or None,notes=notes.strip() or None)); db.add(AuditLog(actor=str(user),action='CREATE',entity='Asset',entity_id=aid,details=f'Created asset; status=In Stock; condition={condition}'))
            st.success(f'Created {aid}'); st.rerun()
        except IntegrityError: st.error('That serial number is already registered.')
with SessionLocal() as db:
    rows=db.execute(select(Asset,AssetCategory.name,BrandModel.brand,BrandModel.model).join(AssetCategory,Asset.category_id==AssetCategory.id).outerjoin(BrandModel,Asset.brand_model_id==BrandModel.id).order_by(Asset.asset_id)).all()
q=st.text_input('Search assets',placeholder='Asset ID, serial, brand, model, category or location'); status_filter=st.multiselect('Filter by status',['In Stock','Under Repair','Retired','Disposed','Lost'],default=[])
filtered=[r for r in rows if (not status_filter or r[0].operational_status in status_filter) and (not q or q.lower() in ' '.join(str(v or '') for v in [r[0].asset_id,r[0].serial_number,r[1],r[2],r[3],r[0].asset_type,r[0].location]).lower())]
st.subheader('Asset register'); st.dataframe([{'Asset ID':a.asset_id,'Category':c,'Brand':b,'Model':m,'Description':a.asset_type,'Serial':a.serial_number,'Status':a.operational_status,'Condition':a.condition,'Location':a.location,'Warranty expiry':a.warranty_expiry} for a,c,b,m in filtered],use_container_width=True,hide_index=True)
if rows:
    st.subheader('Edit asset')
    selected=st.selectbox('Select asset', [r[0] for r in rows],format_func=lambda a:f'{a.asset_id} — {a.asset_type or "Asset"}',key='asset_edit_select')
    with SessionLocal() as db: active=db.scalar(select(Assignment).where(Assignment.asset_id==selected.asset_id,Assignment.status=='Assigned').limit(1))
    with st.form('edit_asset'):
        cat_ids=[c.id for c in cats]; selected_cat=st.selectbox('Category',cats,index=cat_ids.index(selected.category_id),format_func=lambda x:x.name)
        brand_opts=[None]+brands; bm_ids=[None]+[b.id for b in brands]; selected_bm=st.selectbox('Brand and model',brand_opts,index=bm_ids.index(selected.brand_model_id) if selected.brand_model_id in bm_ids else 0,format_func=lambda x:'— Not specified —' if x is None else f'{x.brand} {x.model}')
        serial=st.text_input('Serial number',selected.serial_number or ''); desc=st.text_input('Description / type',selected.asset_type or ''); loc=st.text_input('Location',selected.location or '')
        c1,c2=st.columns(2); processor=c1.text_input('Processor',selected.processor or ''); ram=c2.text_input('RAM',selected.ram or ''); storage=st.text_input('Storage',selected.storage or '')
        c3,c4=st.columns(2); purchase=c3.date_input('Purchase date',selected.purchase_date or date.today()); warranty=c4.date_input('Warranty expiry',selected.warranty_expiry or date.today())
        c5,c6=st.columns(2); cost=c5.number_input('Purchase cost (AED)',min_value=0.0,value=float(selected.purchase_cost or 0),step=100.0); vendor=c6.text_input('Vendor',selected.vendor or '')
        condition=st.selectbox('Condition',['New','Good','Fair','Damaged','Needs Repair'],index=['New','Good','Fair','Damaged','Needs Repair'].index(selected.condition))
        allowed=['In Stock','Under Repair','Retired','Disposed','Lost']
        if active: allowed=['Assigned']
        status=st.selectbox('Operational status',allowed,index=allowed.index('Assigned' if active else selected.operational_status) if ('Assigned' if active else selected.operational_status) in allowed else 0,disabled=bool(active))
        notes=st.text_area('Notes',selected.notes or ''); update=st.form_submit_button('Save asset changes',type='primary')
    if active: st.caption('This asset has an active assignment. Its status is controlled by the assignment/return workflow until it is returned.')
    if update:
        try:
            with SessionLocal.begin() as db:
                row=db.get(Asset,selected.asset_id); old={k:getattr(row,k) for k in ['category_id','brand_model_id','serial_number','asset_type','location','processor','ram','storage','purchase_date','warranty_expiry','purchase_cost','vendor','condition','operational_status','notes']}
                new={'category_id':selected_cat.id,'brand_model_id':selected_bm.id if selected_bm else None,'serial_number':serial.strip() or None,'asset_type':desc.strip() or None,'location':loc.strip() or None,'processor':processor.strip() or None,'ram':ram.strip() or None,'storage':storage.strip() or None,'purchase_date':purchase,'warranty_expiry':warranty,'purchase_cost':cost or None,'vendor':vendor.strip() or None,'condition':condition,'operational_status':row.operational_status if active else status,'notes':notes.strip() or None}
                changes={k:{'old':str(old[k]) if old[k] is not None else None,'new':str(v) if v is not None else None} for k,v in new.items() if old[k]!=v}
                for k,v in new.items(): setattr(row,k,v)
                if changes: db.add(AuditLog(actor=str(user),action='UPDATE',entity='Asset',entity_id=row.asset_id,details=str(changes)))
            st.success('Asset updated.'); st.rerun()
        except IntegrityError: st.error('That serial number is already assigned to another asset.')
