"""
Modulo di utilità per l'applicazione Marketing Analytics.
"""

from .utils import *

__all__ = [
    'setup_logging',
    'check_dependencies',
    'format_percentage',
    'format_number',
    'format_currency',
    'safe_divide',
    'calculate_percentage_change',
    'get_date_range',
    'normalize_platform_name',
    'validate_csv_file',
    'create_backup',
    'get_file_size_mb',
    'clean_text',
    'interpret_correlation',
    'export_dataframe_to_formats',
    'handle_error',
    'get_memory_usage'
]
