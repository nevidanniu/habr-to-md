"""
File utilities for the Habr converter.
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Any, Optional


def read_url_list(file_path: Path) -> List[str]:
    """
    Read list of URLs from a file.
    
    Args:
        file_path: Path to the file containing URLs
        
    Returns:
        List of URLs (stripped and filtered)
        
    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If file is empty or invalid
    """
    if not file_path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        # Filter and clean URLs
        urls = []
        for line_num, line in enumerate(lines, 1):
            line = line.strip()
            if line and not line.startswith('#'):  # Skip comments
                urls.append(line)
        
        if not urls:
            raise ValueError(f"No valid URLs found in {file_path}")
        
        return urls
        
    except UnicodeDecodeError as e:
        raise ValueError(f"Failed to read file {file_path}: {e}")


def write_json_report(data: Dict[str, Any], output_path: Path) -> None:
    """
    Write data to JSON file.
    
    Args:
        data: Data to write
        output_path: Output file path
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def write_text_report(content: str, output_path: Path) -> None:
    """
    Write text content to file.
    
    Args:
        content: Text content
        output_path: Output file path
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write(content)


def ensure_directory(path: Path) -> Path:
    """
    Ensure directory exists, create if necessary.
    
    Args:
        path: Directory path
        
    Returns:
        Path object
    """
    path.mkdir(parents=True, exist_ok=True)
    return path


def get_safe_filename(filename: str, max_length: int = 100) -> str:
    """
    Generate a safe filename by removing/replacing invalid characters.
    
    Args:
        filename: Original filename
        max_length: Maximum filename length
        
    Returns:
        Safe filename
    """
    import re
    
    # Replace invalid characters
    safe_name = re.sub(r'[<>:"/\\|?*]', '_', filename)
    
    # Replace multiple underscores with single
    safe_name = re.sub(r'_+', '_', safe_name)
    
    # Remove leading/trailing dots and spaces
    safe_name = safe_name.strip('. ')
    
    # Truncate if too long
    if len(safe_name) > max_length:
        name_part, ext = os.path.splitext(safe_name)
        max_name_length = max_length - len(ext)
        safe_name = name_part[:max_name_length] + ext
    
    # Ensure we have something
    if not safe_name:
        safe_name = "unnamed"
    
    return safe_name


def format_file_size(size_bytes: int) -> str:
    """
    Format file size in human-readable format.
    
    Args:
        size_bytes: Size in bytes
        
    Returns:
        Formatted size string
    """
    if size_bytes == 0:
        return "0 B"
    
    units = ['B', 'KB', 'MB', 'GB', 'TB']
    size = float(size_bytes)
    
    for unit in units:
        if size < 1024.0:
            return f"{size:.1f} {unit}"
        size /= 1024.0
    
    return f"{size:.1f} {units[-1]}"


def check_disk_space(path: Path, required_bytes: int) -> bool:
    """
    Check if there's enough disk space available.
    
    Args:
        path: Directory path to check
        required_bytes: Required space in bytes
        
    Returns:
        True if enough space available
    """
    try:
        stat = os.statvfs(path) if hasattr(os, 'statvfs') else None
        if stat:
            available_bytes = stat.f_bavail * stat.f_frsize
            return available_bytes >= required_bytes
    except (OSError, AttributeError):
        pass
    
    # Fallback: assume space is available
    return True