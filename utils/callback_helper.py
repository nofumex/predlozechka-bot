"""
Helper functions for creating and parsing callback_data for inline keyboards.
This keeps the callback data strings consistent and manageable.
"""
from typing import Optional, Dict, Union

def create_callback_data(action: str, **kwargs) -> str:
    """
    Creates a callback data string from an action and key-value pairs.
    Example: create_callback_data("view_session", session_id=12, page=1)
             -> "view_session:session_id=12:page=1"
    """
    parts = [action]
    for key, value in sorted(kwargs.items()):
        parts.append(f"{key}={value}")
    return ":".join(parts)

def parse_callback_data(data: str) -> Dict[str, Union[str, int]]:
    """
    Parses a callback data string into a dictionary.
    Example: "view_session:session_id=12:page=1"
             -> {"action": "view_session", "session_id": 12, "page": 1}
    """
    if not data:
        return {}

    parts = data.split(":")
    result = {"action": parts[0]}
    
    for part in parts[1:]:
        if "=" in part:
            key, value = part.split("=", 1)
            # Try to convert value to integer if possible
            if value.isdigit():
                result[key] = int(value)
            elif value.lstrip('-').isdigit(): # handle negative numbers
                result[key] = int(value)
            else:
                result[key] = value
                
    return result