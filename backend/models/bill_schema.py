"""
Data models for bill extraction and structured information
"""
from pydantic import BaseModel, Field
from typing import List, Optional, Union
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


class DocumentBase(BaseModel):
    """Base class for common fields in invoices and receipts"""
    merchant_name: str = Field(...,
                               description="Name of the merchant/seller/vendor")
    merchant_address: Optional[str] = Field(
        None, description="Address of the merchant/seller")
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
    total_discount: Optional[float] = Field(
        default=None, description="Total discount amount")
    payment_method: Optional[str] = Field(
        None, description="Method of payment")


class InvoiceData(DocumentBase):
    """Structured invoice information extracted from an image"""
    document_type: str = Field(
        default="invoice", description="Document type identifier")
    due_date: Optional[str] = Field(
        None, description="Due date for invoice")
    customer_name: Optional[str] = Field(
        None, description="Customer/Bill-to name")
    billing_address: Optional[str] = Field(
        None, description="Billing address for the customer")
    billing_address_recipient: Optional[str] = Field(
        None, description="Recipient name for billing address")
    shipping_address: Optional[str] = Field(
        None, description="Shipping address")
    shipping_address_recipient: Optional[str] = Field(
        None, description="Recipient name for shipping address")
    vendor_tax_id: Optional[str] = Field(
        None, description="Vendor/Merchant tax ID (GST, VAT, etc)")


class ReceiptData(DocumentBase):
    """Structured receipt information extracted from an image"""
    document_type: str = Field(
        default="receipt", description="Document type identifier")
    staff_id: Optional[str] = Field(None, description="Staff ID of cashier")
    store_location: Optional[str] = Field(
        None, description="Store location/branch")
    tip_amount: Optional[float] = Field(
        None, description="Tip amount for receipts")
    total_with_tip: Optional[float] = Field(
        None, description="Total including tip")


# Union type for backward compatibility
BillData = Union[InvoiceData, ReceiptData]


class ChatMessage(BaseModel):
    """Chat message model"""
    role: str = Field(..., description="Role: 'user' or 'assistant'")
    content: str = Field(..., description="Message content")


class BillQueryRequest(BaseModel):
    """Request for querying bill information"""
    query: str = Field(..., description="User query about the bill")
    bill_data: Union[InvoiceData,
                     ReceiptData] = Field(..., description="Bill data to query against")


class ExportRequest(BaseModel):
    """Request to export bill data"""
    bill_data: Union[InvoiceData,
                     ReceiptData] = Field(..., description="Bill data to export")
    filename: Optional[str] = Field(
        None, description="Optional filename for export")


class ChatRequest(BaseModel):
    """Request for chat with optional bill context"""
    message: str = Field(..., description="User message")
    bill_context: Optional[dict] = Field(
        None, description="Optional bill data context")
    filename: Optional[str] = Field(
        None, description="Custom filename for export")
