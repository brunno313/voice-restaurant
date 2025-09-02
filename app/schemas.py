from pydantic import BaseModel, Field
from typing import List, Optional

class OrderItemIn(BaseModel):
    sku: str
    name: Optional[str] = None
    qty: int = 1
    unit_price: Optional[float] = None

class OrderIn(BaseModel):
    customer_name: Optional[str] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    notes: Optional[str] = None
    items: List[OrderItemIn] = Field(default_factory=list)
    payment_method: Optional[str] = Field(default="cash_on_delivery")

class OrderItemOut(BaseModel):
    sku: str
    name: str
    qty: int
    unit_price: float
    total: float

class OrderOut(BaseModel):
    id: int
    items: List[OrderItemOut]
    subtotal: float
    delivery_fee: float
    tax: float
    grand_total: float
    status: str

class LLMIntent(BaseModel):
    intent: str
    text: str
    items: List[OrderItemIn] = Field(default_factory=list)
    customer_name: Optional[str] = None
    address: Optional[str] = None
    payment_method: Optional[str] = None
    clarification_needed: bool = False
    clarification_question: Optional[str] = None
