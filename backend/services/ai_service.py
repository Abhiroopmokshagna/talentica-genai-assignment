"""
Service for Azure OpenAI and AI Foundry operations
"""
import base64
import json
import logging
from typing import Optional, List
from openai import AzureOpenAI
from config import (
    AZURE_OPENAI_ENDPOINT,
    AZURE_OPENAI_KEY,
    AZURE_OPENAI_DEPLOYMENT,
    AZURE_OPENAI_API_VERSION,
)
from models.bill_schema import BillData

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
        Extract bill information from image using GPT-4 Vision and structured output.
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
Analyze this bill/receipt image and extract all information into a structured format.
Please extract:
1. Merchant/Store name and details (address, phone)
2. Transaction date and time
3. Invoice/Receipt number
4. Each line item with: name, quantity, unit price, total price, tax
5. Subtotal, tax amount, and total amount
6. Payment method used

Provide accurate extraction with near 100% accuracy. Be precise with numbers and dates.
Extract all visible information from the bill.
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
            return bill_data

        except Exception as e:
            logger.error(f"Error extracting bill with GPT-4 Vision: {e}")
            return None

    def answer_bill_query(self, query: str, bill_data: BillData) -> str:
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
            # Prepare bill context
            bill_context = json.dumps({
                "merchant": bill_data.merchant_name,
                "date": bill_data.transaction_date,
                "items": [
                    {
                        "name": item.item_name,
                        "qty": item.quantity,
                        "price": item.unit_price,
                        "total": item.total_price,
                        "tax": item.tax
                    }
                    for item in bill_data.line_items
                ],
                "subtotal": bill_data.subtotal,
                "tax": bill_data.tax_amount,
                "total": bill_data.total_amount,
                "payment": bill_data.payment_method
            }, indent=2)

            response = self.client.chat.completions.create(
                model=self.deployment,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a helpful assistant that answers questions about bills and receipts. Answer based only on the provided bill data."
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

    def _parse_ai_response(self, response_text: str) -> Optional[BillData]:
        """
        Parse AI response and extract bill data.
        Attempts to find JSON in the response first, then parse as text.

        Args:
            response_text: Response from AI model

        Returns:
            BillData object or None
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

            # Transform to BillData if needed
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
            "merchant_name": "Unknown",
            "line_items": [],
            "subtotal": 0.0,
            "tax_amount": 0.0,
            "total_amount": 0.0
        }

    def _dict_to_bill_data(self, data: dict) -> BillData:
        """Convert dictionary to BillData object"""
        from ..models.bill_schema import LineItem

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

        return BillData(
            merchant_name=data.get("merchant_name", "Unknown"),
            merchant_address=data.get("merchant_address"),
            merchant_phone=data.get("merchant_phone"),
            transaction_date=data.get("transaction_date"),
            transaction_time=data.get("transaction_time"),
            invoice_number=data.get("invoice_number"),
            line_items=line_items or [LineItem(
                item_name="Item",
                quantity=1,
                unit_price=0,
                total_price=0
            )],
            subtotal=float(data.get("subtotal", 0)),
            tax_amount=float(data.get("tax_amount", 0)),
            total_amount=float(data.get("total_amount", 0)),
            payment_method=data.get("payment_method")
        )
