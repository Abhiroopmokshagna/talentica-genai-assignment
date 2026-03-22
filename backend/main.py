"""
Main FastAPI application for the bill parsing assistant
"""
import logging
import tempfile
import os
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from config import MAX_FILE_SIZE, UPLOADS_DIRECTORY, JSON_EXPORT_DIRECTORY
from utils.file_utils import (
    save_uploaded_file,
    export_bill_to_json,
    get_file_size,
    is_valid_image_type,
    cleanup_temp_file
)
from models.bill_schema import BillData, BillQueryRequest, ChatMessage, ExportRequest, ChatRequest
from services.ai_service import AIService
from services.document_intelligence_service import DocumentIntelligenceService
from workflow.graph import run_extraction_workflow_sync
from workflow.state import BillExtractionRequest, BillExtractionResponse

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Bill Parsing Assistant",
    description="AI-powered assistant for bill parsing and analysis",
    version="1.0.0"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize services
doc_intelligence_service = DocumentIntelligenceService()
ai_service = AIService()

# Store conversation history (in production, use a database)
conversation_history = {}


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "name": "Bill Parsing Assistant",
        "version": "1.0.0",
        "endpoints": {
            "parse_bill": "/parse-bill",
            "parse_bill_workflow": "/parse-bill-workflow",
            "query_bill": "/query-bill",
            "export_bill": "/export-bill",
            "chat": "/chat",
            "health": "/health"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "services": {
            "document_intelligence": doc_intelligence_service.client is not None,
            "ai_service": ai_service.client is not None
        }
    }


@app.post("/parse-bill-workflow")
async def parse_bill_workflow(file: UploadFile = File(...), document_type: str = "auto", export_format: str = "json"):
    """
    Parse bill using LangGraph workflow with self-correction.

    This endpoint uses a multi-step workflow:
    1. Extraction: Extract data from image
    2. Validation: Validate extracted data
    3. Correction: Self-correct any errors found
    4. Export: Save validated data

    Args:
        file: Invoice/Receipt image file (JPEG, PNG, WEBP)
        document_type: Type of document ("invoice", "receipt", or "auto")
        export_format: Export format ("json")

    Returns:
        BillExtractionResponse with result and metadata
    """
    temp_file_path = None

    try:
        # Validate file type
        if file.content_type not in ["image/jpeg", "image/png", "image/jpg", "image/webp"]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Supported: JPEG, PNG, WEBP. Got: {file.content_type}"
            )

        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp_file:
            temp_file_path = temp_file.name
            contents = await file.read()

            if len(contents) > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=413,
                    detail=f"File exceeds {MAX_FILE_SIZE/(1024*1024):.1f}MB limit"
                )

            temp_file.write(contents)

        logger.info(f"[API] Starting LangGraph workflow for: {file.filename}")

        # Run the LangGraph workflow
        result_state = run_extraction_workflow_sync(
            image_path=temp_file_path,
            document_type=document_type,
            export_format=export_format
        )

        # Build response
        response = BillExtractionResponse(
            success=result_state.status == "complete",
            status=result_state.status,
            errors=result_state.validation_errors,
            confidence_score=result_state.confidence_score,
            correction_attempts=result_state.correction_attempts
        )

        if result_state.final_data:
            response.data = result_state.final_data.model_dump(
                exclude_none=True)

        logger.info(f"[API] Workflow completed: {response.status}")
        return response

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"[API] Error in workflow: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if temp_file_path:
            cleanup_temp_file(temp_file_path)


