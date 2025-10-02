"""
Modulo per la gestione dei dati Google Analytics.
Implementa l'importazione, pulizia e normalizzazione dei dati GA.
Supporta sia caricamento da CSV che integrazione con GA4 API.
"""

import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
import logging
from .ga4_api_client import GA4ApiClient

logger = logging.getLogger(__name__)


class GoogleAnalyticsData:
    """Classe per gestire i dati Google Analytics."""
    
    def __init__(self):
        self.data = None
        self.raw_data = None
        self.source_medium_data = None  # NEW: Store detailed source/medium data
        self.required_columns = [
            'Date', 'Users'
        ]
        # Integrazione GA4 API
        self.ga4_client = GA4ApiClient()
        self.api_enabled = False
    
    def load_from_csv(self, file_path: str, encoding: str = 'utf-8') -> pd.DataFrame:
        """
        Carica i dati Google Analytics da file CSV.
        
        Args:
            file_path: Percorso del file CSV
            encoding: Encoding del file (default: utf-8)
            
        Returns:
            DataFrame con i dati caricati
            
        Raises:
            FileNotFoundError: Se il file non esiste
            ValueError: Se le colonne richieste non sono presenti
        """
        try:
            logger.info(f"Caricamento dati Google Analytics da: {file_path}")
            
            # Prova diversi encoding se quello di default fallisce
            encodings = [encoding, 'latin-1', 'cp1252', 'iso-8859-1']
            
            for enc in encodings:
                try:
                    self.raw_data = pd.read_csv(file_path, encoding=enc)
                    break
                except UnicodeDecodeError:
                    continue
            else:
                raise ValueError(f"Impossibile leggere il file con gli encoding testati")
            
            # Verifica presenza colonne richieste
            missing_cols = set(self.required_columns) - set(self.raw_data.columns)
            if missing_cols:
                raise ValueError(f"Colonne mancanti: {missing_cols}")
            
            logger.info(f"Dati caricati: {len(self.raw_data)} righe, {len(self.raw_data.columns)} colonne")
            return self.raw_data.copy()
            
        except Exception as e:
            logger.error(f"Errore nel caricamento dati Google Analytics: {e}")
            raise
    
    def clean_and_normalize(self, data: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """
        Pulisce e normalizza i dati Google Analytics.
        
        Args:
            data: DataFrame da pulire (se None, usa self.raw_data)
            
        Returns:
            DataFrame pulito e normalizzato
        """
        if data is None:
            data = self.raw_data.copy()
        
        if data is None:
            raise ValueError("Nessun dato da pulire. Caricare prima i dati.")
        
        logger.info("Pulizia e normalizzazione dati Google Analytics...")
        
        df = data.copy()
        
        # Normalizzazione date
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        
        # Rimozione righe con date invalid
        df = df.dropna(subset=['Date'])
        
        # Conversione colonne numeriche
        numeric_columns = ['Users', 'Sessions', 'Pageviews', 'Link_Clicks', 'Conversions']
        for col in numeric_columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        
        # Normalizzazione Source_Medium
        df['Source_Medium'] = df['Source_Medium'].astype(str).str.lower().str.strip()
        
        # Rimozione duplicati
        df = df.drop_duplicates(subset=['Date', 'Source_Medium'])
        
        # Ordinamento per data
        df = df.sort_values('Date').reset_index(drop=True)
        
        # Calcolo metriche derivate
        df['Bounce_Rate'] = self._calculate_bounce_rate(df)
        df['Pages_Per_Session'] = self._calculate_pages_per_session(df)
        df['Conversion_Rate'] = self._calculate_conversion_rate(df)
        df['CTR_GA'] = self._calculate_ctr_ga(df)
        
        self.data = df
        logger.info(f"Dati puliti: {len(df)} righe mantenute")
        
        return df
    
    def _calculate_bounce_rate(self, df: pd.DataFrame) -> pd.Series:
        """Calcola il bounce rate stimato."""
        # Stima bounce rate basata su Sessions/Users ratio
        # Più alto il rapporto, più basso il bounce rate stimato
        sessions_per_user = df['Sessions'] / df['Users'].replace(0, np.nan)
        # Bounce rate stimato: 100 - (sessions_per_user - 1) * 50, capped tra 0 e 100
        bounce_rate = 100 - ((sessions_per_user - 1) * 50)
        bounce_rate = bounce_rate.clip(0, 100).fillna(50)  # Default 50% se non calcolabile
        return bounce_rate
    
    def _calculate_pages_per_session(self, df: pd.DataFrame) -> pd.Series:
        """Calcola le pagine per sessione."""
        # Pages per session = Pageviews / Sessions
        pages_per_session = df['Pageviews'] / df['Sessions'].replace(0, np.nan)
        return pages_per_session.fillna(0)
    
    def _calculate_conversion_rate(self, df: pd.DataFrame) -> pd.Series:
        """Calcola il conversion rate."""
        # Conversion Rate = Conversions / Sessions * 100
        conversion_rate = df['Conversions'] / df['Sessions'].replace(0, np.nan) * 100
        return conversion_rate.fillna(0)
    
    def _calculate_ctr_ga(self, df: pd.DataFrame) -> pd.Series:
        """Calcola il CTR per Google Analytics."""
        # CTR = Link_Clicks / Sessions * 100
        ctr = df['Link_Clicks'] / df['Sessions'].replace(0, np.nan) * 100
        return ctr.fillna(0)
    
    def aggregate_by_period(self, period: str = 'D') -> pd.DataFrame:
        """
        Aggrega i dati per periodo.
        
        Args:
            period: Periodo di aggregazione ('D'=giornaliero, 'W'=settimanale, 'M'=mensile)
            
        Returns:
            DataFrame aggregato
        """
        if self.data is None:
            raise ValueError("Nessun dato disponibile. Pulire prima i dati.")
        
        logger.info(f"Aggregazione dati Google Analytics per periodo: {period}")
        
        # Aggregazione numerica
        agg_dict = {
            'Users': 'sum',
            'Sessions': 'sum',
            'Pageviews': 'sum',
            'Link_Clicks': 'sum',
            'Conversions': 'sum'
        }
        
        aggregated = self.data.groupby(pd.Grouper(key='Date', freq=period)).agg(agg_dict)
        aggregated = aggregated.reset_index()
        
        # Ricalcolo metriche aggregate
        aggregated['Bounce_Rate'] = self._calculate_bounce_rate(aggregated)
        aggregated['Pages_Per_Session'] = self._calculate_pages_per_session(aggregated)
        aggregated['Conversion_Rate'] = self._calculate_conversion_rate(aggregated)
        aggregated['CTR_GA'] = self._calculate_ctr_ga(aggregated)
        
        return aggregated
    
    def aggregate_by_source_medium(self) -> pd.DataFrame:
        """
        Aggrega i dati per Source/Medium.
        
        Returns:
            DataFrame aggregato per sorgente/mezzo
        """
        if self.data is None:
            raise ValueError("Nessun dato disponibile.")
        
        logger.info("Aggregazione dati per Source/Medium")
        
        agg_dict = {
            'Users': 'sum',
            'Sessions': 'sum',
            'Pageviews': 'sum',
            'Link_Clicks': 'sum',
            'Conversions': 'sum'
        }
        
        aggregated = self.data.groupby('Source_Medium').agg(agg_dict).reset_index()
        
        # Calcolo percentuali
        total_sessions = aggregated['Sessions'].sum()
        aggregated['Sessions_Percentage'] = (aggregated['Sessions'] / total_sessions * 100).round(2)
        
        # Ricalcolo metriche
        aggregated['Conversion_Rate'] = self._calculate_conversion_rate(aggregated)
        aggregated['CTR_GA'] = self._calculate_ctr_ga(aggregated)
        
        return aggregated.sort_values('Sessions', ascending=False)
    
    def get_summary_stats(self) -> Dict[str, Any]:
        """
        Restituisce statistiche descrittive.
        
        Returns:
            Dizionario con statistiche descrittive
        """
        if self.data is None:
            raise ValueError("Nessun dato disponibile.")
        
        # Top sources/mediums
        top_sources = self.aggregate_by_source_medium().head(5)
        
        stats = {
            'total_records': len(self.data),
            'date_range': {
                'start': self.data['Date'].min(),
                'end': self.data['Date'].max()
            },
            'metrics': {
                'total_users': self.data['Users'].sum(),
                'total_sessions': self.data['Sessions'].sum(),
                'total_pageviews': self.data['Pageviews'].sum(),
                'total_link_clicks': self.data['Link_Clicks'].sum(),
                'total_conversions': self.data['Conversions'].sum(),
                'avg_conversion_rate': self.data['Conversion_Rate'].mean(),
                'avg_pages_per_session': self.data['Pages_Per_Session'].mean(),
                'avg_bounce_rate': self.data['Bounce_Rate'].mean()
            },
            'top_sources': top_sources.to_dict('records'),
            'descriptive_stats': self.data[['Users', 'Sessions', 'Pageviews', 'Link_Clicks', 'Conversions']].describe()
        }
        
        return stats
    
    def setup_ga4_api(self, credentials_path: str = None, property_id: str = None) -> bool:
        """
        Configura la connessione GA4 API usando le configurazioni dal config.yaml.
        
        Args:
            credentials_path: Percorso al file JSON delle credenziali (opzionale, usa config se non fornito)
            property_id: ID della proprietà GA4 (opzionale, usa config se non fornito)
            
        Returns:
            bool: True se la configurazione è riuscita
        """
        try:
            from ..config import get_config
            config = get_config()
            
            print("🔧 GA4 setup_ga4_api starting...")
            
            # Usa valori dal config se non forniti
            if credentials_path is None:
                credentials_path = config.get('api.google_analytics.credentials_path')
            if property_id is None:
                property_id = str(config.get('api.google_analytics.property_id'))
            
            print(f"🔍 Setup - credentials_path: {credentials_path}")
            print(f"🔍 Setup - property_id: {property_id}")
            
            # Verifica che i valori siano disponibili
            if not credentials_path or not property_id:
                print("❌ Configurazione GA4 API non trovata nel config.yaml")
                return False
                
            # Verifica che il file delle credenziali esista
            if not os.path.exists(credentials_path):
                print(f"❌ File credenziali GA4 non trovato: {credentials_path}")
                return False
            
            print(f"✅ Creating GA4ApiClient with credentials: {credentials_path}")
            self.ga4_client = GA4ApiClient()
            success = self.ga4_client.authenticate(credentials_path, property_id)
            
            if success:
                self.api_enabled = True  # Abilita l'API dopo l'autenticazione riuscita
                print(f"✅ GA4 API configurata automaticamente (Property ID: {property_id})")
                return True
            else:
                self.api_enabled = False
                print("❌ GA4 API authentication failed")
                return False
        except Exception as e:
            print(f"❌ Errore configurazione GA4 API: {e}")
            return False
    
    def load_from_ga4_api(self, 
                         start_date: str, 
                         end_date: str,
                         property_id: str = None) -> Optional[pd.DataFrame]:
        """
        Carica i dati direttamente da GA4 API.
        
        Args:
            start_date: Data di inizio (formato: YYYY-MM-DD)
            end_date: Data di fine (formato: YYYY-MM-DD)
            property_id: ID della proprietà GA4 (opzionale se già configurato)
            
        Returns:
            DataFrame con i dati caricati da API
        """
        if not self.api_enabled:
            logger.error("❌ GA4 API non configurata. Usare setup_ga4_api() prima.")
            print(f"🔍 Debug - api_enabled: {self.api_enabled}")
            print(f"🔍 Debug - ga4_client: {self.ga4_client}")
            return None
        
        try:
            # Recupera dati aggregati da API
            api_data = self.ga4_client.get_users_by_channel(start_date, end_date, property_id)
            
            # Recupera anche dati source/medium dettagliati
            source_medium_data = self.ga4_client.get_source_medium_data(start_date, end_date, property_id)
            
            if api_data is not None and not api_data.empty:
                # Adatta i dati al formato interno
                self.raw_data = self._adapt_api_data_format(api_data)
                self.data = self.clean_and_normalize(self.raw_data)
                
                # Store detailed source/medium data for popup functionality
                if source_medium_data is not None and not source_medium_data.empty:
                    self.source_medium_data = source_medium_data
                    logger.info(f"✅ Dati source/medium caricati: {len(source_medium_data)} record")
                else:
                    logger.warning("⚠️ Nessun dato source/medium ricevuto")
                    self.source_medium_data = None
                
                logger.info(f"✅ Dati GA4 API caricati: {len(self.data)} righe")
                return self.data.copy()
            else:
                logger.warning("⚠️ Nessun dato ricevuto da GA4 API")
                return None
                
        except Exception as e:
            logger.error(f"❌ Errore caricamento da GA4 API: {e}")
            return None
    
    def _adapt_api_data_format(self, api_data: pd.DataFrame) -> pd.DataFrame:
        """
        Adatta i dati dell'API al formato interno atteso.
        
        Args:
            api_data: DataFrame con dati da GA4 API
            
        Returns:
            DataFrame nel formato interno
        """
        try:
            # I dati da API hanno questo formato:
            # Date, Total_Users, Organic_Search, Organic_Social, Direct, Referral
            
            adapted_data = []
            
            for _, row in api_data.iterrows():
                # Crea righe separate per ogni canale con utenti > 0
                date = row['Date']
                
                # Canali e i loro valori
                channels = {
                    'Organic Search': row['Organic_Search'],
                    'Organic Social': row['Organic_Social'], 
                    'Direct': row['Direct'],
                    'Referral': row['Referral']
                }
                
                for channel, users in channels.items():
                    if users > 0:  # Solo se ci sono utenti per questo canale
                        adapted_data.append({
                            'Date': date,
                            'Users': users,
                            'Source_Medium': channel,
                            # Aggiungi campi fittizi per compatibilità
                            'Sessions': users,  # Approssimazione
                            'Pageviews': users * 2,  # Stima
                            'Link_Clicks': users // 10 if users >= 10 else 0,
                            'Conversions': users // 100 if users >= 100 else 0
                        })
            
            if not adapted_data:
                # Se non ci sono dati per canali specifici, crea almeno una riga con totali
                for _, row in api_data.iterrows():
                    adapted_data.append({
                        'Date': row['Date'],
                        'Users': row['Total_Users'],
                        'Source_Medium': 'Direct',  # Default
                        'Sessions': row['Total_Users'],
                        'Pageviews': row['Total_Users'] * 2,
                        'Link_Clicks': row['Total_Users'] // 10 if row['Total_Users'] >= 10 else 0,
                        'Conversions': row['Total_Users'] // 100 if row['Total_Users'] >= 100 else 0
                    })
            
            adapted_df = pd.DataFrame(adapted_data)
            logger.info(f"✅ Dati API adattati: {len(adapted_df)} righe create")
            return adapted_df
            
        except Exception as e:
            logger.error(f"❌ Errore adattamento dati API: {e}")
            return pd.DataFrame()
    
    def test_ga4_connection(self, property_id: str = None) -> bool:
        """
        Testa la connessione a GA4 API.
        
        Args:
            property_id: ID della proprietà GA4 da testare
            
        Returns:
            bool: True se la connessione funziona
        """
        if not self.api_enabled:
            logger.error("❌ GA4 API non configurata")
            return False
        
        return self.ga4_client.test_connection(property_id)
    
    def get_available_ga4_channels(self, property_id: str = None) -> list:
        """
        Recupera l'elenco dei canali disponibili in GA4.
        
        Args:
            property_id: ID della proprietà GA4
            
        Returns:
            Lista dei canali disponibili
        """
        if not self.api_enabled:
            logger.error("❌ GA4 API non configurata")
            return []
        
        return self.ga4_client.get_available_channels(property_id=property_id)
    
    def export_to_csv(self, file_path: str) -> None:
        """
        Esporta i dati puliti in CSV.
        
        Args:
            file_path: Percorso del file di output
        """
        if self.data is None:
            raise ValueError("Nessun dato da esportare.")
        
        self.data.to_csv(file_path, index=False)
        logger.info(f"Dati Google Analytics esportati in: {file_path}")
    
    def get_source_medium_for_date(self, target_date: str) -> pd.DataFrame:
        """
        Recupera i dati source/medium dettagliati per una data specifica.
        
        Args:
            target_date: Data nel formato DD/MM/YYYY
            
        Returns:
            DataFrame con dati source/medium per la data specifica
        """
        if self.source_medium_data is None or self.source_medium_data.empty:
            logger.warning("⚠️ Nessun dato source/medium disponibile")
            return pd.DataFrame()
        
        try:
            # Filter data for the specific date
            filtered_data = self.source_medium_data[self.source_medium_data['Date'] == target_date]
            
            if not filtered_data.empty:
                logger.info(f"✅ Trovati {len(filtered_data)} record source/medium per {target_date}")
                return filtered_data
            else:
                logger.warning(f"⚠️ Nessun dato source/medium trovato per {target_date}")
                return pd.DataFrame()
                
        except Exception as e:
            logger.error(f"❌ Errore recupero dati source/medium per {target_date}: {e}")
            return pd.DataFrame()
