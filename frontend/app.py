"""
Streamlit frontend for the bill parsing assistant - Simple chat interface
"""
import streamlit as st
import requests
import os
import json
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="Bill Assistant",
    page_icon="💬",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for scrollable chat
st.markdown("""
<style>
    /* Chat messages container */
    .chat-messages {
        height: 600px;
        overflow-y: auto;
        padding: 20px;
        border: 1px solid #e0e0e0;
        border-radius: 8px;
        background-color: #fafafa;
        margin-bottom: 20px;
    }

    /* Streamlit chat message styling */
    .stChatMessage {
        margin-bottom: 12px;
    }
</style>
""", unsafe_allow_html=True)

API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []
if "bill_data" not in st.session_state:
    st.session_state.bill_data = None
if "session_id" not in st.session_state:
    st.session_state.session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
if "processed_file" not in st.session_state:
    st.session_state.processed_file = None
if "uploader_key" not in st.session_state:
    st.session_state.uploader_key = 0
if "is_processing" not in st.session_state:
    st.session_state.is_processing = False
if "current_file" not in st.session_state:
    st.session_state.current_file = None
if "document_type" not in st.session_state:
    st.session_state.document_type = "invoice"
if "previous_document_type" not in st.session_state:
    st.session_state.previous_document_type = "invoice"


def on_document_type_change():
    """Callback to clear state when document type changes"""
    if st.session_state.document_type != st.session_state.previous_document_type:
        # Clear all document-related state
        st.session_state.bill_data = None
        st.session_state.chat_history = []
        st.session_state.processed_file = None
        st.session_state.uploader_key += 1
        st.session_state.current_file = None
        st.session_state.is_processing = False
        st.session_state.session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

        # Update previous document type
        st.session_state.previous_document_type = st.session_state.document_type


def check_api_health():
    """Check if API is available"""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except Exception:
        return False


def process_bill(uploaded_file, document_type="invoice"):
    """Process bill upload using LangGraph workflow"""
    try:
        files = {"file": (uploaded_file.name, uploaded_file,
                          uploaded_file.type)}
        response = requests.post(
            f"{API_BASE_URL}/parse-bill-workflow",
            files=files,
            params={"document_type": document_type, "export_format": "json"},
            timeout=60
        )

        if response.status_code == 200:
            return response.json()
        return None
    except Exception:
        return None


def send_chat_message(message):
    """Send message to backend"""
    try:
        payload = {
            "message": message,
            "bill_context": st.session_state.bill_data
        }

        response = requests.post(
            f"{API_BASE_URL}/chat-with-history/{st.session_state.session_id}",
            json=payload,
            timeout=30
        )

        if response.status_code == 200:
            return response.json().get("response", "No response")
        return "Error communicating with server"
    except Exception as e:
        return f"Error: {str(e)}"


def download_bill_json():
    """Download bill data as JSON"""
    try:
        import json

        if not st.session_state.bill_data:
            return None

        # Prepare the data for download
        bill_json = json.dumps(
            st.session_state.bill_data, indent=2, default=str)
        return bill_json
    except Exception as e:
        st.error(f"Error preparing download: {e}")
        return None


