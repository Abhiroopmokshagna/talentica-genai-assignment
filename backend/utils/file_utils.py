"""
Utility functions for file handling and data processing
"""
import os
import json
import uuid
from datetime import datetime
from pathlib import Path
import logging

logger = logging.getLogger(__name__)


def save_uploaded_file(file_path: str, destination_dir: str = "uploads") -> str:
    """
    Save uploaded file to destination directory.

    Args:
        file_path: Path to the uploaded file
        destination_dir: Directory to save the file

    Returns:
        Path to the saved file
    """
    try:
        os.makedirs(destination_dir, exist_ok=True)

        # Generate unique filename
        file_extension = Path(file_path).suffix
        unique_name = f"{uuid.uuid4()}{file_extension}"
        destination_path = os.path.join(destination_dir, unique_name)

        # Copy file to destination
        with open(file_path, 'rb') as src, open(destination_path, 'wb') as dst:
            dst.write(src.read())

        logger.info(f"File saved to {destination_path}")
        return destination_path

    except Exception as e:
        logger.error(f"Error saving file: {e}")
        raise


def export_bill_to_json(bill_data, filename: str = None, export_dir: str = "exports") -> str:
    """
    Export bill data to JSON file.

    Args:
        bill_data: BillData object to export
        filename: Custom filename (optional)
        export_dir: Directory to save exports

    Returns:
        Path to the exported JSON file
    """
    try:
        os.makedirs(export_dir, exist_ok=True)

        # Generate filename
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"bill_{timestamp}.json"
        elif not filename.endswith('.json'):
            filename += '.json'

        filepath = os.path.join(export_dir, filename)

        # Convert bill data to dictionary and save
        bill_dict = bill_data.dict()

        with open(filepath, 'w') as f:
            json.dump(bill_dict, f, indent=2)

        logger.info(f"Bill exported to {filepath}")
        return filepath

    except Exception as e:
        logger.error(f"Error exporting bill: {e}")
        raise


def load_bill_from_json(filepath: str) -> dict:
    """
    Load bill data from JSON file.

    Args:
        filepath: Path to JSON file

    Returns:
        Dictionary with bill data
    """
    try:
        with open(filepath, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading bill from JSON: {e}")
        raise


def get_file_size(file_path: str) -> int:
    """Get file size in bytes"""
    try:
        return os.path.getsize(file_path)
    except Exception as e:
        logger.error(f"Error getting file size: {e}")
        return 0


def is_valid_image_type(file_extension: str) -> bool:
    """Check if file extension is a valid image type"""
    valid_extensions = ['.jpg', '.jpeg', '.png', '.webp']
    return file_extension.lower() in valid_extensions


def cleanup_temp_file(file_path: str) -> bool:
    """Remove temporary file"""
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"Removed temporary file: {file_path}")
            return True
        return False
    except Exception as e:
        logger.error(f"Error removing temporary file: {e}")
        return False
