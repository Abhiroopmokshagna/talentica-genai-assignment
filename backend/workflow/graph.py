"""
LangGraph workflow definition for bill extraction.
Defines the graph structure, nodes, and conditional routing.
"""
import logging
from langgraph.graph import StateGraph, END
from workflow.state import BillExtractionState
from workflow.nodes import (
    ocr_node,
    extraction_node,
    validation_node,
    correction_node,
    export_node,
    error_node
)

logger = logging.getLogger(__name__)


def should_correct(state: BillExtractionState) -> str:
    """
    Conditional edge: Determine if we should attempt correction or fail.
    Returns: "correct" to retry, "error" to fail, "export" if valid
    """
    if state.is_valid:
        logger.info("[Router] Validation passed, proceeding to export")
        return "export"

    if state.should_retry():
        logger.info(
            f"[Router] Validation failed, attempting correction ({state.correction_attempts}/{state.max_corrections})")
        return "correct"

    logger.info(
        "[Router] Validation failed and max corrections reached, routing to error handler")
    return "error"


def build_graph():
    """
    Build the LangGraph workflow for bill extraction.

    Flow:
        Start → OCR → Extraction → Validation → (Router)
                                                    ├→ Export → End (if valid)
                                                    ├→ Correction → Validation (if can retry)
                                                    └→ Error → End (if max retries reached)
    """

    # Create the state graph
    workflow = StateGraph(BillExtractionState)

    # Add nodes to the graph
    workflow.add_node("ocr", ocr_node)
    workflow.add_node("extraction", extraction_node)
    workflow.add_node("validation", validation_node)
    workflow.add_node("correction", correction_node)
    workflow.add_node("export", export_node)
    workflow.add_node("error", error_node)

    # Define the workflow edges
    # Entry point
    workflow.set_entry_point("ocr")

    # Main flow: OCR → Extraction → Validation
    workflow.add_edge("ocr", "extraction")
    workflow.add_edge("extraction", "validation")

    # Conditional routing from validation
    workflow.add_conditional_edges(
        "validation",
        should_correct,
        {
            "export": "export",
            "correct": "correction",
            "error": "error"
        }
    )

    # Correction loop: Correction → Validation
    workflow.add_edge("correction", "validation")

    # Exit points
    workflow.add_edge("export", END)
    workflow.add_edge("error", END)

    # Compile the graph
    app = workflow.compile()

    logger.info("LangGraph workflow compiled successfully")
    return app


# Create a singleton instance of the compiled graph
bill_extraction_graph = None


def get_graph():
    """Get or create the compiled LangGraph workflow"""
    global bill_extraction_graph
    if bill_extraction_graph is None:
        bill_extraction_graph = build_graph()
    return bill_extraction_graph


async def run_extraction_workflow(image_path: str, document_type: str = "auto", export_format: str = "json"):
    """
    Run the complete bill extraction workflow.

    Args:
        image_path: Path to the bill image
        document_type: Type of document ("invoice", "receipt", or "auto")
        export_format: Format to export data in ("json", etc)

    Returns:
        BillExtractionState: Final state of the workflow
    """
    logger.info(f"[Workflow] Starting bill extraction for: {image_path}")

    # Initialize state
    initial_state = BillExtractionState(
        image_path=image_path,
        document_type=document_type,
        export_format=export_format
    )

    # Get the compiled graph
    graph = get_graph()

    # Run the workflow
    try:
        # For async execution - LangGraph ainvoke returns a dict
        final_state_dict = await graph.ainvoke(initial_state)

        # Reconstruct BillExtractionState from dict
        if isinstance(final_state_dict, dict):
            final_state = BillExtractionState(**final_state_dict)
        else:
            final_state = final_state_dict

    except Exception as e:
        logger.error(f"[Workflow] Error during execution: {e}")
        initial_state.status = "failed"
        initial_state.error_message = str(e)
        return initial_state

    logger.info(f"[Workflow] Completed with status: {final_state.status}")
    return final_state


def run_extraction_workflow_sync(image_path: str, document_type: str = "auto", export_format: str = "json"):
    """
    Synchronous version of the bill extraction workflow.
    Use this for blocking operations.
    """
    logger.info(f"[Workflow] Starting bill extraction for: {image_path}")

    # Initialize state
    initial_state = BillExtractionState(
        image_path=image_path,
        document_type=document_type,
        export_format=export_format
    )

    # Get the compiled graph
    graph = get_graph()

    # Run the workflow synchronously
    try:
        # LangGraph invoke returns a dict, convert back to BillExtractionState
        final_state_dict = graph.invoke(initial_state)

        # Reconstruct BillExtractionState from dict
        if isinstance(final_state_dict, dict):
            final_state = BillExtractionState(**final_state_dict)
        else:
            final_state = final_state_dict

    except Exception as e:
        logger.error(f"[Workflow] Error during execution: {e}")
        initial_state.status = "failed"
        initial_state.error_message = str(e)
        return initial_state

    logger.info(f"[Workflow] Completed with status: {final_state.status}")
    return final_state
