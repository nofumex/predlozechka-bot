"""
Utility functions for data validation.
"""
import re

def is_valid_url(url: str) -> bool:
    """
    Checks if the given string is a valid URL.
    This is a simple regex check for common URL patterns.
    """
    if not url:
        return False
    
    # Regex to check for a valid URL format (http, https, ftp)
    # It's a simplified regex and might not cover all edge cases, but is sufficient for this bot.
    regex = re.compile(
        r'^(?:http|ftp)s?://'  # http:// or https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+(?:[A-Z]{2,6}\.?|[A-Z0-9-]{2,}\.?)|'  # domain...
        r'localhost|'  # localhost...
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # ...or ip
        r'(?::\d+)?'  # optional port
        r'(?:/?|[/?]\S+)$', re.IGNORECASE)

    return re.match(regex, url) is not None