@app.post("/parse-bill")
async def parse_bill(file: UploadFile = File(...), use_vision: bool = False, document_type: str = "invoice"):
    """
    Parse an invoice or receipt image and extract structured information.

    Args:
        file: Invoice/Receipt image file (JPEG, PNG, WEBP)
        use_vision: Use GPT-4o for extraction (True) or Document Intelligence (False)
        document_type: Type of document to process - "invoice" or "receipt"

    Returns:
        Extracted document data in JSON format
    """
    temp_file_path = None

    try:
        # Validate file type
        if file.content_type not in ["image/jpeg", "image/png", "image/jpg", "image/webp"]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid file type. Supported types: JPEG, PNG, WEBP. Got: {file.content_type}"
            )

        # Validate document type
        if document_type.lower() not in ["invoice", "receipt"]:
            raise HTTPException(
                status_code=400,
                detail=f"Invalid document type. Supported types: 'invoice', 'receipt'. Got: {document_type}"
            )

        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=".jpg") as temp_file:
            temp_file_path = temp_file.name
            contents = await file.read()

            # Check file size
            if len(contents) > MAX_FILE_SIZE:
                raise HTTPException(
                    status_code=413,
                    detail=f"File size exceeds maximum allowed size of {MAX_FILE_SIZE/(1024*1024):.1f}MB"
                )

            temp_file.write(contents)

        # Extract document data
        logger.info(
            f"Processing {document_type} image using {'GPT-4o' if use_vision else 'Document Intelligence'}")

        if use_vision or doc_intelligence_service.client is None:
            # Use GPT-4o
            bill_data = ai_service.extract_bill_with_vision(temp_file_path)
            if bill_data:
                bill_data.document_type = document_type.lower()
        else:
            # Use Document Intelligence with specified document type
            bill_data = doc_intelligence_service.extract_bill_data(
                temp_file_path, document_type=document_type)

            # Validate extraction quality
            if bill_data:
                validation = doc_intelligence_service.validate_extraction(
                    bill_data)
                logger.info(
                    f"Extraction validation - Confidence: {validation['confidence_score']:.2f}, Issues: {validation['issues']}")

                # Fallback to Vision if confidence is too low
                if validation['should_use_vision_fallback']:
                    logger.info(
                        f"Document Intelligence confidence too low ({validation['confidence_score']:.2f}), falling back to GPT-4o")
                    bill_data = ai_service.extract_bill_with_vision(
                        temp_file_path)
                    if bill_data:
                        bill_data.document_type = document_type.lower()

            # Fallback to GPT-4o if Document Intelligence returns None
            if not bill_data:
                logger.info(
                    "Document Intelligence extraction failed, falling back to GPT-4o")
                bill_data = ai_service.extract_bill_with_vision(temp_file_path)
                if bill_data:
                    bill_data.document_type = document_type.lower()

        if not bill_data:
            raise HTTPException(
                status_code=500,
                detail=f"Failed to extract {document_type} data from image"
            )

        return {
            "success": True,
            "data": bill_data.dict(),
            "message": f"{document_type.capitalize()} parsed successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error parsing bill: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        # Cleanup temporary file
        if temp_file_path:
            cleanup_temp_file(temp_file_path)


@app.post("/query-bill")
async def query_bill(request: BillQueryRequest):
    """
    Answer user queries based on extracted bill information.

    Args:
        request: Query request with bill data and question

    Returns:
        Answer to the query
    """
    try:
        answer = ai_service.answer_bill_query(request.query, request.bill_data)
        return {
            "success": True,
            "query": request.query,
            "answer": answer
        }
    except Exception as e:
        logger.error(f"Error querying bill: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/export-bill")
async def export_bill(request: ExportRequest):
    """
    Export bill data to JSON file.

    Args:
        request: Export request with bill data

    Returns:
        File download response or file path
    """
    try:
        filepath = export_bill_to_json(
            request.bill_data,
            filename=request.filename,
            export_dir=JSON_EXPORT_DIRECTORY
        )

        return {
            "success": True,
            "file_path": filepath,
            "message": "Bill exported successfully"
        }
    except Exception as e:
        logger.error(f"Error exporting bill: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat")
async def chat(messages: list):
    """
    General chat endpoint for conversational interactions.

    Args:
        messages: List of message dictionaries with 'role' and 'content'

    Returns:
        Assistant's response
    """
    try:
        if not isinstance(messages, list) or len(messages) == 0:
            raise HTTPException(
                status_code=400, detail="Messages must be a non-empty list")

        # Ensure all messages have required fields
        for msg in messages:
            if 'role' not in msg or 'content' not in msg:
                raise HTTPException(
                    status_code=400,
                    detail="Each message must have 'role' and 'content' fields"
                )

        response = ai_service.chat(messages)

        return {
            "success": True,
            "response": response
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in chat: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/chat-with-history/{session_id}")
async def chat_with_history(session_id: str, chat_request: ChatRequest):
    """
    Chat with conversation history maintained per session.

    Args:
        session_id: Unique session identifier
        chat_request: ChatRequest object with message and optional bill_context

    Returns:
        Assistant's response
    """
    try:
        message = chat_request.message
        bill_context = chat_request.bill_context

        if not message:
            raise HTTPException(status_code=400, detail="Message is required")

        # Initialize session history if not exists
        if session_id not in conversation_history:
            conversation_history[session_id] = []

        # Build messages: start with system message containing full bill context
        messages_to_send = []
        if bill_context:
            import json as _json
            full_context = _json.dumps(bill_context, indent=2)
            messages_to_send.append({
                "role": "system",
                "content": (
                    "You are a helpful assistant that answers questions about invoices and receipts. "
                    "Answer based only on the provided bill data. If asked about shipping, billing, "
                    "customer, or vendor details, look carefully in the bill data below. "
                    "When formatting responses: use plain bullet points (- ) for lists, never use bold or italic text, "
                    "never mix formatting styles. Keep all responses clean and consistent.\n\n"
                    f"Bill Data:\n{full_context}"
                )
            })

        # Add user message to session history
        conversation_history[session_id].append({
            "role": "user",
            "content": message
        })

        # Append the session conversation history (user/assistant turns only)
        messages_to_send.extend(conversation_history[session_id])

        # Get AI response
        response = ai_service.chat(messages_to_send)

        # Add assistant response to history
        conversation_history[session_id].append({
            "role": "assistant",
            "content": response
        })

        return {
            "success": True,
            "session_id": session_id,
            "response": response,
            "history_length": len(conversation_history[session_id])
        }
    except Exception as e:
        logger.error(f"Error in chat with history: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.delete("/clear-session/{session_id}")
async def clear_session(session_id: str):
    """Clear conversation history for a session"""
    if session_id in conversation_history:
        del conversation_history[session_id]
        return {"success": True, "message": f"Session {session_id} cleared"}
    return {"success": False, "message": f"Session {session_id} not found"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
