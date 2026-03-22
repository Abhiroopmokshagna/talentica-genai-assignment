"""
Service for Azure Document Intelligence (Form Recognizer)
"""
import base64
import json
import re
from typing import Optional, Union
import logging
from azure.ai.documentintelligence import DocumentIntelligenceClient
from azure.core.credentials import AzureKeyCredential
from config import (
    DOCUMENT_INTELLIGENCE_ENDPOINT,
    DOCUMENT_INTELLIGENCE_KEY,
)
from models.bill_schema import InvoiceData, ReceiptData, LineItem, BillData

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

    def extract_bill_data(self, image_path: str, document_type: str = "invoice") -> Optional[Union[InvoiceData, ReceiptData]]:
        """
        Extract structured invoice or receipt information from an image using Document Intelligence.
        Falls back to GPT-4o (multimodal) if Document Intelligence is unavailable.

        Args:
            image_path: Path to the invoice/receipt image
            document_type: Type of document - "invoice" or "receipt"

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

            # Convert base64 to bytes for the API call
            image_bytes = base64.b64decode(image_data)

            # Select the appropriate prebuilt model based on document type
            model_id = "prebuilt-receipt" if document_type.lower() == "receipt" else "prebuilt-invoice"
            logger.info(
                f"Using model: {model_id} for document type: {document_type}")

            poller = self.client.begin_analyze_document(
                model_id=model_id,
                content_type=image_format,
                body=image_bytes
            )
            result = poller.result()

            # Extract information from the result
            if document_type.lower() == "receipt":
                bill_data = self._parse_receipt_result(result)
            else:
                bill_data = self._parse_invoice_result(result)

            if bill_data:
                bill_data.document_type = document_type.lower()

            return bill_data

        except Exception as e:
            logger.error(
                f"Error extracting bill data with Document Intelligence: {e}")
            return None

    def _parse_invoice_result(self, result) -> InvoiceData:
        """
        Parse Document Intelligence invoice result into BillData model.
        Handles multiple invoice formats and field naming conventions.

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

            # DEBUG: Log available fields
            logger.info(
                f"Available fields from Document Intelligence: {list(fields.keys())}")

            # Extract VENDOR/MERCHANT information (seller)
            merchant_name = self._extract_field(
                fields.get("VendorName")) or self._extract_field(
                fields.get("MerchantName"))
            merchant_address = self._extract_address(
                fields.get("VendorAddress")) or self._extract_address(
                fields.get("MerchantAddress"))
            merchant_phone = self._extract_field(
                fields.get("MerchantPhoneNumber"))
            vendor_tax_id = self._extract_field(
                fields.get("VendorTaxId"))

            # Extract transaction details
            transaction_date = self._extract_field(
                fields.get("InvoiceDate")) or self._extract_field(
                fields.get("TransactionDate"))
            transaction_time = self._extract_field(
                fields.get("TransactionTime"))
            invoice_number = self._extract_field(
                fields.get("InvoiceId")) or self._extract_field(
                fields.get("InvoiceNumber"))

            # Extract line items
            line_items = self._extract_line_items(fields)

            # Extract totals - prefer InvoiceTotal for invoices
            total_amount = self._extract_currency(fields.get("InvoiceTotal")) or \
                self._extract_currency(fields.get("GrandTotal")) or \
                self._extract_currency(fields.get("Total")) or 0.0
            total_amount = float(total_amount) if total_amount else 0.0

            subtotal = self._extract_currency(fields.get("SubTotal")) or \
                self._extract_currency(fields.get("Subtotal")) or 0.0
            subtotal = float(subtotal) if subtotal else 0.0

            tax_amount = self._extract_currency(fields.get("TotalTax")) or \
                self._extract_currency(fields.get("TaxAmount")) or 0.0
            tax_amount = float(tax_amount) if tax_amount else 0.0

            total_discount = self._extract_currency(
                fields.get("TotalDiscount")) or 0.0
            total_discount = float(total_discount) if total_discount else None

            logger.info(
                f"Extracted totals - Total: {total_amount}, Subtotal: {subtotal}, Tax: {tax_amount}, Discount: {total_discount}")

            # Extract CUSTOMER/BILLING information (buyer)
            customer_name = self._extract_field(
                fields.get("CustomerName"))
            billing_address = self._extract_address(
                fields.get("BillingAddress"))
            billing_address_recipient = self._extract_field(
                fields.get("BillingAddressRecipient"))

            # Extract SHIPPING information
            shipping_address = self._extract_address(
                fields.get("ShippingAddress"))
            shipping_address_recipient = self._extract_field(
                fields.get("ShippingAddressRecipient"))

            payment_method = self._extract_field(
                fields.get("PaymentMethod"))

            return InvoiceData(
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
                total_discount=total_discount,
                payment_method=payment_method,
                customer_name=customer_name,
                billing_address=billing_address,
                billing_address_recipient=billing_address_recipient,
                shipping_address=shipping_address,
                shipping_address_recipient=shipping_address_recipient,
                vendor_tax_id=vendor_tax_id
            )

        except Exception as e:
            logger.error(f"Error parsing invoice result: {e}")
            raise

    def _extract_line_items(self, fields) -> list:
        """
        Extract line items from invoice.
        Tries multiple field name variations to handle different invoice formats:
        - Items (standard invoices)
        - LineItems (e-commerce invoices)
        - InvoiceItems (detailed invoices)
        """
        line_items = []

        # Try different field name variations for invoices
        line_items_variants = ["Items", "LineItems", "InvoiceItems", "Lines"]

        items_field = None
        for variant in line_items_variants:
            items_field = fields.get(variant)
            if items_field:
                logger.info(f"Found line items in field: {variant}")
                break

        if not items_field:
            logger.warning("No line items field found in any variant")
            return []

        # Extract items from array
        if hasattr(items_field, 'value_array'):
            items_array = items_field.value_array
            if items_array:
                for idx, item in enumerate(items_array):
                    extracted_item = self._extract_single_line_item(item)
                    if extracted_item:
                        line_items.append(extracted_item)
                        logger.debug(
                            f"Line item {idx}: {extracted_item.item_name} - Price: {extracted_item.unit_price}, Total: {extracted_item.total_price}")

        logger.info(f"Extracted {len(line_items)} line items")
        return line_items

    def _parse_receipt_result(self, result) -> ReceiptData:
        """
        Parse Document Intelligence receipt result into BillData model.
        Extracts fields specific to receipt documents from the prebuilt-receipt model.

        Args:
            result: Result from Document Intelligence API

        Returns:
            BillData object with extracted receipt information
        """
        try:
            documents = result.documents if hasattr(
                result, 'documents') else []

            if not documents:
                raise ValueError("No documents found in the result")

            doc_result = documents[0]
            fields = doc_result.fields if hasattr(doc_result, 'fields') else {}

            # DEBUG: Log available fields
            logger.info(
                f"Available receipt fields from Document Intelligence: {list(fields.keys())}")

            # Extract merchant information (receipt-specific field names)
            merchant_name = self._extract_field(
                fields.get("MerchantName"), "valueString") or self._extract_field(
                fields.get("VendorName"), "valueString")
            merchant_address = self._extract_address(
                fields.get("MerchantAddress"))
            merchant_phone = self._extract_field(
                fields.get("MerchantPhoneNumber"), "valueString")

            # Extract transaction details
            transaction_date = self._extract_field(
                fields.get("TransactionDate"), "valueDate") or self._extract_field(
                fields.get("ReceiptDate"), "valueDate")
            transaction_time = self._extract_field(
                fields.get("TransactionTime"), "valueString")
            receipt_number = self._extract_field(
                fields.get("ReceiptNumber"), "valueString") or self._extract_field(
                fields.get("InvoiceId"), "valueString")

            # Extract line items
            line_items = self._extract_receipt_line_items(fields)

            # Extract totals
            total_amount = self._extract_currency(fields.get("Total")) or \
                self._extract_currency(fields.get("GrandTotal")) or "0"
            total_amount = float(total_amount) if total_amount else 0.0

            subtotal = self._extract_currency(fields.get("Subtotal")) or \
                self._extract_currency(fields.get("SubTotal")) or "0"
            subtotal = float(subtotal) if subtotal else 0.0

            tax_amount = self._extract_currency(fields.get("TotalTax")) or \
                self._extract_currency(fields.get("TaxAmount")) or "0"
            tax_amount = float(tax_amount) if tax_amount else 0.0

            # Extract receipt-specific fields
            payment_method = self._extract_field(
                fields.get("PaymentMethod"), "valueString")
            tip_amount = self._extract_currency(fields.get("Tip"))
            tip_amount = float(tip_amount) if tip_amount else None

            logger.info(
                f"Extracted receipt totals - Total: {total_amount}, Subtotal: {subtotal}, Tax: {tax_amount}, Tip: {tip_amount}")

            return ReceiptData(
                merchant_name=merchant_name or "Unknown Merchant",
                merchant_address=merchant_address,
                merchant_phone=merchant_phone,
                transaction_date=transaction_date,
                transaction_time=transaction_time,
                invoice_number=receipt_number,
                line_items=line_items or [LineItem(
                    item_name="Item",
                    quantity=1,
                    unit_price=0,
                    total_price=0
                )],
                subtotal=subtotal,
                tax_amount=tax_amount,
                total_amount=total_amount,
                payment_method=payment_method,
                tip_amount=tip_amount,
                total_with_tip=total_amount + (tip_amount or 0)
            )

        except Exception as e:
            logger.error(f"Error parsing receipt result: {e}")
            raise

    def _extract_receipt_line_items(self, fields) -> list:
        """
        Extract line items from receipt.
        Receipt models use different field names than invoices:
        - Items (typical for receipts and what Azure Document Intelligence returns)
        - ReceiptItems
        - LineItems
        """
        line_items = []

        # Try different field name variations for receipts, with Items first as it's standard
        line_items_variants = ["Items", "ReceiptItems", "LineItems", "Lines"]

        items_field = None
        found_variant = None
        for variant in line_items_variants:
            items_field = fields.get(variant)
            if items_field:
                found_variant = variant
                logger.info(f"Found receipt line items in field: {variant}")
                break

        if not items_field:
            logger.warning("No line items field found in receipt")
            return []

        # Extract items from array
        if hasattr(items_field, 'value_array'):
            items_array = items_field.value_array
            if items_array:
                logger.info(
                    f"Processing {len(items_array)} items from {found_variant} field")
                for idx, item in enumerate(items_array):
                    extracted_item = self._extract_receipt_line_item(item)
                    if extracted_item:
                        line_items.append(extracted_item)
                        logger.info(
                            f"Receipt line item {idx}: {extracted_item.item_name} - Qty: {extracted_item.quantity}, Total: {extracted_item.total_price}")
                    else:
                        logger.debug(
                            f"Failed to extract receipt line item {idx}")
            else:
                logger.warning("Items field value_array is empty")
        else:
            logger.warning(
                f"Items field does not have value_array attribute. Available attributes: {dir(items_field)}")

        logger.info(
            f"Successfully extracted {len(line_items)} receipt line items")
        return line_items

    def _extract_receipt_line_item(self, item) -> Optional[LineItem]:
        """
        Extract a single receipt line item with receipts-specific field names.
        Receipts typically have simpler structure than invoices.

        Handles items with varying fields from Azure Document Intelligence.
        """
        try:
            if not hasattr(item, 'value_object'):
                logger.debug(f"Item does not have value_object attribute")
                return None

            item_fields = item.value_object

            if not item_fields:
                logger.debug(f"Item value_object is empty")
                return None

            # Extract item name/description - this is the primary field for receipt items
            description = (
                self._extract_field(item_fields.get("Name")) or
                self._extract_field(item_fields.get("Description")) or
                self._extract_field(item_fields.get("ItemName")) or
                self._extract_field(item_fields.get("ProductName")) or
                None
            )

            # Skip if no description found
            if not description:
                logger.debug(f"No description found for receipt item")
                return None

            # Extract quantity - receipts typically have simpler quantity fields
            quantity_str = (
                self._extract_field(item_fields.get("Quantity")) or
                self._extract_field(item_fields.get("Qty")) or
                "1"
            )
            try:
                quantity = float(quantity_str) if quantity_str else 1.0
            except (ValueError, TypeError):
                quantity = 1.0

            # Extract unit price or total price
            unit_price = (
                self._extract_currency(item_fields.get("Price")) or
                self._extract_currency(item_fields.get("UnitPrice")) or
                self._extract_currency(item_fields.get("Amount")) or
                "0"
            )
            try:
                unit_price = float(unit_price) if unit_price else 0.0
            except (ValueError, TypeError):
                unit_price = 0.0

            # Extract total price
            total_price = (
                self._extract_currency(item_fields.get("TotalPrice")) or
                self._extract_currency(item_fields.get("Total")) or
                str(unit_price * quantity)  # Calculate if not found
            )
            try:
                total_price = float(total_price) if total_price else 0.0
            except (ValueError, TypeError):
                total_price = unit_price * quantity

            # Extract tax if available
            tax = self._extract_currency(item_fields.get("Tax"))
            try:
                tax = float(tax) if tax else None
            except (ValueError, TypeError):
                tax = None

            logger.debug(
                f"Extracted receipt item: {description}, qty={quantity}, unit_price={unit_price}, total={total_price}")

            return LineItem(
                item_name=description.strip(),
                quantity=quantity,
                unit_price=unit_price,
                total_price=total_price,
                tax=tax
            )

        except Exception as e:
            logger.debug(f"Error extracting receipt line item: {e}")
            return None

    def _extract_single_line_item(self, item) -> Optional[LineItem]:
        """
        Extract a single line item using Azure Document Intelligence field names.
        Standard field names:
        - Description for item name
        - Quantity for line quantity  
        - UnitPrice for unit price
        - Amount for total line amount
        - Tax for tax on this line
        """
        try:
            if not hasattr(item, 'value_object'):
                return None

            item_fields = item.value_object

            # Extract description - prioritize Description
            description = (
                self._extract_field(item_fields.get("Description")) or
                self._extract_field(item_fields.get("Name")) or
                self._extract_field(item_fields.get("ItemName")) or
                self._extract_field(item_fields.get("ProductName")) or
                self._extract_field(item_fields.get("Product"))
            )

            # Skip if no valid description
            if not description:
                logger.debug("No valid description found for line item")
                return None

            # Extract quantity - prioritize Quantity
            quantity_val = self._extract_field(item_fields.get("Quantity"))
            if quantity_val:
                try:
                    quantity = float(quantity_val)
                except (ValueError, TypeError):
                    quantity = 1.0
            else:
                quantity_str = (
                    self._extract_field(item_fields.get("Qty")) or
                    self._extract_field(item_fields.get("Count")) or
                    "1"
                )
                quantity = float(quantity_str) if quantity_str else 1.0

            # Extract unit price - prioritize UnitPrice
            unit_price = self._extract_currency(item_fields.get("UnitPrice"))
            if unit_price is None:
                unit_price = (
                    self._extract_currency(item_fields.get("Price")) or
                    self._extract_currency(item_fields.get("Rate")) or 0.0
                )
            unit_price = float(unit_price) if unit_price else 0.0

            # Extract total price - prioritize Amount (standard for total line amount)
            total_price = self._extract_currency(item_fields.get("Amount"))
            if total_price is None:
                total_price = (
                    self._extract_currency(item_fields.get("TotalPrice")) or
                    self._extract_currency(item_fields.get("Total")) or
                    self._extract_currency(item_fields.get("LineTotal")) or
                    None
                )

            # Calculate if not found
            if total_price is None:
                total_price = unit_price * quantity
            total_price = float(total_price) if total_price else 0.0

            # Extract tax - prioritize Tax
            tax = self._extract_currency(item_fields.get("Tax"))
            if tax is None:
                tax = self._extract_currency(item_fields.get("TaxAmount"))
            tax = float(tax) if tax else None

            logger.debug(
                f"Extracted item: {description.strip()}, qty={quantity}, unit_price={unit_price}, total={total_price}, tax={tax}")

            return LineItem(
                item_name=description.strip(),
                quantity=quantity,
                unit_price=unit_price,
                total_price=total_price,
                tax=tax
            )

        except Exception as e:
            logger.debug(f"Error extracting single line item: {e}")
            return None

    def _extract_field(self, field, field_type: str = None) -> Optional[str]:
        """
        Extract value from a field object - prioritizes content field for simplicity.

        Args:
            field: Field object from Azure Document Intelligence
            field_type: Type of field (for reference, but not required)

        Returns:
            Extracted string value or None
        """
        if field is None:
            return None

        # Prioritize content field - it's available on all fields
        if hasattr(field, 'content') and field.content:
            return str(field.content).strip()

        # Fallback to typed fields if content is not available
        if hasattr(field, 'valueString') and field.valueString:
            return str(field.valueString).strip()
        if hasattr(field, 'valueDate') and field.valueDate:
            return str(field.valueDate).strip()
        if hasattr(field, 'valueNumber') and field.valueNumber:
            return str(field.valueNumber).strip()

        # Snake case fallback
        if hasattr(field, 'value_string') and field.value_string:
            return str(field.value_string).strip()
        if hasattr(field, 'value_date') and field.value_date:
            return str(field.value_date).strip()
        if hasattr(field, 'value_number') and field.value_number:
            return str(field.value_number).strip()

        return None

    def _extract_currency(self, field) -> Optional[float]:
        """
        Extract currency amount from a field object using content field.

        Args:
            field: Currency field object from Azure Document Intelligence

        Returns:
            Extracted float amount or None
        """
        if field is None:
            return None

        try:
            # Try structured currency first
            if hasattr(field, 'valueCurrency'):
                value_currency = field.valueCurrency
                if value_currency and hasattr(value_currency, 'amount'):
                    return value_currency.amount
            elif hasattr(field, 'value_currency'):
                value_currency = field.value_currency
                if value_currency and hasattr(value_currency, 'amount'):
                    return value_currency.amount

            # Fallback to content field - parse the numeric value
            if hasattr(field, 'content') and field.content:
                # Extract just the numeric part from content (e.g., "₹ 651.00" -> 651.00)
                match = re.search(r'[\d.]+', str(field.content))
                if match:
                    return float(match.group())
        except (ValueError, TypeError, AttributeError):
            pass

        return None

    def _extract_address(self, field) -> Optional[str]:
        """
        Extract address from a field object - uses content field when available.

        Args:
            field: Address field object from Azure Document Intelligence

        Returns:
            Formatted address string or None
        """
        if field is None:
            return None

        try:
            # If content field has the full address string, use it
            if hasattr(field, 'content') and field.content:
                return str(field.content).strip()

            # Otherwise try to build from structured address components
            if hasattr(field, 'valueAddress'):
                addr = field.valueAddress
            elif hasattr(field, 'value_address'):
                addr = field.value_address
            else:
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

    def validate_extraction(self, bill_data: Union[InvoiceData, ReceiptData]) -> dict:
        """
        Validate extracted invoice data and return confidence score.
        Lower confidence suggests using Vision model fallback.

        Returns:
            {
                "is_valid": bool,
                "confidence_score": 0-1,
                "issues": [list of problems found],
                "should_use_vision_fallback": bool
            }
        """
        issues = []
        confidence_score = 1.0

        # Check merchant/vendor name
        if not bill_data.merchant_name or bill_data.merchant_name == "Unknown Merchant":
            issues.append("Missing or invalid vendor/merchant name")
            confidence_score -= 0.15

        # Check line items
        if not bill_data.line_items or len(bill_data.line_items) == 0:
            issues.append("No invoice line items found")
            confidence_score -= 0.25
        elif all(item.item_name == "Item" for item in bill_data.line_items):
            issues.append("Line items have generic names only")
            confidence_score -= 0.20

        # Check total amount
        if bill_data.total_amount <= 0:
            issues.append("Invalid or zero total amount")
            confidence_score -= 0.20

        # Check if calculated total matches extracted total
        if bill_data.line_items:
            calculated_total = sum(
                item.total_price for item in bill_data.line_items)
            if calculated_total > 0 and abs(calculated_total - bill_data.total_amount) > calculated_total * 0.05:
                issues.append(
                    f"Line items total ({calculated_total}) doesn't match invoice total ({bill_data.total_amount})")
                confidence_score -= 0.20

        # Check for typical missing fields
        if not bill_data.transaction_date:
            issues.append("Missing invoice date")
            confidence_score -= 0.10

        if not bill_data.invoice_number:
            issues.append("Missing invoice number")
            confidence_score -= 0.08

        if not bill_data.merchant_address:
            issues.append("Missing vendor address")
            confidence_score -= 0.05

        # Determine if Vision fallback is needed
        should_use_vision = confidence_score < 0.60

        return {
            "is_valid": len(issues) == 0,
            "confidence_score": max(0, confidence_score),
            "issues": issues,
            "should_use_vision_fallback": should_use_vision
        }
