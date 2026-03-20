"""
Data models for bill extraction and structured information
"""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class LineItem(BaseModel):
    """Line item in a bill"""
    item_name: str = Field(..., description="Name of the item purchased")
    quantity: float = Field(..., description="Quantity of the item")
    unit_price: float = Field(..., description="Unit price of the item")
    total_price: float = Field(...,
                               description="Total price for this line item")
    tax: Optional[float] = Field(
        None, description="Tax amount for this line item")


class BillData(BaseModel):
    """Structured bill information extracted from an image"""
    merchant_name: str = Field(...,
                               description="Name of the merchant/retailer")
    merchant_address: Optional[str] = Field(
        None, description="Address of the merchant")
    merchant_phone: Optional[str] = Field(
        None, description="Phone number of the merchant")
    transaction_date: Optional[str] = Field(
        None, description="Date of transaction")
    transaction_time: Optional[str] = Field(
        None, description="Time of transaction")
    invoice_number: Optional[str] = Field(
        None, description="Invoice/Receipt number")
    line_items: List[LineItem] = Field(...,
                                       description="List of items purchased")
    subtotal: float = Field(..., description="Subtotal before tax")
    tax_amount: float = Field(default=0.0, description="Total tax amount")
    total_amount: float = Field(..., description="Total amount to be paid")
    payment_method: Optional[str] = Field(
        None, description="Method of payment")
    staff_id: Optional[str] = Field(None, description="Staff ID of cashier")
    store_location: Optional[str] = Field(
        None, description="Store location/branch")


class ChatMessage(BaseModel):
    """Chat message model"""
    role: str = Field(..., description="Role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content")


class BillQueryRequest(BaseModel):
    """Request for querying bill information"""
    query: str = Field(..., description="User query about the bill")
    bill_data: BillData = Field(..., description="Bill data to query against")


class ExportRequest(BaseModel):
    """Request to export bill data"""
    bill_data: BillData = Field(..., description="Bill data to export")
    filename: Optional[str] = Field(
        None, description="Optional filename for export")


class ChatRequest(BaseModel):
    """Request for chat with optional bill context"""
    message: str = Field(..., description="User message")
    bill_context: Optional[dict] = Field(
        None, description="Optional bill data context")
    filename: Optional[str] = Field(
        None, description="Custom filename for export")
