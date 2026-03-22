"""
Service for Azure OpenAI and AI Foundry operations
"""
import base64
import json
import logging
from typing import Optional, List, Union
from openai import AzureOpenAI
from config import (
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_KEY,
    AZURE_OPENAI_DEPLOYMENT,
    AZURE_OPENAI_API_VERSION,
)
from models.bill_schema import InvoiceData, ReceiptData, LineItem, BillData

logger = logging.getLogger(__name__)


class AIService:
    """Service for AI operations using Azure OpenAI"""

    def __init__(self):
        """Initialize Azure OpenAI client"""
        try:
            self.client = AzureOpenAI(
                api_key=AZURE_OPENAI_KEY,
                api_version=AZURE_OPENAI_API_VERSION,
                azure_endpoint=AZURE_OPENAI_ENDPOINT
            )
            self.deployment = AZURE_OPENAI_DEPLOYMENT
        except Exception as e:
            logger.error(f"Failed to initialize Azure OpenAI client: {e}")
            self.client = None

    def extract_bill_with_vision(self, image_path: str) -> Optional[BillData]:
        """
        Extract bill information from image using GPT-4o and structured output.
        This provides high accuracy using generative AI.

        Args:
            image_path: Path to the bill image

        Returns:
            Extracted BillData object or None if extraction fails
        """
        if not self.client:
            logger.error("Azure OpenAI client not available")
            return None

        try:
            # Read and encode image as base64
            with open(image_path, "rb") as image_file:
                image_data = base64.b64encode(
                    image_file.read()).decode("utf-8")

            # Determine image media type
            media_type = "image/jpeg"
            if image_path.lower().endswith(".png"):
                media_type = "image/png"
            elif image_path.lower().endswith(".webp"):
                media_type = "image/webp"

            # Create the extraction prompt
            extraction_prompt = """
                Analyze this document image and extract all information into a JSON structure.
                First, determine if this is an INVOICE or RECEIPT.
                
                Set "document_type" to "invoice" if this is an invoice or bill.
                Set "document_type" to "receipt" if this is a receipt or proof of purchase.
                
                Return ONLY valid JSON (no explanation text before or after) in this exact format:
                {
                    "document_type": "invoice" or "receipt",
                    "merchant_name": "Seller/Vendor/Business name",
                    "merchant_address": "Seller's full address",
                    "merchant_phone": "Seller's phone if visible",
                    "transaction_date": "Date in YYYY-MM-DD format",
                    "transaction_time": "Time if visible",
                    "invoice_number": "Invoice/Receipt number",
                    "line_items": [
                        {
                            "item_name": "Item description",
                            "quantity": 1.0,
                            "unit_price": 0.00,
                            "total_price": 0.00,
                            "tax": null or amount
                        }
                    ],
                    "subtotal": 0.00,
                    "tax_amount": 0.00,
                    "total_discount": 0.00 or null,
                    "total_amount": 0.00,
                    "payment_method": "Payment method if visible"
                }
                
                For INVOICES, also include if available:
                - due_date
                - customer_name (buyer/bill-to name)
                - billing_address (where to send bill)
                - billing_address_recipient (bill-to recipient name)
                - shipping_address (where to ship)
                - shipping_address_recipient (ship-to recipient name)
                - vendor_tax_id (GST, VAT, Tax ID, etc.)
                
                For RECEIPTS, also include if available:
                - staff_id, store_location, tip_amount, total_with_tip
                
                Be precise with all numeric values and dates. Extract all visible line items.
            """

            response = self.client.chat.completions.create(
                model=self.deployment,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "text",
                                "text": extraction_prompt
                            },
                            {
                                "type": "image_url",
                                "image_url": {
                                    "url": f"data:{media_type};base64,{image_data}"
                                }
                            }
                        ]
                    }
                ],
                temperature=0.1,  # Low temperature for consistency
                max_tokens=2000
            )

            # Parse the response
            response_text = response.choices[0].message.content
            bill_data = self._parse_ai_response(response_text)
            logger.info(f"Extracted bill data: {bill_data}")
            return bill_data

        except Exception as e:
            logger.error(f"Error extracting bill with GPT-4o: {e}")
            return None

    def answer_bill_query(self, query: str, bill_data: Union[InvoiceData, ReceiptData]) -> str:
        """
        Answer user queries based on extracted bill information.

        Args:
            query: User's question about the bill
            bill_data: Extracted bill data

        Returns:
            Answer to the user's question
        """
        if not self.client:
            return "Error: AI service not available"

        try:
            # Prepare comprehensive bill context with all available fields
            bill_context_dict = {
                "merchant_name": bill_data.merchant_name,
                "merchant_address": bill_data.merchant_address,
                "merchant_phone": bill_data.merchant_phone,
                "invoice_number": bill_data.invoice_number,
                "date": bill_data.transaction_date,
                "time": bill_data.transaction_time,
                "payment_method": bill_data.payment_method,
                "items": [
                    {
                        "name": item.item_name,
                        "qty": item.quantity,
                        "unit_price": item.unit_price,
                        "total": item.total_price,
                        "tax": item.tax
                    }
                    for item in bill_data.line_items
                ],
                "subtotal": bill_data.subtotal,
                "tax": bill_data.tax_amount,
                "total_discount": bill_data.total_discount if hasattr(bill_data, 'total_discount') else None,
                "total": bill_data.total_amount,
            }

            # Add invoice-specific fields if this is an invoice
            if isinstance(bill_data, InvoiceData):
                bill_context_dict.update({
                    "customer_name": bill_data.customer_name,
                    "billing_address": bill_data.billing_address,
                    "billing_address_recipient": bill_data.billing_address_recipient,
                    "shipping_address": bill_data.shipping_address,
                    "shipping_address_recipient": bill_data.shipping_address_recipient,
                    "vendor_tax_id": bill_data.vendor_tax_id,
                    "due_date": bill_data.due_date,
                })
            # Add receipt-specific fields if this is a receipt
            elif isinstance(bill_data, ReceiptData):
                bill_context_dict.update({
                    "staff_id": bill_data.staff_id,
                    "store_location": bill_data.store_location,
                    "tip_amount": bill_data.tip_amount,
                    "total_with_tip": bill_data.total_with_tip,
                })

            bill_context = json.dumps(bill_context_dict, indent=2)

            response = self.client.chat.completions.create(
                model=self.deployment,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that answers questions about invoices and receipts. Answer based only on the provided bill data. If the information is not available, clearly state that. When formatting responses: use plain bullet points (- ) for lists, never use bold or italic text, never mix formatting styles. Keep all responses clean and consistent."
                    },
                    {
                        "role": "user",
                        "content": f"Bill Information:\n{bill_context}\n\nQuestion: {query}"
                    }
                ],
                temperature=0.7,
                max_tokens=500
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"Error answering bill query: {e}")
            return f"Error processing query: {str(e)}"

    def chat(self, messages: List[dict]) -> str:
        """
        General chat functionality for chit-chat and conversations.

        Args:
            messages: List of message dictionaries with 'role' and 'content'

        Returns:
            Assistant's response
        """
        if not self.client:
            return "Error: AI service not available"

        try:
            response = self.client.chat.completions.create(
                model=self.deployment,
                messages=messages,
                temperature=0.7,
                max_tokens=500
            )

            return response.choices[0].message.content

        except Exception as e:
            logger.error(f"Error in chat: {e}")
            return f"Error: {str(e)}"

    def _parse_ai_response(self, response_text: str) -> Optional[Union[InvoiceData, ReceiptData]]:
        """
        Parse AI response and extract bill data.
        Attempts to find JSON in the response first, then parse as text.

        Args:
            response_text: Response from AI model

        Returns:
            InvoiceData or ReceiptData object or None
        """
        try:
            # Try to extract JSON from response
            json_start = response_text.find('{')
            json_end = response_text.rfind('}') + 1

            if json_start != -1 and json_end > json_start:
                json_str = response_text[json_start:json_end]
                data = json.loads(json_str)
            else:
                # If no JSON found, create from text response
                data = self._create_bill_from_text(response_text)

            # Transform to appropriate model based on document_type
            if isinstance(data, dict):
                return self._dict_to_bill_data(data)
            return data

        except Exception as e:
            logger.error(f"Error parsing AI response: {e}")
            return None

    def _create_bill_from_text(self, text: str) -> dict:
        """Create bill structure from text response"""
        # Basic parsing - in production, use more sophisticated parsing
        return {
            "document_type": "receipt",
            "merchant_name": "Unknown",
            "line_items": [],
            "subtotal": 0.0,
            "tax_amount": 0.0,
            "total_amount": 0.0
        }

    def _dict_to_bill_data(self, data: dict) -> Union[InvoiceData, ReceiptData]:
        """Convert dictionary to InvoiceData or ReceiptData object based on document_type"""
        # Extract line items
        line_items = []
        items = data.get("line_items", [])
        for item in items:
            if isinstance(item, dict):
                line_items.append(LineItem(
                    item_name=item.get("item_name", "Item"),
                    quantity=float(item.get("quantity", 1)),
                    unit_price=float(item.get("unit_price", 0)),
                    total_price=float(item.get("total_price", 0)),
                    tax=item.get("tax")
                ))

        # Common fields for both models
        common_fields = {
            "merchant_name": data.get("merchant_name", "Unknown"),
            "merchant_address": data.get("merchant_address"),
            "merchant_phone": data.get("merchant_phone"),
            "transaction_date": data.get("transaction_date"),
            "transaction_time": data.get("transaction_time"),
            "invoice_number": data.get("invoice_number"),
            "line_items": line_items or [LineItem(
                item_name="Item",
                quantity=1,
                unit_price=0,
                total_price=0
            )],
            "subtotal": float(data.get("subtotal", 0)),
            "tax_amount": float(data.get("tax_amount", 0)),
            "total_amount": float(data.get("total_amount", 0)),
            "payment_method": data.get("payment_method")
        }

        # Determine document type and create appropriate model
        doc_type = data.get("document_type", "receipt").lower()

        if doc_type == "invoice":
            return InvoiceData(
                **common_fields,
                due_date=data.get("due_date"),
                customer_name=data.get("customer_name"),
                customer_address=data.get("customer_address"),
                po_number=data.get("po_number"),
                vat_id=data.get("vat_id")
            )
        else:
            # Default to receipt
            return ReceiptData(
                **common_fields,
                staff_id=data.get("staff_id"),
                store_location=data.get("store_location"),
                tip_amount=data.get("tip_amount"),
                total_with_tip=data.get("total_with_tip")
            )
