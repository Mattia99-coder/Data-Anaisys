"""
Modulo API per l'integrazione con le piattaforme social media.
Supporta Instagram, LinkedIn e Google Analytics con importazione automatica.
"""

from .instagram_api import InstagramAPI
from .linkedin_api import LinkedInAPI
from .google_analytics_api import GoogleAnalyticsAPI
from .api_manager import APIManager

__all__ = [
    'InstagramAPI',
    'LinkedInAPI', 
    'GoogleAnalyticsAPI',
    'APIManager'
]