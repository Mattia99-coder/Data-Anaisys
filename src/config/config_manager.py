"""
Modulo per la gestione della configurazione dell'applicazione Marketing Analytics.
"""

import os
import yaml
import logging
from typing import Dict, Any, Optional
from pathlib import Path

class ConfigManager:
    """
    Gestisce la configurazione dell'applicazione.
    """
    
    def __init__(self, config_path: Optional[str] = None):
        """
        Inizializza il gestore configurazione.
        
        Args:
            config_path: Percorso al file di configurazione YAML
        """
        self.config_path = config_path or self._get_default_config_path()
        self.config = self._load_config()
        self._setup_logging()
    
    def _get_default_config_path(self) -> str:
        """Ottiene il percorso di default del file di configurazione."""
        current_dir = Path(__file__).parent.parent.parent  # Vai alla root del progetto
        return str(current_dir / "config" / "config.yaml")
    
    def _load_config(self) -> Dict[str, Any]:
        """
        Carica la configurazione dal file YAML.
        
        Returns:
            Dizionario con la configurazione
        """
        try:
            if os.path.exists(self.config_path):
                with open(self.config_path, 'r', encoding='utf-8') as file:
                    config = yaml.safe_load(file)
                    return config or {}
            else:
                print(f"File di configurazione non trovato: {self.config_path}")
                return self._get_default_config()
        except Exception as e:
            print(f"Errore nel caricamento configurazione: {e}")
            return self._get_default_config()
    
    def _get_default_config(self) -> Dict[str, Any]:
        """
        Configurazione di default in caso di errori.
        
        Returns:
            Configurazione minimale di default
        """
        return {
            'app': {
                'name': 'Marketing Analytics',
                'version': '1.0.0'
            },
            'data': {
                'default_encoding': 'utf-8',
                'max_rows': 100000,
                'default_aggregation': 'D'
            },
            'analysis': {
                'correlation': {
                    'weak_threshold': 0.3,
                    'moderate_threshold': 0.5,
                    'strong_threshold': 0.7
                },
                'significance_level': 0.05
            },
            'visualization': {
                'default_figure_size': {'width': 12, 'height': 8},
                'platform_colors': {
                    'Instagram': '#E4405F',
                    'LinkedIn': '#0077B5',
                    'Google_Analytics': '#FF6900'
                }
            },
            'logging': {
                'default_level': 'INFO',
                'log_directory': 'logs',
                'log_filename': 'marketing_analytics.log'
            }
        }
    
    def _setup_logging(self):
        """Configura il sistema di logging."""
        log_config = self.get('logging', {})
        log_level = getattr(logging, log_config.get('default_level', 'INFO'))
        log_format = log_config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
        
        # Crea directory log se non esiste
        log_dir = log_config.get('log_directory', 'logs')
        os.makedirs(log_dir, exist_ok=True)
        
        # Configura logging
        log_filename = os.path.join(log_dir, log_config.get('log_filename', 'marketing_analytics.log'))
        
        logging.basicConfig(
            level=log_level,
            format=log_format,
            handlers=[
                logging.FileHandler(log_filename, encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Ottiene un valore dalla configurazione usando la notazione dot.
        
        Args:
            key_path: Percorso della chiave (es: 'analysis.correlation.strong_threshold')
            default: Valore di default se la chiave non esiste
            
        Returns:
            Valore della configurazione
        """
        keys = key_path.split('.')
        value = self.config
        
        try:
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
    
    def set(self, key_path: str, value: Any):
        """
        Imposta un valore nella configurazione.
        
        Args:
            key_path: Percorso della chiave
            value: Valore da impostare
        """
        keys = key_path.split('.')
        config_section = self.config
        
        # Naviga fino alla sezione parent
        for key in keys[:-1]:
            if key not in config_section:
                config_section[key] = {}
            config_section = config_section[key]
        
        # Imposta il valore
        config_section[keys[-1]] = value
    
    def save(self):
        """Salva la configurazione corrente su file."""
        try:
            os.makedirs(os.path.dirname(self.config_path), exist_ok=True)
            with open(self.config_path, 'w', encoding='utf-8') as file:
                yaml.dump(self.config, file, default_flow_style=False, 
                         allow_unicode=True, indent=2)
        except Exception as e:
            logging.error(f"Errore nel salvataggio configurazione: {e}")
    
    def get_platform_colors(self) -> Dict[str, str]:
        """
        Ottiene i colori per le piattaforme.
        
        Returns:
            Dizionario con i colori delle piattaforme
        """
        return self.get('visualization.platform_colors', {
            'Instagram': '#E4405F',
            'LinkedIn': '#0077B5',
            'Google_Analytics': '#FF6900'
        })
    
    def get_correlation_thresholds(self) -> Dict[str, float]:
        """
        Ottiene le soglie per l'interpretazione delle correlazioni.
        
        Returns:
            Dizionario con le soglie di correlazione
        """
        return self.get('analysis.correlation', {
            'weak_threshold': 0.3,
            'moderate_threshold': 0.5,
            'strong_threshold': 0.7
        })
    
    def get_data_settings(self) -> Dict[str, Any]:
        """
        Ottiene le impostazioni per la gestione dei dati.
        
        Returns:
            Dizionario con le impostazioni dati
        """
        return self.get('data', {
            'default_encoding': 'utf-8',
            'max_rows': 100000,
            'default_aggregation': 'D'
        })
    
    def get_visualization_settings(self) -> Dict[str, Any]:
        """
        Ottiene le impostazioni per le visualizzazioni.
        
        Returns:
            Dizionario con le impostazioni visualizzazioni
        """
        return self.get('visualization', {
            'default_figure_size': {'width': 12, 'height': 8},
            'default_style': 'whitegrid',
            'save_dpi': 300
        })
    
    def get_export_settings(self) -> Dict[str, Any]:
        """
        Ottiene le impostazioni per l'export.
        
        Returns:
            Dizionario con le impostazioni export
        """
        return self.get('export', {
            'default_output_dir': 'data/output',
            'include_timestamp': True,
            'compress_large_files': True
        })
    
    def is_debug_mode(self) -> bool:
        """
        Verifica se la modalità debug è attiva.
        
        Returns:
            True se debug mode è attivo
        """
        return self.get('development.debug_mode', False)
    
    def create_directories(self):
        """Crea le directory necessarie per l'applicazione."""
        directories = [
            self.get('logging.log_directory', 'logs'),
            self.get('export.default_output_dir', 'data/output'),
            self.get('development.sample_data.default_output_dir', 'data/sample_data'),
            'data/input'
        ]
        
        for directory in directories:
            os.makedirs(directory, exist_ok=True)
            logging.debug(f"Directory creata/verificata: {directory}")


# Istanza globale del config manager
config_manager = ConfigManager()


def get_config() -> ConfigManager:
    """
    Ottiene l'istanza del config manager.
    
    Returns:
        Istanza del ConfigManager
    """
    return config_manager


def setup_environment():
    """Configura l'ambiente di lavoro creando le directory necessarie."""
    config_manager.create_directories()
    logging.info("Ambiente di lavoro configurato")


if __name__ == "__main__":
    # Test del config manager
    config = get_config()
    
    print(f"Nome app: {config.get('app.name')}")
    print(f"Versione: {config.get('app.version')}")
    print(f"Soglia correlazione forte: {config.get('analysis.correlation.strong_threshold')}")
    print(f"Modalità debug: {config.is_debug_mode()}")
    
    # Setup environment
    setup_environment()
    print("Configurazione completata!")
