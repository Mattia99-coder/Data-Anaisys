"""
Modulo API Manager per l'integrazione unificata con tutte le piattaforme.
Gestisce l'importazione automatica dei dati da Instagram, LinkedIn e Google Analytics.
"""

import pandas as pd
import logging
import os
from datetime import datetime
from typing import Dict, Optional, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

from .instagram_api import InstagramAPI
from .linkedin_api import LinkedInAPI
from .google_analytics_api import GoogleAnalyticsAPI
from ..config import get_config
from ..utils import export_dataframe_to_formats, handle_error

logger = logging.getLogger(__name__)

class APIManager:
    """Gestisce l'integrazione con tutte le API delle piattaforme social media."""
    
    def __init__(self):
        """Inizializza il manager delle API."""
        self.config = get_config()
        
        # Inizializza client API
        self.instagram_api = InstagramAPI()
        self.linkedin_api = LinkedInAPI()
        self.google_analytics_api = GoogleAnalyticsAPI()
        
        # Statistiche importazione
        self.import_stats = {
            'instagram': {'success': False, 'rows': 0, 'error': None},
            'linkedin': {'success': False, 'rows': 0, 'error': None},
            'google_analytics': {'success': False, 'rows': 0, 'error': None}
        }
    
    def check_api_status(self) -> Dict[str, Dict[str, bool]]:
        """
        Verifica lo stato di configurazione di tutte le API.
        
        Returns:
            Dizionario con stato configurazione per ogni piattaforma
        """
        status = {
            'instagram': {
                'configured': self.instagram_api.is_configured(),
                'available': True  # Sempre disponibile (usa dati simulati se non configurata)
            },
            'linkedin': {
                'configured': self.linkedin_api.is_configured(),
                'available': True  # Sempre disponibile (usa dati simulati se non configurata)
            },
            'google_analytics': {
                'configured': self.google_analytics_api.is_configured(),
                'available': True  # Sempre disponibile (usa dati simulati se non configurata)
            }
        }
        
        logger.info("Stato API verificato")
        for platform, info in status.items():
            logger.info(f"{platform}: configurata={info['configured']}, disponibile={info['available']}")
        
        return status
    
    def import_all_data(self, days: int = 3650, parallel: bool = True) -> Dict[str, Optional[pd.DataFrame]]:
        """
        Importa dati da tutte le piattaforme.
        
        Args:
            days: Giorni di dati da importare (default: 3650 = ~10 anni per tutti i dati)
            parallel: Se importare in parallelo
            
        Returns:
            Dizionario con DataFrame per ogni piattaforma
        """
        logger.info(f"Avvio importazione TUTTI i dati disponibili per {days} giorni (parallelo: {parallel})")
        
        if parallel:
            return self._import_parallel(days)
        else:
            return self._import_sequential(days)
    
    def _import_parallel(self, days: int) -> Dict[str, Optional[pd.DataFrame]]:
        """Importa dati in parallelo da tutte le piattaforme."""
        results = {}
        
        # Definisci le funzioni di importazione
        import_functions = {
            'instagram': lambda: self.instagram_api.get_complete_data(days),
            'linkedin': lambda: self.linkedin_api.get_complete_data(days),
            'google_analytics': lambda: self.google_analytics_api.get_complete_data(days)
        }
        
        # Esegui in parallelo
        with ThreadPoolExecutor(max_workers=3) as executor:
            # Sottometti tutti i task
            future_to_platform = {
                executor.submit(func): platform 
                for platform, func in import_functions.items()
            }
            
            # Raccogli risultati
            for future in as_completed(future_to_platform):
                platform = future_to_platform[future]
                try:
                    data = future.result(timeout=60)  # Timeout 60 secondi
                    results[platform] = data
                    
                    if data is not None:
                        self.import_stats[platform]['success'] = True
                        self.import_stats[platform]['rows'] = len(data)
                        logger.info(f"✅ {platform}: {len(data)} righe importate")
                    else:
                        self.import_stats[platform]['error'] = "Nessun dato ricevuto"
                        logger.warning(f"⚠️ {platform}: nessun dato ricevuto")
                        
                except Exception as e:
                    error_msg = handle_error(e, f"importazione {platform}")
                    results[platform] = None
                    self.import_stats[platform]['error'] = error_msg
                    logger.error(f"❌ {platform}: {error_msg}")
        
        return results
    
    def _import_sequential(self, days: int) -> Dict[str, Optional[pd.DataFrame]]:
        """Importa dati sequenzialmente da tutte le piattaforme."""
        results = {}
        
        # Instagram
        try:
            logger.info("Importazione dati Instagram...")
            data = self.instagram_api.get_complete_data(days)
            results['instagram'] = data
            
            if data is not None:
                self.import_stats['instagram']['success'] = True
                self.import_stats['instagram']['rows'] = len(data)
                logger.info(f"✅ Instagram: {len(data)} righe")
            else:
                self.import_stats['instagram']['error'] = "Nessun dato ricevuto"
                
        except Exception as e:
            error_msg = handle_error(e, "importazione Instagram")
            results['instagram'] = None
            self.import_stats['instagram']['error'] = error_msg
        
        # LinkedIn
        try:
            logger.info("Importazione dati LinkedIn...")
            data = self.linkedin_api.get_complete_data(days)
            results['linkedin'] = data
            
            if data is not None:
                self.import_stats['linkedin']['success'] = True
                self.import_stats['linkedin']['rows'] = len(data)
                logger.info(f"✅ LinkedIn: {len(data)} righe")
            else:
                self.import_stats['linkedin']['error'] = "Nessun dato ricevuto"
                
        except Exception as e:
            error_msg = handle_error(e, "importazione LinkedIn")
            results['linkedin'] = None
            self.import_stats['linkedin']['error'] = error_msg
        
        # Google Analytics
        try:
            logger.info("Importazione dati Google Analytics...")
            data = self.google_analytics_api.get_complete_data(days)
            results['google_analytics'] = data
            
            if data is not None:
                self.import_stats['google_analytics']['success'] = True
                self.import_stats['google_analytics']['rows'] = len(data)
                logger.info(f"✅ Google Analytics: {len(data)} righe")
            else:
                self.import_stats['google_analytics']['error'] = "Nessun dato ricevuto"
                
        except Exception as e:
            error_msg = handle_error(e, "importazione Google Analytics")
            results['google_analytics'] = None
            self.import_stats['google_analytics']['error'] = error_msg
        
        return results
    
    def save_imported_data(self, data: Dict[str, Optional[pd.DataFrame]], 
                          output_dir: str = None, auto_filename: bool = False) -> Dict[str, str]:
        """
        Salva i dati importati su file.
        
        Args:
            data: Dizionario con DataFrame per piattaforma
            output_dir: Directory di output
            auto_filename: Se True, genera automaticamente i nomi dei file
            
        Returns:
            Dizionario con percorsi file salvati
        """
        if output_dir is None:
            output_dir = self.config.get('export.default_output_dir', 'data/input')
        
        os.makedirs(output_dir, exist_ok=True)
        
        saved_files = {}
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        
        for platform, df in data.items():
            if df is not None:
                try:
                    filename = f"{platform}_data_{timestamp}"
                    
                    # Esporta in multipli formati
                    exported = export_dataframe_to_formats(
                        df, 
                        filename, 
                        output_dir, 
                        formats=['csv', 'xlsx']
                    )
                    
                    saved_files.update(exported)
                    logger.info(f"Dati {platform} salvati: {list(exported.keys())}")
                    
                except Exception as e:
                    logger.error(f"Errore salvataggio dati {platform}: {e}")
        
        return saved_files
    
    def get_import_summary(self) -> Dict[str, any]:
        """
        Ottiene un riassunto dell'importazione dati.
        
        Returns:
            Dizionario con statistiche importazione
        """
        total_rows = sum(stats['rows'] for stats in self.import_stats.values())
        successful_imports = sum(1 for stats in self.import_stats.values() if stats['success'])
        
        summary = {
            'timestamp': datetime.now(),
            'total_platforms': len(self.import_stats),
            'successful_imports': successful_imports,
            'total_rows_imported': total_rows,
            'success_rate': (successful_imports / len(self.import_stats)) * 100,
            'platform_details': self.import_stats.copy()
        }
        
        return summary
    
    def test_all_connections(self) -> Dict[str, bool]:
        """
        Testa la connessione a tutte le API.
        
        Returns:
            Dizionario con risultati test per ogni piattaforma
        """
        logger.info("Test connessioni API...")
        
        results = {}
        
        # Test Instagram
        try:
            if self.instagram_api.is_configured():
                # Per Instagram, controlliamo se riesce a ottenere info account
                account_info = self.instagram_api.get_account_info()
                results['instagram'] = account_info is not None
            else:
                results['instagram'] = True  # Sempre OK con dati simulati
        except Exception as e:
            logger.error(f"Errore test Instagram: {e}")
            results['instagram'] = False
        
        # Test LinkedIn
        try:
            results['linkedin'] = self.linkedin_api.test_connection() if self.linkedin_api.is_configured() else True
        except Exception as e:
            logger.error(f"Errore test LinkedIn: {e}")
            results['linkedin'] = False
        
        # Test Google Analytics
        try:
            results['google_analytics'] = self.google_analytics_api.test_connection() if self.google_analytics_api.is_configured() else True
        except Exception as e:
            logger.error(f"Errore test Google Analytics: {e}")
            results['google_analytics'] = False
        
        # Log risultati
        for platform, success in results.items():
            status = "✅" if success else "❌"
            logger.info(f"{status} {platform}: {'OK' if success else 'ERRORE'}")
        
        return results
    
    def auto_import_data(self, days: int = 3650) -> bool:
        """
        Esegue l'importazione automatica dei dati da tutte le piattaforme configurate.
        
        Args:
            days: Numero di giorni di dati da importare (default: 3650 = ~10 anni per tutti i dati)
            
        Returns:
            bool: True se l'importazione è avvenuta con successo per almeno una piattaforma
        """
        logger.info("🔄 Avvio importazione automatica di TUTTI i dati disponibili...")
        
        try:
            # Importa TUTTI i dati da tutte le piattaforme
            data = self.import_all_data(days=days, parallel=True)
            
            # Verifica se almeno una piattaforma ha restituito dati
            successful_imports = sum(1 for df in data.values() if df is not None and not df.empty)
            
            if successful_imports > 0:
                # DISABILITATO: Auto-salvataggio non richiesto dall'utente
                # Salva automaticamente i dati importati
                # output_dir = os.path.join("data", "output", "auto_import")
                # os.makedirs(output_dir, exist_ok=True)
                
                # self.save_imported_data(data, output_dir=output_dir, auto_filename=True)
                
                logger.info(f"✅ Importazione automatica completata: {successful_imports} piattaforme")
                return True
            else:
                logger.warning("⚠️ Nessun dato importato da alcuna piattaforma")
                return False
                
        except Exception as e:
            logger.error(f"❌ Errore durante importazione automatica: {e}")
            return False
    
    def refresh_all_data(self) -> bool:
        """
        Forza il refresh di tutti i dati dalle API senza limiti temporali.
        
        Returns:
            bool: True se il refresh è avvenuto con successo
        """
        logger.info("🔄 Refresh forzato di TUTTI i dati senza limiti temporali...")
        
        try:
            # Forza re-import di tutti i dati con i nuovi default (senza limiti)
            success = self.auto_import_data()  # Uses new default (3650 days)
            
            if success:
                logger.info("✅ Refresh completato - Ora disponibili TUTTI i dati senza limiti temporali")
                return True
            else:
                logger.warning("⚠️ Refresh fallito")
                return False
                
        except Exception as e:
            logger.error(f"❌ Errore durante refresh: {e}")
            return False
    
    def test_connections(self) -> Dict[str, Dict[str, any]]:
        """
        Testa le connessioni a tutte le API configurate.
        
        Returns:
            Dict con risultati dettagliati per ogni piattaforma
        """
        results = {}
        
        # Test Instagram
        try:
            if self.instagram_api.is_configured():
                success = self.instagram_api.test_connection()
                results['instagram'] = {
                    'success': success,
                    'configured': True,
                    'error': None if success else 'Connection test failed'
                }
            else:
                results['instagram'] = {
                    'success': True,  # Sempre disponibile con dati simulati
                    'configured': False,
                    'error': 'Using simulated data'
                }
        except Exception as e:
            results['instagram'] = {
                'success': False,
                'configured': self.instagram_api.is_configured(),
                'error': str(e)
            }
        
        # Test LinkedIn
        try:
            if self.linkedin_api.is_configured():
                success = self.linkedin_api.test_connection()
                results['linkedin'] = {
                    'success': success,
                    'configured': True,
                    'error': None if success else 'Connection test failed'
                }
            else:
                results['linkedin'] = {
                    'success': True,  # Sempre disponibile con dati simulati
                    'configured': False,
                    'error': 'Using simulated data'
                }
        except Exception as e:
            results['linkedin'] = {
                'success': False,
                'configured': self.linkedin_api.is_configured(),
                'error': str(e)
            }
        
        # Test Google Analytics
        try:
            if self.google_analytics_api.is_configured():
                success = self.google_analytics_api.test_connection()
                results['google_analytics'] = {
                    'success': success,
                    'configured': True,
                    'error': None if success else 'Connection test failed'
                }
            else:
                results['google_analytics'] = {
                    'success': True,  # Sempre disponibile con dati simulati
                    'configured': False,
                    'error': 'Using simulated data'
                }
        except Exception as e:
            results['google_analytics'] = {
                'success': False,
                'configured': self.google_analytics_api.is_configured(),
                'error': str(e)
            }
        
        return results