def main():
    # Sidebar
    with st.sidebar:
        st.header("Document Upload")

        # Document type selector
        document_type = st.selectbox(
            "Document Type",
            ["invoice", "receipt"],
            index=0 if st.session_state.document_type == "invoice" else 1,
            format_func=lambda x: x.capitalize(),
            on_change=on_document_type_change,
            key="doc_type_selector"
        )
        st.session_state.document_type = document_type

        uploaded_file = st.file_uploader(
            "Choose a document image",
            type=["jpg", "jpeg", "png"],
            label_visibility="collapsed",
            key=f"file_upload_{st.session_state.uploader_key}",
            accept_multiple_files=False
        )

        if st.session_state.bill_data:
            st.divider()
            doc_type_label = st.session_state.document_type.capitalize()
            st.subheader(f"Current {doc_type_label}")
            st.caption(st.session_state.bill_data.get("merchant_name", "N/A"))

            # Download button
            bill_json = download_bill_json()
            if bill_json:
                st.download_button(
                    label="📥 Download as JSON",
                    data=bill_json,
                    file_name=f"bill_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                    mime="application/json",
                    use_container_width=True
                )

        st.divider()
        if st.button("Clear", use_container_width=True, help="Clear invoice and chat history"):
            st.session_state.bill_data = None
            st.session_state.chat_history = []
            st.session_state.processed_file = None
            st.session_state.uploader_key += 1
            st.session_state.session_id = f"session_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            st.rerun()

    # Main content
    st.title("💬 Bill Assistant")

    # Handle file upload - check if new file was selected
    if uploaded_file is not None and st.session_state.processed_file != uploaded_file.name:
        # Set processing flag and store file, but DON'T rerun yet
        st.session_state.is_processing = True
        st.session_state.current_file = uploaded_file

    # Process the file if we're in processing state and haven't marked it as processed yet
    if st.session_state.is_processing and hasattr(st.session_state, 'current_file') and st.session_state.processed_file != st.session_state.current_file.name:
        doc_type_label = st.session_state.document_type.capitalize()
        with st.spinner(f"🔄 Processing {doc_type_label}..."):
            result = process_bill(
                st.session_state.current_file, st.session_state.document_type)

            if result and result.get("success"):
                # Store both extracted data and workflow metadata
                bill_with_metadata = result.get("data", {})
                bill_with_metadata["confidence_score"] = result.get(
                    "confidence_score")
                bill_with_metadata["correction_attempts"] = result.get(
                    "correction_attempts", 0)
                bill_with_metadata["status"] = result.get("status", "complete")
                bill_with_metadata["errors"] = result.get("errors", [])

                st.session_state.bill_data = bill_with_metadata
                st.session_state.processed_file = st.session_state.current_file.name
                st.success(f"✅ {doc_type_label} processed successfully!")
            else:
                error_msg = result.get(
                    "errors", ["Unknown error"]) if result else "Processing failed"
                st.error(f"❌ Failed to process {doc_type_label}: {error_msg}")
                st.session_state.processed_file = None

        st.session_state.is_processing = False

    # Display bill summary if data exists
    if st.session_state.bill_data:
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Merchant", st.session_state.bill_data.get(
                "merchant_name", "N/A")[:25])
        with col2:
            st.metric("Date", st.session_state.bill_data.get(
                "transaction_date", "N/A"))
        with col3:
            st.metric(
                "Total", f"₹{st.session_state.bill_data.get('total_amount', 0):.2f}")
        with col4:
            # Display workflow confidence score if available
            confidence = st.session_state.bill_data.get("confidence_score")
            if confidence is not None:
                confidence_pct = confidence * 100
                st.metric("Confidence", f"{confidence_pct:.1f}%")
            else:
                st.metric("Status", st.session_state.bill_data.get(
                    "status", "processed"))

        # Display correction attempts and validation errors if available
        correction_attempts = st.session_state.bill_data.get(
            "correction_attempts", 0)
        errors = st.session_state.bill_data.get("errors", [])

        if correction_attempts > 0 or errors:
            st.divider()
            info_col1, info_col2 = st.columns(2)
            with info_col1:
                if correction_attempts > 0:
                    st.info(
                        f"🔄 Made {correction_attempts} correction attempt(s) to validate data")
            with info_col2:
                if errors:
                    st.warning(
                        f"⚠️ {len(errors)} validation issue(s) found and corrected")
                    with st.expander("View details"):
                        for error in errors:
                            st.caption(f"• {error}")

    st.divider()

    with st.container(height=400, border=False):
        for message in st.session_state.chat_history:
            with st.chat_message(message["role"]):
                st.write(message["content"])

    user_input = st.chat_input(
        "Ask Assistant", key="chat_input", disabled=st.session_state.is_processing)

    if user_input and not st.session_state.is_processing:
        st.session_state.chat_history.append({
            "role": "user",
            "content": user_input
        })
        with st.spinner("Thinking..."):
            response = send_chat_message(user_input)
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": response
            })

        st.rerun()
    elif user_input and st.session_state.is_processing:
        st.warning("⏳ Please wait for the invoice to finish processing...")


if __name__ == "__main__":
    main()
