"""
Modulo di utilità per operazioni comuni nell'applicazione Marketing Analytics.
"""

import os
import sys
import json
import logging
import traceback
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Union
from pathlib import Path
import pandas as pd
import numpy as np
from src.config import get_config

def setup_logging():
    """Configura il sistema di logging."""
    config = get_config()
    log_level = config.get('logging.default_level', 'INFO')
    log_format = config.get('logging.format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Configura logging
    logging.basicConfig(
        level=getattr(logging, log_level),
        format=log_format,
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )

def check_dependencies() -> Dict[str, bool]:
    """
    Verifica la disponibilità delle dipendenze richieste.
    
    Returns:
        Dizionario con lo stato delle dipendenze
    """
    dependencies = {
        'pandas': False,
        'numpy': False,
        'matplotlib': False,
        'seaborn': False,
        'plotly': False,
        'streamlit': False,
        'scipy': False,
        'sklearn': False,
        'yaml': False
    }
    
    for dep in dependencies:
        try:
            if dep == 'sklearn':
                __import__('sklearn')
            elif dep == 'yaml':
                __import__('yaml')
            else:
                __import__(dep)
            dependencies[dep] = True
        except ImportError:
            dependencies[dep] = False
    
    return dependencies

def format_percentage(value: float, decimal_places: int = 1) -> str:
    """
    Formatta un valore come percentuale.
    
    Args:
        value: Valore da formattare
        decimal_places: Numero di decimali
        
    Returns:
        Stringa formattata come percentuale
    """
    if pd.isna(value):
        return "N/A"
    return f"{value:.{decimal_places}f}%"

def format_number(value: Union[int, float], thousands_sep: str = ".", decimal_sep: str = ",") -> str:
    """
    Formatta un numero con separatori italiani.
    
    Args:
        value: Numero da formattare
        thousands_sep: Separatore migliaia
        decimal_sep: Separatore decimali
        
    Returns:
        Numero formattato
    """
    if pd.isna(value):
        return "N/A"
    
    if isinstance(value, float):
        # Formato con 2 decimali
        formatted = f"{value:,.2f}"
    else:
        # Formato intero
        formatted = f"{value:,}"
    
    # Sostituisci separatori per formato italiano
    formatted = formatted.replace(",", "TEMP").replace(".", thousands_sep).replace("TEMP", decimal_sep)
    return formatted

def format_currency(value: float, currency: str = "€") -> str:
    """
    Formatta un valore come valuta.
    
    Args:
        value: Valore da formattare
        currency: Simbolo valuta
        
    Returns:
        Valore formattato come valuta
    """
    if pd.isna(value):
        return "N/A"
    
    formatted_number = format_number(value)
    return f"{formatted_number} {currency}"

def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    Divisione sicura che gestisce divisioni per zero.
    
    Args:
        numerator: Numeratore
        denominator: Denominatore
        default: Valore di default se denominatore è zero
        
    Returns:
        Risultato della divisione o valore di default
    """
    if pd.isna(numerator) or pd.isna(denominator) or denominator == 0:
        return default
    return numerator / denominator

def calculate_percentage_change(current: float, previous: float) -> float:
    """
    Calcola la variazione percentuale tra due valori.
    
    Args:
        current: Valore corrente
        previous: Valore precedente
        
    Returns:
        Variazione percentuale
    """
    if pd.isna(current) or pd.isna(previous) or previous == 0:
        return 0.0
    return ((current - previous) / previous) * 100

def get_date_range(start_date: str, end_date: str) -> List[datetime]:
    """
    Genera una lista di date tra due date.
    
    Args:
        start_date: Data di inizio (formato YYYY-MM-DD)
        end_date: Data di fine (formato YYYY-MM-DD)
        
    Returns:
        Lista di oggetti datetime
    """
    start = datetime.strptime(start_date, '%Y-%m-%d')
    end = datetime.strptime(end_date, '%Y-%m-%d')
    
    date_list = []
    current_date = start
    while current_date <= end:
        date_list.append(current_date)
        current_date += timedelta(days=1)
    
    return date_list

def normalize_platform_name(platform: str) -> str:
    """
    Normalizza il nome di una piattaforma.
    
    Args:
        platform: Nome della piattaforma
        
    Returns:
        Nome normalizzato
    """
    platform_mapping = {
        'ig': 'Instagram',
        'instagram': 'Instagram',
        'li': 'LinkedIn',
        'linkedin': 'LinkedIn',
        'ga': 'Google_Analytics',
        'google_analytics': 'Google_Analytics',
        'google analytics': 'Google_Analytics'
    }
    
    return platform_mapping.get(platform.lower(), platform)

def validate_csv_file(filepath: str) -> Tuple[bool, Optional[str]]:
    """
    Valida un file CSV.
    
    Args:
        filepath: Percorso del file CSV
        
    Returns:
        Tupla (is_valid, error_message)
    """
    try:
        if not os.path.exists(filepath):
            return False, f"File non trovato: {filepath}"
        
        if not filepath.lower().endswith('.csv'):
            return False, "Il file deve avere estensione .csv"
        
        # Prova a leggere le prime righe
        df = pd.read_csv(filepath, nrows=5)
        if df.empty:
            return False, "Il file CSV è vuoto"
        
        return True, None
        
    except Exception as e:
        return False, f"Errore nella lettura del file: {str(e)}"

def create_backup(filepath: str) -> Optional[str]:
    """
    Crea un backup di un file.
    
    Args:
        filepath: Percorso del file da backup
        
    Returns:
        Percorso del file di backup o None se errore
    """
    try:
        if not os.path.exists(filepath):
            return None
        
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = os.path.basename(filepath)
        name, ext = os.path.splitext(filename)
        backup_filename = f"{name}_backup_{timestamp}{ext}"
        backup_path = os.path.join(os.path.dirname(filepath), backup_filename)
        
        import shutil
        shutil.copy2(filepath, backup_path)
        
        return backup_path
        
    except Exception as e:
        logging.error(f"Errore nella creazione backup: {e}")
        return None

def get_file_size_mb(filepath: str) -> float:
    """
    Ottiene la dimensione di un file in MB.
    
    Args:
        filepath: Percorso del file
        
    Returns:
        Dimensione in MB
    """
    try:
        if os.path.exists(filepath):
            size_bytes = os.path.getsize(filepath)
            return size_bytes / (1024 * 1024)
        return 0.0
    except Exception:
        return 0.0

def clean_text(text: str) -> str:
    """
    Pulisce e normalizza una stringa di testo.
    
    Args:
        text: Testo da pulire
        
    Returns:
        Testo pulito
    """
    if pd.isna(text) or text is None:
        return ""
    
    # Converti a stringa
    text = str(text)
    
    # Rimuovi spazi extra
    text = ' '.join(text.split())
    
    # Rimuovi caratteri di controllo
    import re
    text = re.sub(r'[\x00-\x1f\x7f-\x9f]', '', text)
    
    return text.strip()

def interpret_correlation(correlation: float) -> str:
    """
    Interpreta il valore di correlazione.
    
    Args:
        correlation: Valore di correlazione
        
    Returns:
        Interpretazione testuale
    """
    config = get_config()
    thresholds = config.get_correlation_thresholds()
    
    abs_corr = abs(correlation)
    
    if abs_corr < thresholds['weak_threshold']:
        strength = "Molto debole"
    elif abs_corr < thresholds['moderate_threshold']:
        strength = "Debole"
    elif abs_corr < thresholds['strong_threshold']:
        strength = "Moderata"
    else:
        strength = "Forte"
    
    direction = "positiva" if correlation > 0 else "negativa"
    
    return f"{strength} {direction}"

def export_dataframe_to_formats(df: pd.DataFrame, base_filename: str, 
                                output_dir: str = None, formats: List[str] = None) -> Dict[str, str]:
    """
    Esporta un DataFrame in multipli formati.
    
    Args:
        df: DataFrame da esportare
        base_filename: Nome base del file (senza estensione)
        output_dir: Directory di output
        formats: Lista di formati ['csv', 'xlsx', 'json']
        
    Returns:
        Dizionario con i percorsi dei file creati
    """
    config = get_config()
    
    if output_dir is None:
        output_dir = config.get('export.default_output_dir', 'data/output')
    
    if formats is None:
        formats = ['csv', 'xlsx']
    
    # Crea directory se non esiste
    os.makedirs(output_dir, exist_ok=True)
    
    # Aggiungi timestamp se configurato
    if config.get('export.include_timestamp', True):
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        base_filename = f"{base_filename}_{timestamp}"
    
    exported_files = {}
    
    for format_type in formats:
        try:
            if format_type == 'csv':
                filepath = os.path.join(output_dir, f"{base_filename}.csv")
                df.to_csv(filepath, index=False, encoding='utf-8')
                exported_files['csv'] = filepath
                
            elif format_type == 'xlsx':
                filepath = os.path.join(output_dir, f"{base_filename}.xlsx")
                df.to_excel(filepath, index=False)
                exported_files['xlsx'] = filepath
                
            elif format_type == 'json':
                filepath = os.path.join(output_dir, f"{base_filename}.json")
                df.to_json(filepath, orient='records', date_format='iso', indent=2)
                exported_files['json'] = filepath
                
        except Exception as e:
            logging.error(f"Errore nell'export formato {format_type}: {e}")
    
    return exported_files

def handle_error(error: Exception, context: str = "") -> str:
    """
    Gestisce gli errori in modo standardizzato.
    
    Args:
        error: Eccezione da gestire
        context: Contesto dell'errore
        
    Returns:
        Messaggio di errore formattato
    """
    error_msg = f"Errore{' in ' + context if context else ''}: {str(error)}"
    
    # Log dell'errore completo
    logging.error(f"{error_msg}\n{traceback.format_exc()}")
    
    return error_msg

def get_memory_usage() -> Dict[str, float]:
    """
    Ottiene informazioni sull'uso della memoria.
    
    Returns:
        Dizionario con informazioni memoria
    """
    try:
        import psutil
        process = psutil.Process()
        memory_info = process.memory_info()
        
        return {
            'rss_mb': memory_info.rss / (1024 * 1024),  # Memoria fisica
            'vms_mb': memory_info.vms / (1024 * 1024),  # Memoria virtuale
            'percent': process.memory_percent()
        }
    except ImportError:
        return {'rss_mb': 0, 'vms_mb': 0, 'percent': 0}


if __name__ == "__main__":
    # Test delle funzioni di utilità
    print("Test delle utility functions:")
    
    # Test formattazione
    print(f"Percentuale: {format_percentage(15.567)}")
    print(f"Numero: {format_number(1234567.89)}")
    print(f"Valuta: {format_currency(1234.56)}")
    
    # Test calcoli
    print(f"Variazione %: {calculate_percentage_change(120, 100)}")
    print(f"Correlazione: {interpret_correlation(0.75)}")
    
    # Test dipendenze
    deps = check_dependencies()
    print(f"Dipendenze: {deps}")
    
    print("Test completato!")
