from __future__ import annotations

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class UserCreate(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8)
    role: str
    phone: str | None = None
    branch_id: int | None = None


class BranchCreate(BaseModel):
    name: str
    city: str
    address: str
    phone: str
    capacity_per_hour: int = 120


class MenuItemCreate(BaseModel):
    branch_id: int
    name: str
    category: str
    price: float = Field(gt=0)
    preparation_minutes: int = Field(default=15, ge=1, le=180)
    station: str = "Main"
    image_url: str | None = None


class MenuItemUpdate(BaseModel):
    name: str | None = None
    category: str | None = None
    price: float | None = Field(default=None, gt=0)
    preparation_minutes: int | None = Field(default=None, ge=1, le=180)
    station: str | None = None
    is_available: bool | None = None


class OrderItemCreate(BaseModel):
    menu_item_id: int | None = None
    item_name: str
    quantity: int = Field(default=1, ge=1, le=50)
    unit_price: float = Field(gt=0)
    station: str = "Main"
    special_instructions: str | None = None


class OrderCreate(BaseModel):
    branch_id: int
    customer_name: str
    customer_phone: str
    channel: str = "direct"
    payment_status: str = "paid"
    payment_method: str = "online"
    delivery_address: str
    delivery_fee: float = 0
    promised_minutes: int = 35
    notes: str | None = None
    items: list[OrderItemCreate] = Field(min_length=1)


class InventoryCreate(BaseModel):
    branch_id: int
    name: str
    sku: str
    unit: str
    quantity: float = Field(ge=0)
    reorder_level: float = Field(ge=0)
    cost_per_unit: float = Field(ge=0)
    supplier_name: str | None = None
    expiry_date: str | None = None


class InventoryAdjust(BaseModel):
    change: float
    reason: str = Field(min_length=2, max_length=200)


class DeliveryAssign(BaseModel):
    agent_id: int
    eta_minutes: int = Field(default=25, ge=1, le=240)


class StatusUpdate(BaseModel):
    status: str


class PurchaseOrderCreate(BaseModel):
    supplier_id: int
    branch_id: int
    amount: float = Field(gt=0)
    expected_date: str
    notes: str | None = None


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)
