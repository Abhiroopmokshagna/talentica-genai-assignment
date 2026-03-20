"""
Streamlit frontend for the bill parsing assistant - Simple chat interface
"""
import streamlit as st
import requests
import os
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


def check_api_health():
    """Check if API is available"""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except Exception:
        return False


def process_bill(uploaded_file):
    """Process bill upload"""
    try:
        files = {"file": (uploaded_file.name, uploaded_file,
                          uploaded_file.type)}
        response = requests.post(
            f"{API_BASE_URL}/parse-bill",
            files=files,
            params={"use_vision": False},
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


def main():
    # Sidebar
    with st.sidebar:
        st.header("Upload Invoice")
        uploaded_file = st.file_uploader(
            "Choose an invoice image",
            type=["jpg", "jpeg", "png", "webp"],
            label_visibility="collapsed",
            key=f"file_upload_{st.session_state.uploader_key}",
            accept_multiple_files=False
        )

        if st.session_state.bill_data:
            st.divider()
            st.subheader("Current Invoice")
            st.caption(st.session_state.bill_data.get("merchant_name", "N/A"))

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
        if not st.session_state.is_processing:
            st.session_state.is_processing = True
            st.session_state.current_file = uploaded_file
            st.rerun()

    # Process the file if we're in processing state
    if st.session_state.is_processing and hasattr(st.session_state, 'current_file'):
        with st.spinner("Processing invoice..."):
            result = process_bill(st.session_state.current_file)

            if result and result.get("success"):
                st.session_state.bill_data = result["data"]
                st.session_state.processed_file = st.session_state.current_file.name
                st.success("Invoice processed!")
            else:
                st.error("Failed to process invoice")

        st.session_state.is_processing = False
        st.rerun()

    # Display bill summary in an expander if data exists
    if st.session_state.bill_data:
        with st.expander("Invoice Details", expanded=True):
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Merchant", st.session_state.bill_data.get(
                    "merchant_name", "N/A")[:25])
            with col2:
                st.metric("Date", st.session_state.bill_data.get(
                    "transaction_date", "N/A"))
            with col3:
                st.metric(
                    "Total", f"₹{st.session_state.bill_data.get('total_amount', 0):.2f}")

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
