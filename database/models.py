from datetime import date, datetime
from sqlalchemy import String, Date, DateTime, ForeignKey, Text, Numeric, CheckConstraint, Index, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

class Base(DeclarativeBase):
    pass

class Employee(Base):
    __tablename__ = "employees"
    employee_id: Mapped[str] = mapped_column(String(30), primary_key=True)
    full_name: Mapped[str] = mapped_column(String(160), nullable=False)
    department: Mapped[str | None] = mapped_column(String(100))
    designation: Mapped[str | None] = mapped_column(String(120))
    email: Mapped[str | None] = mapped_column(String(255), unique=True)
    employment_status: Mapped[str] = mapped_column(String(30), nullable=False)
    join_date: Mapped[date | None] = mapped_column(Date)
    phone: Mapped[str | None] = mapped_column(String(40))
    manager_employee_id: Mapped[str | None] = mapped_column(ForeignKey("employees.employee_id"))
    employee_state: Mapped[str] = mapped_column(String(20), nullable=False, default="Active", server_default="Active")
    exit_date: Mapped[date | None] = mapped_column(Date)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (
        CheckConstraint("employment_status IN ('FTE','Probation FTE','Internship','Notice Period')"),
        CheckConstraint("employee_state IN ('Active','Inactive')"),
    )

class AssetCategory(Base):
    __tablename__ = "asset_categories"
    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)

class BrandModel(Base):
    __tablename__ = "brand_models"
    id: Mapped[int] = mapped_column(primary_key=True)
    brand: Mapped[str] = mapped_column(String(100), nullable=False)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("asset_categories.id"))
    __table_args__ = (UniqueConstraint("brand", "model", "category_id", name="uq_brand_model_category"),)

class Asset(Base):
    __tablename__ = "assets"
    asset_id: Mapped[str] = mapped_column(String(30), primary_key=True)
    category_id: Mapped[int] = mapped_column(ForeignKey("asset_categories.id"), nullable=False)
    brand_model_id: Mapped[int | None] = mapped_column(ForeignKey("brand_models.id"))
    asset_type: Mapped[str | None] = mapped_column(String(120))
    serial_number: Mapped[str | None] = mapped_column(String(160), unique=True)
    purchase_date: Mapped[date | None] = mapped_column(Date)
    purchase_cost: Mapped[float | None] = mapped_column(Numeric(12, 2))
    vendor: Mapped[str | None] = mapped_column(String(160))
    warranty_expiry: Mapped[date | None] = mapped_column(Date)
    operational_status: Mapped[str] = mapped_column(String(30), default="In Stock", server_default="In Stock")
    condition: Mapped[str] = mapped_column(String(30), default="New", server_default="New")
    location: Mapped[str | None] = mapped_column(String(120))
    processor: Mapped[str | None] = mapped_column(String(120))
    ram: Mapped[str | None] = mapped_column(String(60))
    storage: Mapped[str | None] = mapped_column(String(100))
    notes: Mapped[str | None] = mapped_column(Text)
    __table_args__ = (
        CheckConstraint("operational_status IN ('In Stock','Under Repair','Retired','Disposed','Lost')"),
        CheckConstraint("condition IN ('New','Good','Fair','Damaged','Needs Repair')"),
    )

class Assignment(Base):
    __tablename__ = "assignments"
    assignment_id: Mapped[str] = mapped_column(String(30), primary_key=True)
    asset_id: Mapped[str] = mapped_column(ForeignKey("assets.asset_id"), nullable=False)
    employee_id: Mapped[str] = mapped_column(ForeignKey("employees.employee_id"), nullable=False)
    assign_date: Mapped[date] = mapped_column(Date, nullable=False)
    reason: Mapped[str] = mapped_column(String(100))
    assigned_by: Mapped[str | None] = mapped_column(String(160))
    expected_return_date: Mapped[date | None] = mapped_column(Date)
    return_date: Mapped[date | None] = mapped_column(Date)
    issue_condition: Mapped[str | None] = mapped_column(String(30))
    return_condition: Mapped[str | None] = mapped_column(String(30))
    notes: Mapped[str | None] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(20), default="Assigned", server_default="Assigned")
    __table_args__ = (
        CheckConstraint("status IN ('Assigned','Returned','Transferred','Lost','Written Off')"),
        Index("uq_active_assignment_asset", "asset_id", unique=True, postgresql_where=(status == "Assigned")),
    )

class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[str] = mapped_column(String(50), nullable=False)
    entity: Mapped[str] = mapped_column(String(50), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(50), nullable=False)
    details: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class AppUser(Base):
    """Application access profile linked to a Microsoft Entra email identity."""
    __tablename__ = "app_users"
    email: Mapped[str] = mapped_column(String(255), primary_key=True)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    role: Mapped[str] = mapped_column(String(30), nullable=False, default="Read-only", server_default="Read-only")
    is_active: Mapped[bool] = mapped_column(default=True, server_default="true", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    __table_args__ = (CheckConstraint("role IN ('Administrator','IT Staff','Manager','Read-only')"),)
