"""
Modulo di integrazione API per le piattaforme social media.
"""

from .api_integrations import (
    APIManager,
    InstagramAPI,
    LinkedInAPI,
    GoogleAnalyticsAPI,
    PlatformAPIError,
    get_api_manager
)

__all__ = [
    'APIManager',
    'InstagramAPI', 
    'LinkedInAPI',
    'GoogleAnalyticsAPI',
    'PlatformAPIError',
    'get_api_manager'
]
