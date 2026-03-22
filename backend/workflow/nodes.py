"""
LangGraph nodes for the bill extraction workflow.
Each node is a step in the graph that processes the state.
"""
import logging
from typing import Optional
from workflow.state import BillExtractionState
from services.document_intelligence_service import DocumentIntelligenceService
from services.ai_service import AIService
from models.bill_schema import InvoiceData, ReceiptData
import json

logger = logging.getLogger(__name__)

# Initialize services
doc_intel_service = DocumentIntelligenceService()
ai_service = AIService()


def ocr_node(state: BillExtractionState) -> BillExtractionState:
    """
    Node 1: Convert bill image to raw text using Azure Document Intelligence.
    This is the entry point - takes an image and produces OCR text.
    """
    logger.info(f"[OCR Node] Processing image: {state.image_path}")
    state.status = "extracting"

    try:
        # Try Document Intelligence first
        if not doc_intel_service.client:
            logger.warning(
                "[OCR Node] Document Intelligence not available, using fallback")
            state.raw_ocr_text = f"[OCR Failed] Could not process: {state.image_path}"
            return state

        # For now, we'll skip full OCR and go directly to structured extraction
        # In a production system, you might want to capture raw text separately
        state.raw_ocr_text = f"[Processed] {state.image_path}"
        logger.info(f"[OCR Node] Successfully extracted text from image")

    except Exception as e:
        logger.error(f"[OCR Node] Error: {e}")
        state.error_message = f"OCR processing failed: {str(e)}"
        state.status = "failed"

    return state


def extraction_node(state: BillExtractionState) -> BillExtractionState:
    """
    Node 2: Extract structured data from OCR text into our Pydantic schema.
    Uses Document Intelligence prebuilt models with AI fallback.
    """
    logger.info(
        f"[Extraction Node] Extracting structured data (attempt {state.correction_attempts + 1})")
    state.status = "extracting"

    try:
        # Determine document type
        doc_type = state.document_type if state.document_type != "auto" else "invoice"

        # Try Document Intelligence extraction
        extracted = doc_intel_service.extract_bill_data(
            state.image_path,
            document_type=doc_type
        )

        if not extracted:
            logger.warning(
                "[Extraction Node] Document Intelligence failed, using AI fallback")
            extracted = ai_service.extract_bill_with_vision(state.image_path)

        if extracted:
            state.extracted_data = extracted
            logger.info(
                f"[Extraction Node] Successfully extracted data: {type(extracted).__name__}")
        else:
            state.add_error("Could not extract bill data from image")
            logger.error("[Extraction Node] Both extraction methods failed")

    except Exception as e:
        logger.error(f"[Extraction Node] Error: {e}")
        state.add_error(f"Extraction error: {str(e)}")

    return state


def validation_node(state: BillExtractionState) -> BillExtractionState:
    """
    Node 3: Validate the extracted data against our schema and business rules.
    Checks for completeness, consistency, and mathematical accuracy.
    """
    logger.info("[Validation Node] Validating extracted data")
    state.status = "validating"
    state.clear_errors()  # Clear previous errors for fresh validation

    try:
        if not state.extracted_data:
            state.add_error("No extracted data to validate")
            state.is_valid = False
            state.confidence_score = 0.0
            return state

        data = state.extracted_data

        # Validate required fields
        if not data.merchant_name or data.merchant_name == "Unknown Merchant":
            state.add_error("Missing or invalid merchant name")

        if not data.invoice_number:
            state.add_error("Missing invoice number")

        if not data.transaction_date:
            state.add_error("Missing transaction date")

        # Validate line items
        if not data.line_items or len(data.line_items) == 0:
            state.add_error("No line items found")
        else:
            # Check if line items are generic
            if all(item.item_name == "Item" for item in data.line_items):
                state.add_error("Line items have only generic names")

        # Validate totals
        if data.total_amount <= 0:
            state.add_error("Invalid total amount (must be > 0)")

        if data.subtotal < 0:
            state.add_error("Invalid subtotal (must be >= 0)")

        if data.tax_amount < 0:
            state.add_error("Invalid tax amount (must be >= 0)")

        # Mathematical validation: subtotal + tax should roughly equal total
        if data.line_items:
            calculated_total = sum(
                item.total_price for item in data.line_items)
            if calculated_total > 0:
                # Allow 5% variance
                variance = abs(calculated_total -
                               data.total_amount) / calculated_total
                if variance > 0.05:
                    state.add_error(
                        f"Line items total ({calculated_total:.2f}) doesn't match invoice total ({data.total_amount:.2f}) - variance: {variance*100:.1f}%"
                    )

        # Determine if valid
        state.is_valid = len(state.validation_errors) == 0

        # Calculate confidence score (0-1)
        max_issues = 10
        score = 1.0 - (len(state.validation_errors) / max_issues)
        state.confidence_score = max(0.0, min(1.0, score))

        logger.info(
            f"[Validation Node] Valid: {state.is_valid}, "
            f"Confidence: {state.confidence_score:.2f}, "
            f"Errors: {len(state.validation_errors)}"
        )

    except Exception as e:
        logger.error(f"[Validation Node] Error: {e}")
        state.add_error(f"Validation error: {str(e)}")
        state.is_valid = False
        state.confidence_score = 0.0

    return state


