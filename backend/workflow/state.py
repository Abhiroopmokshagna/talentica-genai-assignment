"""
LangGraph State definitions for the bill extraction workflow.
Defines the structure that flows through all nodes in the graph.
"""
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from pydantic import BaseModel
from models.bill_schema import InvoiceData, ReceiptData, BillData

# Using dataclass for LangGraph state (simpler than TypedDict)


@dataclass
class BillExtractionState:
    """
    State that flows through the LangGraph workflow.
    Tracks the bill extraction process from raw text to validated JSON.
    """
    # Input
    image_path: str  # Path to the bill image
    document_type: str = "auto"  # "invoice", "receipt", or "auto"

    # Processing
    raw_ocr_text: Optional[str] = None  # Raw text from OCR
    extracted_data: Optional[BillData] = None  # Extracted structured data

    # Validation
    validation_errors: List[str] = field(
        default_factory=list)  # List of validation issues
    is_valid: bool = False  # Overall validation status
    confidence_score: float = 0.0  # Confidence in extraction (0-1)

    # Correction attempts
    correction_attempts: int = 0  # Number of self-correction loops
    max_corrections: int = 3  # Maximum correction attempts before failing

    # Output
    final_data: Optional[BillData] = None  # Final validated data
    export_format: str = "json"  # Export format (json, csv, etc)
    export_path: Optional[str] = None  # Path where data was exported

    # Status
    status: str = "pending"  # pending, extracting, validating, correcting, complete, failed
    error_message: Optional[str] = None  # Error message if workflow fails

    def add_error(self, error: str):
        """Add a validation error"""
        if error not in self.validation_errors:
            self.validation_errors.append(error)

    def clear_errors(self):
        """Clear validation errors (for retry)"""
        self.validation_errors = []

    def increment_corrections(self):
        """Increment correction attempt counter"""
        self.correction_attempts += 1

    def should_retry(self) -> bool:
        """Check if we should attempt another correction loop"""
        return self.correction_attempts < self.max_corrections


# Optional: Pydantic model for API request/response
class BillExtractionRequest(BaseModel):
    """API request to extract bill data"""
    image_path: str
    document_type: str = "auto"
    export_format: str = "json"


class BillExtractionResponse(BaseModel):
    """API response with extraction result"""
    success: bool
    status: str
    data: Optional[Dict[str, Any]] = None
    errors: List[str] = []
    confidence_score: float = 0.0
    correction_attempts: int = 0
