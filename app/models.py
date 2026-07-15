from __future__ import annotations

import enum
import secrets
import string
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def generate_order_no() -> str:
    """Readable request id like CS-20260716-A3K9."""
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    alphabet = string.ascii_uppercase + string.digits
    rand = "".join(secrets.choice(alphabet) for _ in range(4))
    return f"CS-{date_part}-{rand}"


class OrderStatus(str, enum.Enum):
    pending = "pending"  # 已提交
    reviewing = "reviewing"  # 需求沟通中
    sourcing = "sourcing"  # 寻源匹配中
    inspecting = "inspecting"  # 实地考察/拍摄中
    reporting = "reporting"  # 报告整理中
    quoted = "quoted"  # 已报价
    confirmed = "confirmed"  # 客户确认
    purchasing = "purchasing"  # 采购/跟单中
    shipped = "shipped"  # 样品/货物已发
    completed = "completed"  # 已完成
    cancelled = "cancelled"  # 已取消


STATUS_LABELS: dict[OrderStatus, str] = {
    OrderStatus.pending: "已提交",
    OrderStatus.reviewing: "需求沟通中",
    OrderStatus.sourcing: "寻源匹配中",
    OrderStatus.inspecting: "实地考察中",
    OrderStatus.reporting: "报告整理中",
    OrderStatus.quoted: "已报价",
    OrderStatus.confirmed: "已确认",
    OrderStatus.purchasing: "采购跟单中",
    OrderStatus.shipped: "样品/货物已发",
    OrderStatus.completed: "已完成",
    OrderStatus.cancelled: "已取消",
}

# 服务类型（多选，存逗号分隔）
SERVICE_OPTIONS: list[tuple[str, str]] = [
    ("sourcing", "供应商寻源匹配"),
    ("factory_visit", "实地验厂 / 工厂考察"),
    ("video", "视频拍摄 / 实时连线"),
    ("sampling", "打样 / 样品采购"),
    ("qc", "质检验货"),
    ("negotiation", "议价与合同协助"),
    ("purchasing", "代采下单跟单"),
    ("shipping", "物流与出口协助"),
]

SERVICE_LABELS: dict[str, str] = {k: v for k, v in SERVICE_OPTIONS}


class DemandOrder(Base):
    __tablename__ = "demand_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(String(32), unique=True, index=True, default=generate_order_no)

    # Company / contact (B2B)
    company_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    company_country: Mapped[str | None] = mapped_column(String(100), nullable=True)
    company_city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    customer_name: Mapped[str] = mapped_column(String(100))
    job_title: Mapped[str | None] = mapped_column(String(100), nullable=True)
    customer_phone: Mapped[str] = mapped_column(String(40), index=True)
    customer_email: Mapped[str | None] = mapped_column(String(200), nullable=True)
    customer_wechat: Mapped[str | None] = mapped_column(String(100), nullable=True)
    customer_whatsapp: Mapped[str | None] = mapped_column(String(40), nullable=True)

    # Procurement need
    product_name: Mapped[str] = mapped_column(String(300))
    product_category: Mapped[str | None] = mapped_column(String(100), nullable=True)
    product_link: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    product_brand: Mapped[str | None] = mapped_column(String(200), nullable=True)
    product_specs: Mapped[str | None] = mapped_column(Text, nullable=True)
    target_market: Mapped[str | None] = mapped_column(String(200), nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    moq_note: Mapped[str | None] = mapped_column(String(200), nullable=True)
    budget: Mapped[str | None] = mapped_column(String(100), nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    target_unit_price: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # Services & field work
    service_types: Mapped[str | None] = mapped_column(String(500), nullable=True)  # comma codes
    preferred_cities: Mapped[str | None] = mapped_column(String(300), nullable=True)
    known_suppliers: Mapped[str | None] = mapped_column(Text, nullable=True)
    visit_requirements: Mapped[str | None] = mapped_column(Text, nullable=True)
    video_requirements: Mapped[str | None] = mapped_column(Text, nullable=True)
    timeline: Mapped[str | None] = mapped_column(String(200), nullable=True)
    language: Mapped[str | None] = mapped_column(String(50), nullable=True)

    # Logistics (optional)
    destination_country: Mapped[str] = mapped_column(String(100), default="")
    destination_city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    shipping_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus, name="order_status", native_enum=False),
        default=OrderStatus.pending,
        index=True,
    )
    admin_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    deliverable_links: Mapped[str | None] = mapped_column(Text, nullable=True)  # report/video links for client

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    quotes: Mapped[list[Quote]] = relationship(
        "Quote", back_populates="order", cascade="all, delete-orphan", order_by="Quote.created_at.desc()"
    )
    status_logs: Mapped[list[StatusLog]] = relationship(
        "StatusLog", back_populates="order", cascade="all, delete-orphan", order_by="StatusLog.created_at.desc()"
    )

    def service_list(self) -> list[str]:
        if not self.service_types:
            return []
        return [s.strip() for s in self.service_types.split(",") if s.strip()]

    def service_labels(self) -> list[str]:
        return [SERVICE_LABELS.get(s, s) for s in self.service_list()]


class Quote(Base):
    __tablename__ = "quotes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("demand_orders.id", ondelete="CASCADE"), index=True)

    # B2B quote breakdown (labels differ in UI)
    product_price: Mapped[float] = mapped_column(Float, default=0)  # estimated goods cost
    shipping_fee: Mapped[float] = mapped_column(Float, default=0)  # logistics estimate
    service_fee: Mapped[float] = mapped_column(Float, default=0)  # service package fee
    other_fee: Mapped[float] = mapped_column(Float, default=0)  # travel / video / misc
    currency: Mapped[str] = mapped_column(String(10), default="USD")
    estimated_days: Mapped[str | None] = mapped_column(String(50), nullable=True)
    supplier_info: Mapped[str | None] = mapped_column(String(500), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[int] = mapped_column(Integer, default=1)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    order: Mapped[DemandOrder] = relationship("DemandOrder", back_populates="quotes")

    @property
    def total(self) -> float:
        return float(self.product_price or 0) + float(self.shipping_fee or 0) + float(
            self.service_fee or 0
        ) + float(self.other_fee or 0)


class StatusLog(Base):
    __tablename__ = "status_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("demand_orders.id", ondelete="CASCADE"), index=True)
    from_status: Mapped[str | None] = mapped_column(String(40), nullable=True)
    to_status: Mapped[str] = mapped_column(String(40))
    note: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    order: Mapped[DemandOrder] = relationship("DemandOrder", back_populates="status_logs")


class AdminUser(Base):
    __tablename__ = "admin_users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(80), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(200))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