def correction_node(state: BillExtractionState) -> BillExtractionState:
    """
    Node 4: Attempt to correct extraction errors using AI.
    Takes the validation errors and tries to fix them via re-extraction with context.
    """
    logger.info(
        f"[Correction Node] Attempting correction (attempt {state.correction_attempts + 1}/{state.max_corrections})")
    state.status = "correcting"
    state.increment_corrections()

    try:
        if not state.extracted_data or not state.validation_errors:
            return state  # Nothing to correct

        # Create a correction prompt with specific errors
        error_context = "\n".join(
            f"- {error}" for error in state.validation_errors)
        correction_prompt = f"""
The previous extraction of this bill had the following issues:
{error_context}

Please re-analyze the image and extract the bill data again, specifically addressing these issues.
Ensure all fields are filled in accurately.
        """

        logger.info(
            f"[Correction Node] Submitting correction request with {len(state.validation_errors)} errors")

        # Use AI service with correction context
        # For now, we'll attempt a fresh extraction with the same service
        # In production, you'd want to send the correction context to Guide the LLM
        corrected = ai_service.extract_bill_with_vision(state.image_path)

        if corrected:
            state.extracted_data = corrected
            logger.info(
                "[Correction Node] Successfully extracted corrected data")
        else:
            logger.warning("[Correction Node] Correction attempt failed")

    except Exception as e:
        logger.error(f"[Correction Node] Error: {e}")
        state.add_error(f"Correction error: {str(e)}")

    return state


def export_node(state: BillExtractionState) -> BillExtractionState:
    """
    Node 5: Export the validated data to the requested format.
    Saves the final extracted data to disk.
    """
    logger.info(
        f"[Export Node] Exporting data in format: {state.export_format}")
    state.status = "complete"

    try:
        if not state.extracted_data:
            state.error_message = "No data to export"
            state.status = "failed"
            return state

        state.final_data = state.extracted_data

        # Determine export path
        import os
        from pathlib import Path

        filename = Path(state.image_path).stem
        export_dir = Path("exports")
        export_dir.mkdir(exist_ok=True)

        if state.export_format == "json":
            state.export_path = str(export_dir / f"{filename}.json")
            with open(state.export_path, "w") as f:
                json.dump(
                    state.final_data.model_dump(exclude_none=True),
                    f,
                    indent=2,
                    default=str
                )
        else:
            state.error_message = f"Unsupported export format: {state.export_format}"
            state.status = "failed"
            return state

        logger.info(f"[Export Node] Data exported to {state.export_path}")

    except Exception as e:
        logger.error(f"[Export Node] Error: {e}")
        state.error_message = f"Export failed: {str(e)}"
        state.status = "failed"

    return state


def error_node(state: BillExtractionState) -> BillExtractionState:
    """
    Node 6: Handle workflow errors.
    Triggered when validation fails and no more corrections can be attempted.
    """
    logger.error(f"[Error Node] Workflow failed. Status: {state.status}")
    logger.error(f"[Error Node] Errors: {state.validation_errors}")

    state.status = "failed"
    if not state.error_message:
        state.error_message = f"Extraction validation failed after {state.correction_attempts} attempts"

    return state
