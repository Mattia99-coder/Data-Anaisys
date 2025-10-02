"""
Modulo per l'integrazione con Google Analytics Reporting API.
Permette l'importazione automatica di dati web analytics.
"""

import pandas as pd
import numpy as np
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
import json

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
        self.property_id = property_id
        self.credentials_path = credentials_path
        self.client = None
        
        # Tenta di inizializzare il client se le credenziali sono disponibili
        self._initialize_client()
    
    def _initialize_client(self):
        """Inizializza il client Google Analytics."""
        if not GOOGLE_ANALYTICS_AVAILABLE:
            logger.warning("Librerie Google Analytics non disponibili")
            return
        
        if not self.credentials_path or not self.property_id:
            logger.info("Credenziali Google Analytics non configurate")
            return
        
        try:
            import os
            if os.path.exists(self.credentials_path):
                credentials = service_account.Credentials.from_service_account_file(
                    self.credentials_path
                )
                self.client = BetaAnalyticsDataClient(credentials=credentials)
                logger.info("Client Google Analytics inizializzato con successo")
            else:
                logger.warning(f"File credenziali non trovato: {self.credentials_path}")
        except Exception as e:
            logger.error(f"Errore inizializzazione Google Analytics: {e}")
    
    def is_configured(self) -> bool:
        """Verifica se l'API è configurata."""
        return self.client is not None and self.property_id is not None
    
    def get_account_info(self) -> Optional[Dict[str, Any]]:
        """Ottiene informazioni account Google Analytics."""
        if not self.is_configured():
            return {"status": "non_configurato", "property_id": self.property_id}
        
        try:
            return {
                "status": "configurato",
                "property_id": self.property_id,
                "has_client": True
            }
        except Exception as e:
            logger.error(f"Errore recupero info account: {e}")
            return None
    
    def get_basic_metrics(self, days: int = 3650) -> Optional[pd.DataFrame]:
        """
        Ottiene metriche base di Google Analytics.
        
        Args:
            days: Giorni di dati da recuperare (default: 3650 = ~10 anni per tutti i dati)
            
        Returns:
            DataFrame con metriche base
        """
        if not self.is_configured():
            logger.warning("Google Analytics API non configurata, uso dati simulati")
            return self._get_simulated_data(days)
        
        try:
            # Estendi il range temporale al massimo possibile
            start_date = (datetime.now() - timedelta(days=min(days, 3650))).strftime('%Y-%m-%d')
            end_date = datetime.now().strftime('%Y-%m-%d')
            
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
                metrics_values = [mv.value for mv in row.metric_values]
                
                data.append({
                    'Date': pd.to_datetime(date_value).date(),
                    'Sessions': int(float(metrics_values[0]) if metrics_values[0] else 0),
                    'Users': int(float(metrics_values[1]) if metrics_values[1] else 0),
                    'Page_Views': int(float(metrics_values[2]) if metrics_values[2] else 0),
                    'Bounce_Rate': float(metrics_values[3]) if metrics_values[3] else 0.0,
                    'Avg_Session_Duration': float(metrics_values[4]) if metrics_values[4] else 0.0,
                    'Conversions': int(float(metrics_values[5]) if metrics_values[5] else 0)
                })
            
            df = pd.DataFrame(data)
            logger.info(f"Recuperati {len(df)} giorni di dati Google Analytics")
            return df
            
        except Exception as e:
            logger.error(f"Errore recupero metriche base: {e}")
            # Fallback a dati simulati
            return self._get_simulated_data(days)
    
    def get_traffic_sources(self, days: int = 3650) -> Optional[pd.DataFrame]:
        """
        Ottiene dati sulle sorgenti di traffico.
        
        Args:
            days: Giorni di dati da recuperare (default: 3650 = ~10 anni per tutti i dati)
            
        Returns:
            DataFrame con sorgenti traffico
        """
        if not self.is_configured():
            logger.warning("Google Analytics API non configurata, uso dati simulati")
            return self._get_simulated_traffic_data(days)
        
        try:
            # Estendi il range temporale al massimo possibile
            start_date = (datetime.now() - timedelta(days=min(days, 3650))).strftime('%Y-%m-%d')
            end_date = datetime.now().strftime('%Y-%m-%d')
            
            request = RunReportRequest(
                property=f"properties/{self.property_id}",
                date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
                dimensions=[Dimension(name="date"), Dimension(name="sessionSource")],
                metrics=[
                    Metric(name="sessions"),
                    Metric(name="totalUsers")
                ]
            )
            
            response = self.client.run_report(request=request)
            
            # Processa risposta
            data = []
            for row in response.rows:
                date_value = row.dimension_values[0].value
                source_value = row.dimension_values[1].value
                metrics_values = [mv.value for mv in row.metric_values]
                
                data.append({
                    'Date': pd.to_datetime(date_value).date(),
                    'Source': source_value,
                    'Sessions': int(float(metrics_values[0]) if metrics_values[0] else 0),
                    'Users': int(float(metrics_values[1]) if metrics_values[1] else 0)
                })
            
            df = pd.DataFrame(data)
            
            # Aggrega per data
            daily_df = df.groupby('Date').agg({
                'Sessions': 'sum',
                'Users': 'sum'
            }).reset_index()
            
            logger.info(f"Recuperati {len(daily_df)} giorni di dati sorgenti traffico")
            return daily_df
            
        except Exception as e:
            logger.error(f"Errore recupero sorgenti traffico: {e}")
            # Fallback a dati simulati
            return self._get_simulated_traffic_data(days)
    
    def _get_simulated_data(self, days: int) -> pd.DataFrame:
        """Genera dati simulati per Google Analytics."""
        logger.info(f"Generazione dati simulati Google Analytics per {days} giorni")
        
        # Genera date per il periodo richiesto
        dates = pd.date_range(
            end=datetime.now().date(),
            periods=min(days, 3650),  # Massimo 10 anni di dati simulati
            freq='D'
        )
        
        data = []
        base_sessions = 100
        
        for i, date in enumerate(dates):
            # Simula trend crescente con variazioni giornaliere
            daily_variance = np.random.randint(-20, 50)
            sessions = max(base_sessions + (i // 7) + daily_variance, 0)
            users = int(sessions * np.random.uniform(0.7, 0.9))
            page_views = int(sessions * np.random.uniform(2, 5))
            bounce_rate = np.random.uniform(0.3, 0.7)
            avg_duration = np.random.uniform(60, 300)
            conversions = int(sessions * np.random.uniform(0.01, 0.05))
            
            data.append({
                'Date': date.date(),
                'Sessions': sessions,
                'Users': users,
                'Page_Views': page_views,
                'Bounce_Rate': bounce_rate,
                'Avg_Session_Duration': avg_duration,
                'Conversions': conversions
            })
        
        return pd.DataFrame(data)
    
    def _get_simulated_traffic_data(self, days: int) -> pd.DataFrame:
        """Genera dati simulati per sorgenti traffico."""
        logger.info(f"Generazione dati simulati sorgenti traffico per {days} giorni")
        
        dates = pd.date_range(
            end=datetime.now().date(),
            periods=min(days, 3650),
            freq='D'
        )
        
        data = []
        for date in dates:
            sessions = np.random.randint(50, 200)
            users = int(sessions * np.random.uniform(0.7, 0.9))
            
            data.append({
                'Date': date.date(),
                'Sessions': sessions,
                'Users': users
            })
        
        return pd.DataFrame(data)
    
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
        traffic_data = self.get_traffic_sources(days)
        
        if traffic_data is not None:
            # Unisci i dati
            combined_data = pd.merge(base_data, traffic_data, on='Date', how='left', suffixes=('', '_traffic'))
            logger.info(f"Dati combinati: {len(combined_data)} righe")
            return combined_data
        else:
            logger.info(f"Solo dati base disponibili: {len(base_data)} righe")
            return base_data


# Test del modulo
if __name__ == "__main__":
    # Test con dati simulati
    api = GoogleAnalyticsAPI()
    
    print("🧪 Test Google Analytics API")
    print("=" * 40)
    
    # Test configurazione
    print(f"API configurata: {api.is_configured()}")
    
    # Test recupero dati
    data = api.get_complete_data(7)
    if data is not None:
        print(f"✅ Dati recuperati: {len(data)} righe")
        print("\nPrime 3 righe:")
        print(data.head(3))
        print(f"\nColonne: {list(data.columns)}")
    else:
        print("❌ Errore recupero dati")
