# Quick Start: Invoice & Receipt Processing

## What's New?

Your application now supports processing both **invoices** and **receipts** separately, using Azure's specialized prebuilt models for each document type.

## How to Use

### Step 1: Select Document Type

1. Open the application
2. In the **left sidebar**, look for the **"Document Type"** dropdown
3. Select either:
   - **Invoice** - for business invoices, POs, vendor bills
   - **Receipt** - for retail receipts, store transactions

### Step 2: Upload Document

1. Click **"Choose a document image"**
2. Select your invoice or receipt (JPG or PNG)
3. The system will automatically process it with the correct model

### Step 3: View Results

The extracted data will show:

- **Merchant Information** - Business/store name and contact
- **Document Details** - Number, date, and other identifiers
- **Line Items** - Individual products/services with prices
- **Totals** - Subtotal, tax, and final amount

## What Gets Extracted From Each Type?

### Invoice Processing Extracts:

✅ Vendor/Business Name  
✅ Invoice Number & Date  
✅ **Due Date** (invoice-specific)  
✅ **Customer Name & Address** (invoice-specific)  
✅ Item descriptions with quantities and unit prices  
✅ Tax details and totals  
✅ **Purchase Order Number** (if available)

### Receipt Processing Extracts:

✅ Merchant/Store Name  
✅ **Transaction Time** (receipt-specific)  
✅ Receipt/Transaction Number  
✅ Items purchased with prices  
✅ **Payment Method** details  
✅ Tax and total amount  
✅ **Tip Amount** (if provided)

## Tips for Best Results

### For Invoices:

- Make sure the invoice is clear and readable
- Include business letterhead if possible
- Document can be scanned or photographed
- All text should be clearly visible

### For Receipts:

- Receipt should be well-lit and clear
- Avoid shadows or glare
- All items and totals should be visible
- Works best with thermal/paper receipts

## Download Extracted Data

After processing, use the **"📥 Download as JSON"** button in the sidebar to save the extracted data locally.

## Troubleshooting

**Q: Dropdown doesn't show/isn't working?**
A: Refresh the page and try again. Make sure you select before uploading.

**Q: Getting wrong results for document type?**
A: Make sure you selected the correct type (invoice or receipt) before uploading.

**Q: Some fields are missing?**
A: Not all documents have all fields. Optional fields (like due date, tip) only appear if present in the document.

**Q: Poor extraction quality?**
A: Try uploading a clearer image. The system will automatically use alternative methods if confidence is low.

## Examples

### Invoice Example

- Type: **Invoice**
- Extracted: Vendor name, customer address, due date, PO number, detailed items, due date for payment

### Receipt Example

- Type: **Receipt**
- Extracted: Store name, transaction time, payment method, items, tip (if paid), total with tip

## Backend API (For Developers)

If using the API directly:

```bash
# Upload as Invoice
curl -X POST http://localhost:8000/parse-bill \
  -F "file=@myinvoice.jpg" \
  -F "document_type=invoice"

# Upload as Receipt
curl -X POST http://localhost:8000/parse-bill \
  -F "file=@myreceipt.jpg" \
  -F "document_type=receipt"
```

Both default to `invoice` if document_type not specified.

## Support

For issues or questions about field extraction, check the `INVOICE_RECEIPT_SETUP.md` file for detailed technical documentation.