def demo_api_manager():
    """Demo del funzionamento API Manager."""
    print("🚀 Demo API Manager")
    print("=" * 50)
    
    # Inizializza manager
    manager = APIManager()
    
    # Verifica stato API
    print("\n🔍 Stato API:")
    status = manager.check_api_status()
    for platform, info in status.items():
        config_status = "✅" if info['configured'] else "⚠️"
        print(f"{config_status} {platform}: configurata={info['configured']}")
    
    # Test connessioni
    print("\n🔗 Test connessioni:")
    connections = manager.test_all_connections()
    for platform, success in connections.items():
        status = "✅" if success else "❌"
        print(f"{status} {platform}")
    
    # Importa TUTTI i dati disponibili (senza limiti temporali)
    print("\n📊 Importazione TUTTI i dati disponibili...")
    data = manager.import_all_data()  # Uses default (3650 days = ~10 years)
    
    # Mostra risultati
    print("\n📈 Risultati importazione:")
    for platform, df in data.items():
        if df is not None:
            print(f"✅ {platform}: {len(df)} righe, {len(df.columns)} colonne")
        else:
            print(f"❌ {platform}: importazione fallita")
    
    # Riassunto
    print("\n📋 Riassunto:")
    summary = manager.get_import_summary()
    print(f"Piattaforme: {summary['successful_imports']}/{summary['total_platforms']}")
    print(f"Righe totali: {summary['total_rows_imported']}")
    print(f"Tasso successo: {summary['success_rate']:.1f}%")
    
    return data


if __name__ == "__main__":
    demo_api_manager()
