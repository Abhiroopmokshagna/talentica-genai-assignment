# Invoice and Receipt Processing Setup

## Overview

The application now supports processing both invoices and receipts using Azure Document Intelligence's specialized prebuilt models. Users can select the document type via a dropdown menu in the frontend, and the backend will use the appropriate model for extraction.

## Changes Made

### 1. Frontend (frontend/app.py)

**Added Document Type Selection:**

- New dropdown menu in the sidebar labeled "Document Type" with options:
  - Invoice (default)
  - Receipt
- Updated header from "Upload Invoice" to "Document Upload"
- Dropdown selection is stored in `st.session_state.document_type`

**Updated Functions:**

- `process_bill()` now accepts `document_type` parameter and passes it to the backend via query parameter

**Updated UI Labels:**

- Processing messages now show the selected document type
- Current document display shows "Current Invoice" or "Current Receipt" based on selection

### 2. Backend Schema (backend/models/bill_schema.py)

**Enhanced BillData Model:**

- Added `document_type: str` field (enum-like: "invoice" or "receipt")
- Added receipt-specific fields:
  - `tip_amount: Optional[float]` - Tip amount for receipts
  - `total_with_tip: Optional[float]` - Total including tip
- Added invoice-specific fields:
  - `due_date: Optional[str]` - Due date for invoice
  - `customer_name: Optional[str]` - Customer/Bill-to name
  - `customer_address: Optional[str]` - Customer address
  - `po_number: Optional[str]` - Purchase order number
  - `vat_id: Optional[str]` - VAT/GST ID

### 3. Document Intelligence Service (backend/services/document_intelligence_service.py)

**New/Updated Methods:**

1. **extract_bill_data(image_path, document_type="invoice")**

   - Now accepts `document_type` parameter
   - Selects appropriate Azure model:
     - `prebuilt-receipt` for receipts
     - `prebuilt-invoice` for invoices
   - Routes to appropriate parsing method

2. **\_parse_receipt_result(result) - NEW**

   - Extracts receipt-specific fields
   - Handles receipt field names and structure
   - Extracts items, totals, tax, tip, payment method

3. **\_extract_receipt_line_items(fields) - NEW**

   - Specifically handles receipt line item extraction
   - Tries multiple field name variants for receipts

4. **\_extract_receipt_line_item(item) - NEW**
   - Extracts individual receipt line items
   - Handles receipt-specific item field names

### 4. Main API (backend/main.py)

**Updated /parse-bill Endpoint:**

- New query parameter: `document_type` (default: "invoice")
- Validates document_type values ("invoice" or "receipt")
- Passes document_type to extraction service
- Sets document_type on all extraction fallbacks (Vision)
- Updated response messages to include document type

**Error Handling:**

- Returns 400 error for invalid document_type values
- Descriptive error messages indicating valid options

## Azure Document Intelligence Models

### Invoice Model (prebuilt-invoice)

**Extracted Fields:**

- Vendor/Merchant Name & Address
- Invoice ID/Number
- Invoice Date
- Due Date
- Customer Information (Name, Address)
- Line Items (Description, Quantity, Unit Price, Amount)
- Subtotal, Tax, Total
- Payment Terms, PO Number
- VAT ID

**Best For:**

- Business invoices
- Purchase orders
- Detailed line-item bills
- Vendor invoices with customer addresses

### Receipt Model (prebuilt-receipt)

**Extracted Fields:**

- Merchant Name, Address, Phone
- Transaction Date & Time
- Receipt Number
- Items (Name, Quantity, Price)
- Subtotal, Tax, Total
- Tip (optional)
- Payment Method
- Simpler structure than invoices

**Best For:**

- Retail receipts
- Point-of-sale receipts
- Restaurant/café receipts
- Store transaction receipts

## Usage

### Frontend Usage

1. Open the application
2. In the sidebar, select document type from dropdown:
   - Choose **"Invoice"** for business invoices and purchase orders
   - Choose **"Receipt"** for retail/transaction receipts
3. Upload the document image (JPG/PNG)
4. The backend will process using the selected model
5. View extracted data in the main area

### Backend API Usage

```bash
# Process an invoice
curl -X POST http://localhost:8000/parse-bill \
  -F "file=@invoice.jpg" \
  -F "document_type=invoice"

# Process a receipt
curl -X POST http://localhost:8000/parse-bill \
  -F "file=@receipt.jpg" \
  -F "document_type=receipt"
```

## Field Extraction by Document Type

### Invoice-Specific Fields Extracted

- Customer Name
- Customer Address
- Due Date
- PO Number
- VAT ID
- Vendor Address (Full)

### Receipt-Specific Fields Extracted

- Transaction Time
- Tip Amount
- Total with Tip
- Payment Method (emphasized)
- Simpler line item structure

### Common Fields (Both Types)

- Merchant/Vendor Name
- Transaction/Invoice Date
- Line Items (Items, Quantity, Price, Total)
- Subtotal
- Tax Amount
- Total Amount
- Payment Method

## Response Format

### Success Response

```json
{
  "success": true,
  "data": {
    "document_type": "invoice",
    "merchant_name": "ABC Corporation",
    "invoice_number": "INV-2024-001",
    "transaction_date": "2024-03-21",
    "due_date": "2024-04-21",
    "customer_name": "John Doe",
    "line_items": [
      {
        "item_name": "Service A",
        "quantity": 1,
        "unit_price": 1000,
        "total_price": 1000,
        "tax": null
      }
    ],
    "subtotal": 1000,
    "tax_amount": 180,
    "total_amount": 1180,
    ...other fields
  },
  "message": "Invoice parsed successfully"
}
```

## Testing Recommendations

### Test Cases

1. **Invoice Processing:**

   - Upload a business invoice with the "Invoice" type selected
   - Verify vendor/merchant details are extracted
   - Check that customer address and due date are captured
   - Validate line items with full details

2. **Receipt Processing:**

   - Upload a retail/store receipt with "Receipt" type selected
   - Verify merchant details are correct
   - Check that items and prices are extracted
   - Validate tip amount is captured (if present)
   - Check payment method is identified

3. **Type Mismatch Testing:**

   - Upload an invoice with "Receipt" type selected
   - Upload a receipt with "Invoice" type selected
   - Observe how each model handles mismatched documents
   - Note extraction confidence differences

4. **Fallback Testing:**
   - If extraction confidence is low, verify fallback to GPT-4o
   - Check that document_type is preserved in fallback

## Deployment Notes

### Environment Variables (Already Set)

- `DOCUMENT_INTELLIGENCE_ENDPOINT` - Azure endpoint
- `DOCUMENT_INTELLIGENCE_KEY` - Azure API key
- Both models are available in same Azure resource

### No Additional Configuration Required

- Models are queried automatically based on selection
- Same authentication works for both models
- No pricing difference between model types

## Troubleshooting

### Issue: Wrong model being used

- **Check:** Frontend dropdown value matches document type
- **Check:** Backend logs show correct model_id being called
- **Solution:** Clear browser cache and reload

### Issue: Fields not being extracted

- **Check:** Document is appropriate for selected type
- **Check:** Image quality and readability
- **Fallback:** System will automatically use GPT-4o if confidence low

### Issue: Tip/Due Date not extracted

- **Note:** Optional fields only appear if present in document
- **Tip:** Only for receipts with tip sections
- **Due Date:** Only for invoices with due date field

## Future Enhancements

- Support for additional document types (e-invoices, order confirmations)
- Custom field mapping configuration
- Batch processing multiple documents
- Document classification (auto-detect type)
- Multi-language support for receipt/invoice names
