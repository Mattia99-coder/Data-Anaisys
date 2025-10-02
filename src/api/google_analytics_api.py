"""
Modulo per l'integrazione con Google Analytics Reporting API.
Permette l'importazione automatica di dati di web analytics.
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from ..config import get_config

logger = logging.getLogger(__name__)

# Prova ad importare le librerie Google Analytics
try:
    from google.analytics.data_v1beta import BetaAnalyticsDataClient
    from google.analytics.data_v1beta.types import DateRange, Dimension, Metric, RunReportRequest
    from google.oauth2.credentials import Credentials
    from google.oauth2 import service_account
    GOOGLE_ANALYTICS_AVAILABLE = True
except ImportError:
    logger.warning("Librerie Google Analytics non disponibili - usando dati simulati")
    GOOGLE_ANALYTICS_AVAILABLE = False

class GoogleAnalyticsAPI:
    """Client per Google Analytics Reporting API v4."""
    
    def __init__(self, property_id: Optional[str] = None, credentials_path: Optional[str] = None):
        """
        Inizializza il client Google Analytics.
        
        Args:
            property_id: ID della proprietà GA4
            credentials_path: Percorso file credenziali JSON
        """
        self.config = get_config()
        self.property_id = property_id or self.config.get('api.google_analytics.property_id')
        self.credentials_path = credentials_path or self.config.get('api.google_analytics.credentials_path')
        self.enabled = self.config.get('api.google_analytics.enabled', False)
        
        self.client = None
        
        if GOOGLE_ANALYTICS_AVAILABLE and self.is_configured():
            try:
                self._initialize_client()
            except Exception as e:
                logger.error(f"Errore inizializzazione Google Analytics client: {e}")
        
        if not self.property_id:
            logger.warning("Google Analytics property ID non configurato")
    
    def is_configured(self) -> bool:
        """Verifica se l'API è configurata correttamente."""
        if not (self.property_id and self.enabled and GOOGLE_ANALYTICS_AVAILABLE):
            return False
        
        # Verifica anche che il file delle credenziali esista
        if self.credentials_path:
            import os
            if not os.path.isabs(self.credentials_path):
                # Se il percorso è relativo, costruisce dal root del progetto
                current_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
                credentials_path = os.path.join(current_dir, self.credentials_path)
            else:
                credentials_path = self.credentials_path
            
            return os.path.exists(credentials_path)
        
        return False
    
    def _initialize_client(self):
        """Inizializza il client Google Analytics."""
        import os
        
        try:
            if self.credentials_path:
                # Costruisci il percorso assoluto se necessario
                if not os.path.isabs(self.credentials_path):
                    # Se il percorso è relativo, costruisce dal root del progetto
                    current_dir = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
                    credentials_path = os.path.join(current_dir, self.credentials_path)
                else:
                    credentials_path = self.credentials_path
                
                # Verifica che il file esista
                if not os.path.exists(credentials_path):
                    logger.error(f"File credenziali Google Analytics non trovato: {credentials_path}")
                    logger.info("💡 Suggerimento: Posiziona il file JSON delle credenziali nella cartella 'config/'")
                    logger.info("💡 Oppure aggiorna il percorso in config/config.yaml")
                    self.client = None
                    return
                
                # Usa service account
                credentials = service_account.Credentials.from_service_account_file(
                    credentials_path
                )
                self.client = BetaAnalyticsDataClient(credentials=credentials)
                logger.info(f"Client Google Analytics inizializzato con credenziali: {credentials_path}")
            else:
                # Usa default credentials
                self.client = BetaAnalyticsDataClient()
                logger.info("Client Google Analytics inizializzato con credenziali di default")
                
        except Exception as e:
            logger.error(f"Errore inizializzazione client GA: {e}")
            if "No such file or directory" in str(e):
                logger.info("💡 Verifica che il file delle credenziali Google Analytics sia nel percorso corretto")
                logger.info(f"💡 Percorso attuale configurato: {self.credentials_path}")
            self.client = None
    
    def get_basic_metrics(self, days: int = 3650) -> Optional[pd.DataFrame]:
        """
        Ottiene metriche base di Google Analytics.
        
        Args:
            days: Giorni di dati da recuperare (default: 3650 = ~10 anni per tutti i dati)
            
        Returns:
            DataFrame con metriche base
        """
        if not self.is_configured() or self.client is None:
            logger.warning("Google Analytics non configurato - nessun dato reale disponibile")
            return None  # No simulated data, only real data
        
        try:
            # Calcola la data di inizio, ma non andare prima del 15 agosto 2015 (quando GA4 era disponibile)
            earliest_date = datetime(2015, 8, 15)  # GA4 availability date
            requested_start = datetime.now() - timedelta(days=min(days, 3650))
            start_date = max(earliest_date, requested_start).strftime('%Y-%m-%d')
            end_date = datetime.now().strftime('%Y-%m-%d')
            
            logger.info(f"Recupero dati Google Analytics dal {start_date} al {end_date}")
            
            request = RunReportRequest(
                property=f"properties/{self.property_id}",
                date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
                dimensions=[Dimension(name="date")],
                metrics=[
                    Metric(name="sessions"),
                    Metric(name="totalUsers"),
                    Metric(name="screenPageViews"),
                    Metric(name="bounceRate"),
                    Metric(name="averageSessionDuration"),
                    Metric(name="conversions")
                ]
            )
            
            response = self.client.run_report(request=request)
            
            # Processa risposta
            data = []
            for row in response.rows:
                date_value = row.dimension_values[0].value
                date_obj = datetime.strptime(date_value, '%Y%m%d').date()
                
                metrics_values = {}
                for i, metric in enumerate(response.metric_headers):
                    metric_name = metric.name
                    metric_value = row.metric_values[i].value
                    
                    # Converti valori numerici
                    try:
                        if metric_name in ['bounceRate', 'averageSessionDuration']:
                            metrics_values[metric_name] = float(metric_value)
                        else:
                            metrics_values[metric_name] = int(float(metric_value))
                    except ValueError:
                        metrics_values[metric_name] = 0
                
                data.append({
                    'Date': date_obj,
                    'Sessions': metrics_values.get('sessions', 0),
                    'Users': metrics_values.get('totalUsers', 0),
                    'Page_Views': metrics_values.get('screenPageViews', 0),
                    'Bounce_Rate': metrics_values.get('bounceRate', 0),
                    'Session_Duration': metrics_values.get('averageSessionDuration', 0),
                    'Conversions': metrics_values.get('conversions', 0)
                })
            
            df = pd.DataFrame(data)
            logger.info(f"Recuperati {len(df)} giorni di dati Google Analytics")
            
            return df
            
        except Exception as e:
            logger.error(f"Errore recupero dati Google Analytics: {e}")
            return None  # No simulated data fallback, only real data
    
    def get_traffic_sources(self, days: int = 3650) -> Optional[pd.DataFrame]:
        """
        Ottiene dati sulle sorgenti di traffico.
        
        Args:
            days: Giorni di dati da recuperare (default: 3650 = ~10 anni per tutti i dati)
            
        Returns:
            DataFrame con sorgenti traffico
        """
        if not self.is_configured() or self.client is None:
            logger.warning("Google Analytics non configurato")
            return None
        
        try:
            # Calcola la data di inizio, ma non andare prima del 15 agosto 2015 (quando GA4 era disponibile)
            earliest_date = datetime(2015, 8, 15)  # GA4 availability date
            requested_start = datetime.now() - timedelta(days=min(days, 3650))
            start_date = max(earliest_date, requested_start).strftime('%Y-%m-%d')
            end_date = datetime.now().strftime('%Y-%m-%d')
            
            request = RunReportRequest(
                property=f"properties/{self.property_id}",
                date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
                dimensions=[
                    Dimension(name="date"),
                    Dimension(name="sessionSource")
                ],
                metrics=[
                    Metric(name="sessions"),
                    Metric(name="totalUsers")
                ]
            )
            
            response = self.client.run_report(request=request)
            
            # Processa risposta per sorgenti traffico
            data = []
            for row in response.rows:
                date_value = row.dimension_values[0].value
                source = row.dimension_values[1].value
                date_obj = datetime.strptime(date_value, '%Y%m%d').date()
                
                sessions = int(float(row.metric_values[0].value))
                users = int(float(row.metric_values[1].value))
                
                data.append({
                    'Date': date_obj,
                    'Source': source,
                    'Sessions': sessions,
                    'Users': users
                })
            
            df = pd.DataFrame(data)
            
            # Aggrega per data (somma tutte le sorgenti)
            daily_df = df.groupby('Date').agg({
                'Sessions': 'sum',
                'Users': 'sum'
            }).reset_index()
            
            return daily_df
            
        except Exception as e:
            logger.error(f"Errore recupero sorgenti traffico: {e}")
            return None
    
    def get_complete_data(self, days: int = 3650) -> Optional[pd.DataFrame]:
        """
        Ottiene dataset completo Google Analytics.
        
        Args:
            days: Giorni di dati da recuperare (default: 3650 = ~10 anni per tutti i dati)
            
        Returns:
            DataFrame completo con tutte le metriche
        """
        logger.info(f"Recupero TUTTI i dati Google Analytics disponibili ({days} giorni)...")
        
        # Recupera metriche base
        base_data = self.get_basic_metrics(days)
        if base_data is None:
            logger.error("Impossibile recuperare dati base Google Analytics")
            return None
        
        # Recupera sorgenti traffico se API configurata
        if self.is_configured() and self.client:
            traffic_data = self.get_traffic_sources(days)
            if traffic_data is not None:
                # Merge con dati traffico (se disponibili)
                base_data = pd.merge(
                    base_data,
                    traffic_data,
                    on='Date',
                    how='left',
                    suffixes=('', '_traffic')
                )
                
                # Usa dati traffico se disponibili, altrimenti mantieni base
                for col in ['Sessions', 'Users']:
                    traffic_col = f'{col}_traffic'
                    if traffic_col in base_data.columns:
                        base_data[col] = base_data[traffic_col].fillna(base_data[col])
                        base_data = base_data.drop(columns=[traffic_col])
        
        logger.info(f"Dataset Google Analytics completo: {len(base_data)} righe, {len(base_data.columns)} colonne")
        return base_data
    
    def test_connection(self) -> bool:
        """
        Testa la connessione a Google Analytics.
        
        Returns:
            True se la connessione è OK
        """
        if not self.is_configured():
            logger.warning("Google Analytics non configurato")
            return False
        
        try:
            # Test con query minima
            test_data = self.get_basic_metrics(1)
            if test_data is not None and len(test_data) > 0:
                logger.info("Connessione Google Analytics OK")
                return True
            else:
                logger.error("Errore test connessione Google Analytics")
                return False
                
        except Exception as e:
            logger.error(f"Errore test connessione Google Analytics: {e}")
            return False


def test_google_analytics_api():
    """Test della connessione Google Analytics API."""
    api = GoogleAnalyticsAPI()
    
    print("🔍 Test Google Analytics API...")
    print(f"Configurata: {api.is_configured()}")
    print(f"Librerie disponibili: {GOOGLE_ANALYTICS_AVAILABLE}")
    
    if api.is_configured():
        if api.test_connection():
            print("✅ Connessione OK")
        else:
            print("❌ Errore connessione")
    else:
        print("⚠️ API non configurata - usando dati simulati")
    
    # Test recupero dati
    data = api.get_complete_data(7)
    if data is not None:
        print(f"✅ Dati recuperati: {len(data)} righe")
        print("Colonne:", list(data.columns))
        print("\nSample data:")
        print(data.head(3))
    else:
        print("❌ Errore recupero dati")


if __name__ == "__main__":
    test_google_analytics_api()
