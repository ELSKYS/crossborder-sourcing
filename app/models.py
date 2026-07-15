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
    """Readable order id like CB-20260716-A3K9."""
    date_part = datetime.now(timezone.utc).strftime("%Y%m%d")
    alphabet = string.ascii_uppercase + string.digits
    rand = "".join(secrets.choice(alphabet) for _ in range(4))
    return f"CB-{date_part}-{rand}"


class OrderStatus(str, enum.Enum):
    pending = "pending"  # 已提交，待处理
    reviewing = "reviewing"  # 审核中
    sourcing = "sourcing"  # 找货中
    quoted = "quoted"  # 已报价
    confirmed = "confirmed"  # 客户确认
    purchasing = "purchasing"  # 采购中
    shipped = "shipped"  # 已发货
    completed = "completed"  # 已完成
    cancelled = "cancelled"  # 已取消


STATUS_LABELS: dict[OrderStatus, str] = {
    OrderStatus.pending: "已提交",
    OrderStatus.reviewing: "审核中",
    OrderStatus.sourcing: "找货中",
    OrderStatus.quoted: "已报价",
    OrderStatus.confirmed: "已确认",
    OrderStatus.purchasing: "采购中",
    OrderStatus.shipped: "已发货",
    OrderStatus.completed: "已完成",
    OrderStatus.cancelled: "已取消",
}


class DemandOrder(Base):
    __tablename__ = "demand_orders"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(String(32), unique=True, index=True, default=generate_order_no)

    # Customer
    customer_name: Mapped[str] = mapped_column(String(100))
    customer_phone: Mapped[str] = mapped_column(String(40), index=True)
    customer_email: Mapped[str | None] = mapped_column(String(200), nullable=True)
    customer_wechat: Mapped[str | None] = mapped_column(String(100), nullable=True)
    customer_whatsapp: Mapped[str | None] = mapped_column(String(40), nullable=True)

    # Demand
    product_name: Mapped[str] = mapped_column(String(300))
    product_link: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    product_brand: Mapped[str | None] = mapped_column(String(200), nullable=True)
    product_specs: Mapped[str | None] = mapped_column(Text, nullable=True)
    quantity: Mapped[int] = mapped_column(Integer, default=1)
    budget: Mapped[str | None] = mapped_column(String(100), nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="CNY")
    destination_country: Mapped[str] = mapped_column(String(100), default="中国")
    destination_city: Mapped[str | None] = mapped_column(String(100), nullable=True)
    shipping_address: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    status: Mapped[OrderStatus] = mapped_column(
        Enum(OrderStatus, name="order_status", native_enum=False),
        default=OrderStatus.pending,
        index=True,
    )
    admin_notes: Mapped[str | None] = mapped_column(Text, nullable=True)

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


class Quote(Base):
    __tablename__ = "quotes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[int] = mapped_column(ForeignKey("demand_orders.id", ondelete="CASCADE"), index=True)

    product_price: Mapped[float] = mapped_column(Float, default=0)
    shipping_fee: Mapped[float] = mapped_column(Float, default=0)
    service_fee: Mapped[float] = mapped_column(Float, default=0)
    other_fee: Mapped[float] = mapped_column(Float, default=0)
    currency: Mapped[str] = mapped_column(String(10), default="CNY")
    estimated_days: Mapped[str | None] = mapped_column(String(50), nullable=True)
    supplier_info: Mapped[str | None] = mapped_column(String(500), nullable=True)
    details: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[int] = mapped_column(Integer, default=1)  # 1 active, 0 superseded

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
