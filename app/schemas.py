from pydantic import BaseModel, Field


class DemandCreate(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=100)
    customer_phone: str = Field(..., min_length=5, max_length=40)
    customer_email: str | None = None
    customer_wechat: str | None = None
    customer_whatsapp: str | None = None
    product_name: str = Field(..., min_length=1, max_length=300)
    product_link: str | None = None
    product_brand: str | None = None
    product_specs: str | None = None
    quantity: int = Field(default=1, ge=1, le=99999)
    budget: str | None = None
    currency: str = "CNY"
    destination_country: str = "中国"
    destination_city: str | None = None
    shipping_address: str | None = None
    notes: str | None = None


class QuoteCreate(BaseModel):
    product_price: float = Field(ge=0)
    shipping_fee: float = Field(default=0, ge=0)
    service_fee: float = Field(default=0, ge=0)
    other_fee: float = Field(default=0, ge=0)
    currency: str = "CNY"
    estimated_days: str | None = None
    supplier_info: str | None = None
    details: str | None = None


class StatusUpdate(BaseModel):
    status: str
    note: str | None = None
    admin_notes: str | None = None
