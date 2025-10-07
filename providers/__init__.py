"""
Provider modules for different web scraping platforms
"""

from .behance_scraper import process_profiles as behance_process_profiles, is_compatible_url as behance_is_compatible

# Registry of available providers
PROVIDERS = {
    'behance': {
        'process_profiles': behance_process_profiles,
        'is_compatible': behance_is_compatible
    }
}

def get_provider_for_url(url):
    """Get the appropriate provider for a given URL"""
    for provider_name, provider_funcs in PROVIDERS.items():
        if provider_funcs['is_compatible'](url):
            return provider_name, provider_funcs
    return None, None