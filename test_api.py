"""
Example test cases and sample data for the Bill Parsing Assistant API
"""
import requests
import json

API_BASE_URL = "http://localhost:8000"

# Example 1: Check API Health


def test_health():
    """Check if API is running"""
    print("Testing API Health...")
    response = requests.get(f"{API_BASE_URL}/health")
    print(json.dumps(response.json(), indent=2))
    print()


# Example 2: Sample Bill Data (for query testing)
SAMPLE_BILL_DATA = {
    "merchant_name": "Whole Foods Market",
    "merchant_address": "123 Main St, San Francisco, CA 94102",
    "merchant_phone": "(415) 555-0100",
    "transaction_date": "2024-03-15",
    "transaction_time": "14:30:45",
    "invoice_number": "INV-2024-00515",
    "line_items": [
        {
            "item_name": "Organic Bananas",
            "quantity": 2.5,
            "unit_price": 0.79,
            "total_price": 1.98,
            "tax": 0.16
        },
        {
            "item_name": "Almond Milk (1L)",
            "quantity": 1.0,
            "unit_price": 4.99,
            "total_price": 4.99,
            "tax": 0.40
        },
        {
            "item_name": "Wild Salmon",
            "quantity": 1.2,
            "unit_price": 12.99,
            "total_price": 15.59,
            "tax": 1.25
        }
    ],
    "subtotal": 22.56,
    "tax_amount": 1.81,
    "total_amount": 24.37,
    "payment_method": "Credit Card"
}


# Example 3: Query Bill
def test_query_bill():
    """Test querying bill information"""
    print("Testing Bill Query...")

    payload = {
        "query": "What is the total tax amount charged?",
        "bill_data": SAMPLE_BILL_DATA
    }

    response = requests.post(
        f"{API_BASE_URL}/query-bill",
        json=payload
    )

    result = response.json()
    print(f"Query: {result['query']}")
    print(f"Answer: {result['answer']}")
    print()


# Example 4: Export Bill Data
def test_export_bill():
    """Test exporting bill data"""
    print("Testing Bill Export...")

    payload = {
        "bill_data": SAMPLE_BILL_DATA,
        "filename": "sample_bill_export"
    }

    response = requests.post(
        f"{API_BASE_URL}/export-bill",
        json=payload
    )

    result = response.json()
    print(f"Export Status: {result['success']}")
    print(f"File Path: {result['file_path']}")
    print(f"Message: {result['message']}")
    print()


# Example 5: General Chat
def test_chat():
    """Test general chat endpoint"""
    print("Testing Chat Endpoint...")

    messages = [
        {
            "role": "user",
            "content": "Hello! Can you help me understand bill data extraction?"
        }
    ]

    response = requests.post(
        f"{API_BASE_URL}/chat",
        json=messages
    )

    result = response.json()
    print(f"Response: {result['response']}")
    print()


# Example 6: Chat with History
def test_chat_with_history():
    """Test chat with conversation history"""
    print("Testing Chat with History...")

    session_id = "test_session_001"

    # First message
    print("Message 1:")
    response = requests.post(
        f"{API_BASE_URL}/chat-with-history/{session_id}",
        params={"message": "What can you help me with?"}
    )
    result = response.json()
    print(f"Response: {result['assistant_response']}")
    print()

    # Second message
    print("Message 2:")
    response = requests.post(
        f"{API_BASE_URL}/chat-with-history/{session_id}",
        params={"message": "Can you explain bill parsing?"}
    )
    result = response.json()
    print(f"Response: {result['assistant_response']}")
    print(f"History Length: {result['history_length']}")
    print()

    # Clear session
    response = requests.delete(f"{API_BASE_URL}/clear-session/{session_id}")
    print(f"Session Cleared: {response.json()['success']}")
    print()


# Example 7: Parse Bill with Image
def test_parse_bill_with_image(image_path):
    """Test parsing a bill from an image file"""
    print(f"Testing Bill Parsing from Image: {image_path}")

    try:
        with open(image_path, 'rb') as image_file:
            files = {
                'file': (image_path, image_file, 'image/jpeg')
            }

            # Try with Document Intelligence first
            response = requests.post(
                f"{API_BASE_URL}/parse-bill",
                files=files,
                params={"use_vision": False}
            )

            if response.status_code == 200:
                result = response.json()
                print(json.dumps(result['data'], indent=2))
            else:
                print(f"Error: {response.json()['detail']}")
    except FileNotFoundError:
        print(f"Image file not found: {image_path}")
    print()


# Run all tests
if __name__ == "__main__":
    print("=" * 60)
    print("Bill Parsing Assistant - API Test Examples")
    print("=" * 60)
    print()

    try:
        # Run basic tests
        test_health()
        test_chat()
        test_query_bill()
        test_export_bill()
        test_chat_with_history()

        # Uncomment to test with actual image
        # test_parse_bill_with_image("path/to/bill_image.jpg")

        print("=" * 60)
        print("✅ All tests completed successfully!")
        print("=" * 60)

    except requests.exceptions.ConnectionError:
        print("❌ Error: Cannot connect to API server")
        print("Please ensure FastAPI backend is running on http://localhost:8000")
    except Exception as e:
        print(f"❌ Error: {str(e)}")
