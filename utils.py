"""Utility functions for the scraper"""

import os
import json
import logging
import hashlib
from pathlib import Path
from urllib.parse import urljoin, urlparse
from typing import Optional

def setup_logging(log_file: str, log_level: str = "INFO"):
    """Setup logging configuration"""
    logging.basicConfig(
        level=getattr(logging, log_level),
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler()
        ]
    )
    return logging.getLogger(__name__)

def create_directories(*dirs):
    """Create necessary directories"""
    for directory in dirs:
        Path(directory).mkdir(parents=True, exist_ok=True)
        print(f"✓ Created/verified directory: {directory}")

def is_valid_url(url: str, allowed_domain: str) -> bool:
    """Check if URL is valid and belongs to allowed domain"""
    if not url:
        return False
    
    # Handle relative URLs
    if url.startswith('/'):
        return True
    
    # Check if URL starts with allowed domain
    return url.startswith(allowed_domain)

def is_pdf_url(url: str) -> bool:
    """Check if URL points to a PDF file"""
    parsed = urlparse(url.lower())
    return parsed.path.endswith('.pdf')

def normalize_url(url: str, base_url: str) -> str:
    """Normalize and create absolute URL"""
    # Remove fragments
    url = url.split('#')[0]
    
    # Create absolute URL
    absolute_url = urljoin(base_url, url)
    
    return absolute_url

def get_file_size_mb(file_path: str) -> str:
    """Get file size in MB"""
    try:
        size_bytes = os.path.getsize(file_path)
        size_mb = size_bytes / (1024 * 1024)
        return f"{size_mb:.2f} MB"
    except:
        return "Unknown"

def sanitize_filename(filename: str) -> str:
    """Sanitize filename to avoid filesystem issues"""
    # Remove invalid characters
    invalid_chars = '<>:"/\\|?*'
    for char in invalid_chars:
        filename = filename.replace(char, '_')
    
    # Limit length
    if len(filename) > 200:
        name, ext = os.path.splitext(filename)
        filename = name[:200] + ext
    
    return filename

def generate_filename_from_url(url: str) -> str:
    """Generate a unique filename from URL"""
    parsed = urlparse(url)
    path = parsed.path
    
    # Get filename from path
    filename = os.path.basename(path)
    
    # If no filename, generate from URL hash
    if not filename or filename == '/':
        url_hash = hashlib.md5(url.encode()).hexdigest()[:8]
        filename = f"document_{url_hash}.pdf"
    
    # Ensure .pdf extension
    if not filename.lower().endswith('.pdf'):
        filename += '.pdf'
    
    return sanitize_filename(filename)

def save_metadata(metadata_list: list, filepath: str):
    """Save metadata to JSON file"""
    try:
        # Ensure directory exists
        os.makedirs(os.path.dirname(filepath), exist_ok=True)
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(metadata_list, f, indent=2, ensure_ascii=False)
        
        print(f"✓ Metadata saved: {len(metadata_list)} entries to {filepath}")
        return True
    except Exception as e:
        print(f"✗ Error saving metadata: {e}")
        logging.error(f"Error saving metadata: {e}")
        return False

def load_metadata(filepath: str) -> list:
    """Load metadata from JSON file"""
    try:
        if os.path.exists(filepath):
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"✓ Loaded {len(data)} existing metadata entries")
            return data
    except Exception as e:
        print(f"⚠ Could not load existing metadata: {e}")
        logging.error(f"Error loading metadata: {e}")
    return []

def extract_context(element, max_length: int = 200) -> str:
    """Extract surrounding text context from element"""
    try:
        # Try to get parent text
        parent_text = element.evaluate("el => el.parentElement?.textContent || ''")
        context = parent_text.strip()[:max_length]
        return context if context else "No context available"
    except:
        return "No context available"