"""
Service for Azure Document Intelligence (Form Recognizer)
"""
import base64
import json
from typing import Optional
import logging
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.core.credentials import AzureKeyCredential
from config import (
    DOCUMENT_INTELLIGENCE_ENDPOINT,
    DOCUMENT_INTELLIGENCE_KEY,
)
from models.bill_schema import BillData, LineItem

logger = logging.getLogger(__name__)


class DocumentIntelligenceService:
    """Service for document analysis using Azure Document Intelligence"""

    def __init__(self):
        """Initialize Document Intelligence client"""
        try:
            self.client = DocumentIntelligenceClient(
                endpoint=DOCUMENT_INTELLIGENCE_ENDPOINT,
                credential=AzureKeyCredential(DOCUMENT_INTELLIGENCE_KEY)
            )
        except Exception as e:
            logger.error(
                f"Failed to initialize Document Intelligence client: {e}")
            self.client = None

    def extract_bill_data(self, image_path: str) -> Optional[BillData]:
        """
        Extract structured bill information from an image using Document Intelligence.
        Falls back to GPT-4V if Document Intelligence is unavailable.

        Args:
            image_path: Path to the bill image

        Returns:
            Extracted BillData object or None if extraction fails
        """
        try:
            if not self.client:
                logger.warning(
                    "Document Intelligence client not available, will use fallback")
                return None

            # Read image and encode as base64
            with open(image_path, "rb") as image_file:
                image_data = base64.b64encode(
                    image_file.read()).decode("utf-8")

            # Determine image format
            image_format = "image/jpeg"
            if image_path.lower().endswith(".png"):
                image_format = "image/png"
            elif image_path.lower().endswith(".webp"):
                image_format = "image/webp"

            # Analyze document using prebuilt receipt model
            # Convert base64 to bytes for the API call
            image_bytes = base64.b64decode(image_data)

            poller = self.client.begin_analyze_document(
                model_id="prebuilt-receipt",
                # document=image_bytes,
                content_type=image_format,
                body=image_bytes
            )
            result = poller.result()

            # Extract information from the result
            bill_data = self._parse_receipt_result(result)
            return bill_data

        except Exception as e:
            logger.error(
                f"Error extracting bill data with Document Intelligence: {e}")
            return None

    def _parse_receipt_result(self, result) -> BillData:
        """
        Parse Document Intelligence receipt result into BillData model

        Args:
            result: Result from Document Intelligence API

        Returns:
            BillData object with extracted information
        """
        try:
            documents = result.documents if hasattr(
                result, 'documents') else []

            if not documents:
                raise ValueError("No documents found in the result")

            doc_result = documents[0]
            fields = doc_result.fields if hasattr(doc_result, 'fields') else {}

            # Extract merchant information
            merchant_name = self._extract_field(
                fields.get("MerchantName"), "valueString")
            merchant_address = self._extract_address(
                fields.get("MerchantAddress"))
            merchant_phone = self._extract_field(
                fields.get("MerchantPhoneNumber"), "valueString")

            # Extract transaction details
            transaction_date = self._extract_field(
                fields.get("TransactionDate"), "valueDate")
            transaction_time = self._extract_field(
                fields.get("TransactionTime"), "valueString")
            invoice_number = self._extract_field(
                fields.get("ReceiptNumber"), "valueString")

            # Extract line items
            line_items = []
            items_field = fields.get("Items", {})
            if items_field and hasattr(items_field, 'value_array'):
                items_array = items_field.value_array
                if items_array:
                    for item in items_array:
                        if hasattr(item, 'value_object'):
                            item_fields = item.value_object
                            description = self._extract_field(
                                item_fields.get("Description"), "valueString") or "Item"
                            quantity = float(self._extract_field(
                                item_fields.get("Quantity"), "valueNumber") or "1")
                            price = float(self._extract_currency(
                                item_fields.get("Price")) or "0")
                            total_price = float(self._extract_currency(
                                item_fields.get("TotalPrice")) or "0")

                            line_items.append(LineItem(
                                item_name=description,
                                quantity=quantity,
                                unit_price=price,
                                total_price=total_price,
                                tax=None  # Not available in item level
                            ))

            # Extract totals
            total_amount = float(self._extract_currency(
                fields.get("Total")) or "0")
            subtotal = float(self._extract_currency(
                fields.get("Subtotal")) or "0")
            tax_amount = float(self._extract_currency(
                fields.get("TotalTax")) or "0")

            # Extract payment method
            payment_method = self._extract_field(
                fields.get("PaymentMethod"), "valueString")

            return BillData(
                merchant_name=merchant_name or "Unknown Merchant",
                merchant_address=merchant_address,
                merchant_phone=merchant_phone,
                transaction_date=transaction_date,
                transaction_time=transaction_time,
                invoice_number=invoice_number,
                line_items=line_items or [LineItem(
                    item_name="Item",
                    quantity=1,
                    unit_price=0,
                    total_price=0
                )],
                subtotal=subtotal,
                tax_amount=tax_amount,
                total_amount=total_amount,
                payment_method=payment_method
            )

        except Exception as e:
            logger.error(f"Error parsing receipt result: {e}")
            raise

    def _extract_field(self, field, field_type: str = None) -> Optional[str]:
        """
        Extract value from a field object based on field type

        Args:
            field: Field object from Azure Document Intelligence
            field_type: Type of field (valueString, valueDate, valueNumber, etc.)

        Returns:
            Extracted string value or None
        """
        if field is None:
            return None

        # Try specific field type first
        if field_type == "valueString" and hasattr(field, 'value_string'):
            return str(field.value_string)
        elif field_type == "valueDate" and hasattr(field, 'value_date'):
            return str(field.value_date)
        elif field_type == "valueNumber" and hasattr(field, 'value_number'):
            return str(field.value_number)

        # Handle camelCase attributes (from actual API)
        if hasattr(field, 'valueString'):
            return str(field.valueString)
        if hasattr(field, 'valueDate'):
            return str(field.valueDate)
        if hasattr(field, 'valueNumber'):
            return str(field.valueNumber)
        if hasattr(field, 'content'):
            return str(field.content)

        return None

    def _extract_currency(self, field) -> Optional[float]:
        """
        Extract currency amount from a field object

        Args:
            field: Currency field object from Azure Document Intelligence

        Returns:
            Extracted float amount or None
        """
        if field is None:
            return None

        try:
            # Check for snake_case attribute
            if hasattr(field, 'value_currency'):
                value_currency = field.value_currency
                if value_currency and hasattr(value_currency, 'amount'):
                    return value_currency.amount

            # Check for camelCase attribute (actual API)
            if hasattr(field, 'valueCurrency'):
                value_currency = field.valueCurrency
                if value_currency and hasattr(value_currency, 'amount'):
                    return value_currency.amount

            # Try content field as fallback
            if hasattr(field, 'content'):
                return float(field.content)
        except (ValueError, TypeError, AttributeError):
            pass

        return None

    def _extract_address(self, field) -> Optional[str]:
        """
        Extract address from a field object

        Args:
            field: Address field object from Azure Document Intelligence

        Returns:
            Formatted address string or None
        """
        if field is None:
            return None

        try:
            # Check for valueAddress
            if hasattr(field, 'value_address'):
                addr = field.value_address
            elif hasattr(field, 'valueAddress'):
                addr = field.valueAddress
            else:
                # Fallback to content
                if hasattr(field, 'content'):
                    return str(field.content)
                return None

            # Build address from components
            parts = []
            if hasattr(addr, 'house') and addr.house:
                parts.append(addr.house)
            if hasattr(addr, 'road') and addr.road:
                parts.append(addr.road)
            if hasattr(addr, 'city') and addr.city:
                parts.append(addr.city)
            if hasattr(addr, 'state') and addr.state:
                parts.append(addr.state)
            if hasattr(addr, 'postalCode') and addr.postalCode:
                parts.append(addr.postalCode)
            if hasattr(addr, 'countryRegion') and addr.countryRegion:
                parts.append(addr.countryRegion)

            return ", ".join(parts) if parts else None
        except Exception:
            return field.content if hasattr(field, 'content') else None

    def _safe_float(self, value: Optional[str]) -> Optional[float]:
        """Safely convert string to float"""
        try:
            return float(value) if value else None
        except (ValueError, TypeError):
            return None
