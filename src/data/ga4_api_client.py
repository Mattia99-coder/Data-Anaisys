"""
Google Analytics 4 API Client
Modulo per l'integrazione con Google Analytics Data API v1.
Recupera dati degli utenti suddivisi per canale di acquisizione giorno per giorno.
"""

import pandas as pd
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Any
from google.analytics.data_v1beta import BetaAnalyticsDataClient
from google.analytics.data_v1beta.types import (
    RunReportRequest,
    Dimension,
    Metric,
    DateRange
)
import os

logger = logging.getLogger(__name__)


class GA4ApiClient:
    """Client per l'integrazione con Google Analytics 4 Data API."""
    
    def __init__(self):
        self.client = None
        self.property_id = None
        self.credentials = None
        
    def authenticate(self, credentials_path: str = None, property_id: str = None) -> bool:
        """
        Autentica il client con Google Analytics.
        
        Args:
            credentials_path: Percorso al file delle credenziali JSON
            property_id: ID della proprietà GA4 (formato: "properties/123456789")
            
        Returns:
            bool: True se l'autenticazione ha successo
        """
        try:
            print(f"🔧 GA4 authenticate starting...")
            print(f"🔍 credentials_path: {credentials_path}")
            print(f"🔍 property_id: {property_id}")
            
            if credentials_path and os.path.exists(credentials_path):
                # Autenticazione con service account
                print(f"✅ Setting GOOGLE_APPLICATION_CREDENTIALS: {credentials_path}")
                os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = credentials_path
                self.client = BetaAnalyticsDataClient()
                logger.info("✅ Autenticazione GA4 completata con service account")
                print("✅ BetaAnalyticsDataClient created")
            else:
                print(f"❌ Credentials file not found or not provided: {credentials_path}")
                # Tentativo di autenticazione con credenziali di default
                self.client = BetaAnalyticsDataClient()
                logger.info("✅ Autenticazione GA4 completata con credenziali di default")
            
            if property_id:
                self.property_id = property_id
                logger.info(f"✅ Property ID impostato: {property_id}")
                print(f"✅ Property ID set: {property_id}")
            
            print("✅ GA4 authentication successful")
            return True
            
        except Exception as e:
            print(f"❌ Errore autenticazione GA4: {e}")
            logger.error(f"❌ Errore autenticazione GA4: {e}")
            import traceback
            print(f"🔍 Traceback: {traceback.format_exc()}")
            return False
    
    def get_users_by_channel(self, 
                           start_date: str, 
                           end_date: str,
                           property_id: str = None) -> Optional[pd.DataFrame]:
        """
        Recupera i dati degli utenti suddivisi per canale di acquisizione.
        
        Args:
            start_date: Data di inizio (formato: YYYY-MM-DD)
            end_date: Data di fine (formato: YYYY-MM-DD)
            property_id: ID della proprietà GA4 (opzionale se già impostato)
            
        Returns:
            DataFrame con colonne: Date, Total_Users, Organic_Search, Organic_Social, Direct, Referral
        """
        if not self.client:
            logger.error("❌ Client GA4 non autenticato")
            return None
        
        property_id = property_id or self.property_id
        if not property_id:
            logger.error("❌ Property ID non specificato")
            return None
        
        # Assicurati che il property_id sia nel formato corretto
        if not property_id.startswith('properties/'):
            property_id = f"properties/{property_id}"
        
        try:
            logger.info(f"🔄 Recupero dati GA4 dal {start_date} al {end_date}")
            logger.info(f"🔍 Using property: {property_id}")
            
            # Configura la richiesta
            request = RunReportRequest(
                property=property_id,
                dimensions=[
                    Dimension(name="date"),
                    Dimension(name="sessionDefaultChannelGroup")
                ],
                metrics=[
                    Metric(name="totalUsers")
                ],
                date_ranges=[
                    DateRange(start_date=start_date, end_date=end_date)
                ],
                order_bys=[{
                    'dimension': {'dimension_name': 'date'},
                    'desc': False
                }]
            )
            
            # Esegui la richiesta
            response = self.client.run_report(request)
            
            # Processa i dati
            data = []
            
            for i, row in enumerate(response.rows):
                date_str = row.dimension_values[0].value
                channel = row.dimension_values[1].value
                users = int(row.metric_values[0].value)
                
                # Formatta la data
                try:
                    date_obj = datetime.strptime(date_str, '%Y%m%d')
                    formatted_date = date_obj.strftime('%d/%m/%Y')
                        
                except Exception as e:
                    formatted_date = date_str
                    logger.warning(f"❌ Date formatting error for '{date_str}': {e}")
                
                data.append({
                    'Date': formatted_date,
                    'Channel': channel,
                    'Users': users
                })
            
            if not data:
                logger.warning("⚠️ Nessun dato ricevuto da GA4")
                return pd.DataFrame()
            
            # Crea DataFrame
            df = pd.DataFrame(data)
            
            # DEBUG: Log dei canali unici ricevuti da GA4
            unique_channels = df['Channel'].unique() if not df.empty else []
            logger.info(f"🔍 GA4 Channels found: {sorted(unique_channels)}")
            
            # DEBUG: Log del totale utenti per canale
            if not df.empty:
                channel_totals = df.groupby('Channel')['Users'].sum().sort_values(ascending=False)
                logger.info(f"🔍 GA4 Channel totals:")
                for channel, total in channel_totals.items():
                    logger.info(f"  📊 {channel}: {total:,} users")
            
            # Trasforma i dati in formato richiesto
            result_df = self._transform_channel_data(df)
            
            logger.info(f"✅ Recuperati dati GA4: {len(result_df)} giorni")
            return result_df
            
        except Exception as e:
            logger.error(f"❌ Errore recupero dati GA4: {e}")
            return None
    
    def _transform_channel_data(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Trasforma i dati dei canali nel formato richiesto.
        
        Args:
            df: DataFrame con colonne Date, Channel, Users
            
        Returns:
            DataFrame con colonne: Date, Total_Users, Organic_Search, Organic_Social, Direct, Referral
        """
        try:
            # Mappatura dei canali GA4 alle nostre categorie
            # IMPORTANT: GA4 uses lowercase format based on log analysis
            channel_mapping = {
                'organic search': 'Organic_Search',    # GA4 format: lowercase
                'organic social': 'Organic_Social',    # GA4 format: lowercase
                'direct': 'Direct',                     # GA4 format: lowercase
                'referral': 'Referral',                # GA4 format: lowercase
                'paid search': 'Organic_Search',       # Includiamo anche nel search
                'paid social': 'Organic_Social',       # Includiamo anche nel social
                'email': 'Direct',                     # Email viene considerato direct
                'display': 'Referral',                 # Display viene considerato referral
                'affiliate': 'Referral',               # Affiliate viene considerato referral
                'other': 'Direct',                     # Altri canali vengono considerati direct
                # Legacy mapping for potential uppercase variants
                'Organic Search': 'Organic_Search',
                'Organic Social': 'Organic_Social', 
                'Direct': 'Direct',
                'Referral': 'Referral',
                'Paid Search': 'Organic_Search',
                'Paid Social': 'Organic_Social',
                'Email': 'Direct',
                'Display': 'Referral',
                'Affiliate': 'Referral',
                'Other': 'Direct'
            }
            
            # Mappa i canali
            df['Mapped_Channel'] = df['Channel'].map(channel_mapping).fillna('Direct')
            
            # DEBUG: Log della mappatura dei canali
            logger.info(f"🔍 Channel mapping results:")
            mapping_results = df.groupby(['Channel', 'Mapped_Channel'])['Users'].sum().reset_index()
            for _, row in mapping_results.iterrows():
                logger.info(f"  📍 '{row['Channel']}' → '{row['Mapped_Channel']}': {row['Users']:,} users")
            
            # DEBUG: Log dei totali per canale mappato
            mapped_totals = df.groupby('Mapped_Channel')['Users'].sum().sort_values(ascending=False)
            logger.info(f"🔍 Mapped channel totals:")
            for channel, total in mapped_totals.items():
                logger.info(f"  📊 {channel}: {total:,} users")
            
            # CRITICAL FIX: Convert date strings to datetime before groupby to maintain chronological order
            # Pandas groupby sorts string dates alphabetically, not chronologically
            df['Date_dt'] = pd.to_datetime(df['Date'], format='%d/%m/%Y')
            
            # Raggruppa per data (datetime) e canale mappato
            grouped = df.groupby(['Date_dt', 'Mapped_Channel'])['Users'].sum().reset_index()
            
            # Convert datetime back to string format AFTER groupby
            grouped['Date'] = grouped['Date_dt'].dt.strftime('%d/%m/%Y')
            grouped = grouped.drop('Date_dt', axis=1)  # Remove the datetime column
            
            # Sort by date to ensure chronological order
            grouped['Date_for_sort'] = pd.to_datetime(grouped['Date'], format='%d/%m/%Y')
            grouped = grouped.sort_values('Date_for_sort').drop('Date_for_sort', axis=1).reset_index(drop=True)
            
            # Pivot per ottenere una colonna per ogni canale
            pivot_df = grouped.pivot(index='Date', columns='Mapped_Channel', values='Users').fillna(0)
            
            # CRITICAL FIX: Pivot also sorts index alphabetically, need to re-sort chronologically
            # Convert index (dates) to datetime for proper sorting
            pivot_df.index = pd.to_datetime(pivot_df.index, format='%d/%m/%Y')
            pivot_df = pivot_df.sort_index()  # Sort by datetime index
            
            # Convert index back to string format
            pivot_df.index = pivot_df.index.strftime('%d/%m/%Y')
            
            # Assicurati che tutte le colonne richieste siano presenti
            required_columns = ['Organic_Search', 'Organic_Social', 'Direct', 'Referral']
            for col in required_columns:
                if col not in pivot_df.columns:
                    pivot_df[col] = 0
            
            # Calcola il totale degli utenti
            pivot_df['Total_Users'] = pivot_df[required_columns].sum(axis=1)
            
            # Reset index per avere Date come colonna
            result_df = pivot_df.reset_index()
            
            # Riordina le colonne
            column_order = ['Date', 'Total_Users', 'Organic_Search', 'Organic_Social', 'Direct', 'Referral']
            result_df = result_df[column_order]
            
            # Converti a int
            numeric_columns = ['Total_Users', 'Organic_Search', 'Organic_Social', 'Direct', 'Referral']
            for col in numeric_columns:
                result_df[col] = result_df[col].astype(int)
            
            return result_df
            
        except Exception as e:
            logger.error(f"❌ Errore trasformazione dati canali: {e}")
            return pd.DataFrame()
    
    def get_source_medium_data(self, start_date: str, end_date: str, property_id: str = None) -> pd.DataFrame:
        """
        Recupera dati dettagliati Source/Medium da GA4.
        
        Args:
            start_date: Data di inizio (YYYY-MM-DD)
            end_date: Data di fine (YYYY-MM-DD)
            property_id: ID della proprietà GA4
            
        Returns:
            pd.DataFrame: DataFrame con dati Source/Medium dettagliati
        """
        if not self.client:
            logger.error("❌ Client GA4 non autenticato")
            return pd.DataFrame()
        
        if not property_id:
            property_id = self.property_id
        
        if not property_id.startswith('properties/'):
            property_id = f"properties/{property_id}"
        
        try:
            logger.info(f"🔄 Recupero dati Source/Medium GA4 dal {start_date} al {end_date}")
            logger.info(f"🔍 Using property: {property_id}")
            
            # Configura la richiesta per dati source/medium dettagliati
            request = RunReportRequest(
                property=property_id,
                dimensions=[
                    Dimension(name="date"),
                    Dimension(name="source"),
                    Dimension(name="medium"),
                    Dimension(name="sessionDefaultChannelGroup")
                ],
                metrics=[
                    Metric(name="totalUsers")
                ],
                date_ranges=[
                    DateRange(start_date=start_date, end_date=end_date)
                ],
                order_bys=[{
                    'dimension': {'dimension_name': 'date'},
                    'desc': False
                }]
            )
            
            # Esegui la richiesta
            response = self.client.run_report(request)
            
            # Processa i dati
            data = []
            
            for i, row in enumerate(response.rows):
                date_str = row.dimension_values[0].value
                source = row.dimension_values[1].value
                medium = row.dimension_values[2].value
                channel = row.dimension_values[3].value
                users = int(row.metric_values[0].value)
                
                # Formatta la data
                try:
                    date_obj = datetime.strptime(date_str, '%Y%m%d')
                    formatted_date = date_obj.strftime('%d/%m/%Y')
                        
                except Exception as e:
                    formatted_date = date_str
                    logger.warning(f"❌ Date formatting error for '{date_str}': {e}")
                
                # Crea source/medium combinato
                source_medium = f"{source} / {medium}" if source != '(direct)' else 'direct'
                
                data.append({
                    'Date': formatted_date,
                    'Source': source,
                    'Medium': medium,
                    'Source_Medium': source_medium,
                    'Channel': channel,
                    'Users': users
                })
            
            # Crea DataFrame
            df = pd.DataFrame(data)
            
            if not df.empty:
                logger.info(f"✅ Recuperati {len(df)} record source/medium")
                logger.info(f"🔍 Unique sources: {df['Source'].nunique()}")
                logger.info(f"🔍 Sample sources: {df['Source'].unique()[:10].tolist()}")
                
                # Debug: mostra prime righe
                logger.info(f"🔍 Prime 5 righe:\n{df.head().to_string()}")
            else:
                logger.warning("⚠️ Nessun dato source/medium recuperato")
            
            return df
        
        except Exception as e:
            logger.error(f"❌ Errore durante il recupero dati source/medium: {e}")
            import traceback
            logger.error(f"🔍 Traceback: {traceback.format_exc()}")
            return pd.DataFrame()
    
    def test_connection(self, property_id: str = None) -> bool:
        """
        Testa la connessione a GA4.
        
        Args:
            property_id: ID della proprietà GA4 da testare
            
        Returns:
            bool: True se la connessione funziona
        """
        if not self.client:
            logger.error("❌ Client GA4 non autenticato")
            return False
        
        property_id = property_id or self.property_id
        if not property_id:
            logger.error("❌ Property ID non specificato")
            return False
        
        try:
            # Test con una richiesta semplice (ultimi 7 giorni)
            end_date = datetime.now().strftime('%Y-%m-%d')
            start_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
            
            request = RunReportRequest(
                property=property_id,
                dimensions=[Dimension(name="date")],
                metrics=[Metric(name="totalUsers")],
                date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
                limit=1
            )
            
            response = self.client.run_report(request)
            
            if response.rows:
                logger.info("✅ Test connessione GA4 riuscito")
                return True
            else:
                logger.warning("⚠️ Test connessione GA4: Nessun dato ricevuto")
                return False
                
        except Exception as e:
            logger.error(f"❌ Test connessione GA4 fallito: {e}")
            return False
    
    def get_available_channels(self, 
                             start_date: str = None, 
                             end_date: str = None,
                             property_id: str = None) -> List[str]:
        """
        Recupera l'elenco dei canali disponibili nella proprietà.
        
        Args:
            start_date: Data di inizio (opzionale, default ultimi 30 giorni)
            end_date: Data di fine (opzionale, default oggi)
            property_id: ID della proprietà GA4
            
        Returns:
            Lista dei nomi dei canali disponibili
        """
        if not self.client:
            logger.error("❌ Client GA4 non autenticato")
            return []
        
        property_id = property_id or self.property_id
        if not property_id:
            logger.error("❌ Property ID non specificato")
            return []
        
        # Default alle ultime 4 settimane se non specificato
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
        
        try:
            request = RunReportRequest(
                property=property_id,
                dimensions=[Dimension(name="sessionDefaultChannelGroup")],
                metrics=[Metric(name="totalUsers")],
                date_ranges=[DateRange(start_date=start_date, end_date=end_date)]
            )
            
            response = self.client.run_report(request)
            
            channels = []
            for row in response.rows:
                channel = row.dimension_values[0].value
                if channel not in channels:
                    channels.append(channel)
            
            logger.info(f"✅ Trovati {len(channels)} canali GA4: {channels}")
            return sorted(channels)
            
        except Exception as e:
            logger.error(f"❌ Errore recupero canali GA4: {e}")
            return []

    def get_blog_metrics(self, start_date: str = None, end_date: str = None, property_id: str = None) -> Optional[pd.DataFrame]:
        """
        Recupera le metriche del blog dalla pagina specifica.
        
        Args:
            start_date: Data inizio in formato YYYY-MM-DD
            end_date: Data fine in formato YYYY-MM-DD  
            property_id: ID proprietà GA4
            
        Returns:
            DataFrame con Date, Users, ScrollEvents, ClickEvents per la pagina blog
        """
        
        if not self.client:
            logger.error("❌ Client GA4 non autenticato")
            return None
        
        property_id = property_id or self.property_id
        if not property_id:
            logger.error("❌ Property ID non specificato per blog metrics")
            return None

        # Default alle ultime 30 giorni se non specificato
        if not end_date:
            end_date = datetime.now().strftime('%Y-%m-%d')
        if not start_date:
            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')

        # Assicurati che il property_id sia nel formato corretto
        if not property_id.startswith('properties/'):
            property_id = f"properties/{property_id}"

        blog_url = "https://www.jeparma.it/home/blog/"
        
        try:
            logger.info(f"🔍 Recupero metriche blog per {blog_url} dal {start_date} al {end_date}")
            logger.info(f"🔍 Using property: {property_id}")
            
            # Prima, controlliamo quali pagine sono disponibili per debug
            try:
                logger.info("🔍 DEBUG: Controllo pagine disponibili...")
                debug_request = RunReportRequest(
                    property=property_id,
                    dimensions=[Dimension(name="pagePath")],
                    metrics=[Metric(name="totalUsers")],
                    date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
                    order_bys=[{
                        'metric': {'metric_name': 'totalUsers'},
                        'desc': True
                    }],
                    limit=20
                )
                debug_response = self.client.run_report(debug_request)
                logger.info(f"🔍 DEBUG: Trovate {len(debug_response.rows)} pagine")
                blog_pages_found = []
                for row in debug_response.rows:
                    page_path = row.dimension_values[0].value
                    users = int(row.metric_values[0].value)
                    logger.info(f"🔍 DEBUG: Page '{page_path}' -> {users} users")
                    if 'blog' in page_path.lower():
                        blog_pages_found.append(page_path)
                        
                if blog_pages_found:
                    logger.info(f"🔍 DEBUG: Pagine blog trovate: {blog_pages_found}")
                else:
                    logger.warning("🔍 DEBUG: Nessuna pagina con 'blog' nel path trovata")
            except Exception as e:
                logger.warning(f"🔍 DEBUG: Errore controllo pagine: {e}")
            
            # Request per utenti giornalieri sulla pagina blog
            users_request = RunReportRequest(
                property=property_id,
                dimensions=[Dimension(name="date")],
                metrics=[Metric(name="totalUsers")],
                date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
                dimension_filter={
                    "filter": {
                        "field_name": "pagePath",
                        "string_filter": {
                            "match_type": "CONTAINS",  # Cambiato da EXACT a CONTAINS per più flessibilità
                            "value": "blog"
                        }
                    }
                }
            )
            
            # Request per eventi di scroll sulla pagina blog
            scroll_request = RunReportRequest(
                property=property_id,
                dimensions=[Dimension(name="date")],
                metrics=[Metric(name="eventCount")],
                date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
                dimension_filter={
                    "and_group": {
                        "expressions": [
                            {
                                "filter": {
                                    "field_name": "pagePath",
                                    "string_filter": {
                                        "match_type": "CONTAINS",  # Cambiato da EXACT a CONTAINS
                                        "value": "blog"
                                    }
                                }
                            },
                            {
                                "filter": {
                                    "field_name": "eventName",
                                    "string_filter": {
                                        "match_type": "EXACT",
                                        "value": "scroll"
                                    }
                                }
                            }
                        ]
                    }
                }
            )
            
            # Request per eventi di click sulla pagina blog
            click_request = RunReportRequest(
                property=property_id,
                dimensions=[Dimension(name="date")],
                metrics=[Metric(name="eventCount")],
                date_ranges=[DateRange(start_date=start_date, end_date=end_date)],
                dimension_filter={
                    "and_group": {
                        "expressions": [
                            {
                                "filter": {
                                    "field_name": "pagePath", 
                                    "string_filter": {
                                        "match_type": "CONTAINS",  # Cambiato da EXACT a CONTAINS
                                        "value": "blog"
                                    }
                                }
                            },
                            {
                                "filter": {
                                    "field_name": "eventName",
                                    "string_filter": {
                                        "match_type": "EXACT", 
                                        "value": "click"
                                    }
                                }
                            }
                        ]
                    }
                }
            )
            
            # Esegui le request
            logger.info("🔄 Esecuzione richiesta utenti blog...")
            users_response = self.client.run_report(users_request)
            logger.info(f"✅ Ricevuti {len(users_response.rows)} record utenti")
            
            logger.info("🔄 Esecuzione richiesta scroll events blog...")
            scroll_response = self.client.run_report(scroll_request)
            logger.info(f"✅ Ricevuti {len(scroll_response.rows)} record scroll")
            
            logger.info("🔄 Esecuzione richiesta click events blog...")
            click_response = self.client.run_report(click_request)
            logger.info(f"✅ Ricevuti {len(click_response.rows)} record click")
            
            # Processa i dati degli utenti
            users_data = {}
            for row in users_response.rows:
                date = row.dimension_values[0].value
                users = int(row.metric_values[0].value)
                # Converti formato data da YYYYMMDD a YYYY-MM-DD
                formatted_date = f"{date[:4]}-{date[4:6]}-{date[6:8]}"
                users_data[formatted_date] = users
            
            logger.info(f"🔍 Dati utenti processati: {len(users_data)} giorni")
            
            # Processa i dati di scroll
            scroll_data = {}
            for row in scroll_response.rows:
                date = row.dimension_values[0].value
                events = int(row.metric_values[0].value)
                formatted_date = f"{date[:4]}-{date[4:6]}-{date[6:8]}"
                scroll_data[formatted_date] = events
                
            logger.info(f"🔍 Dati scroll processati: {len(scroll_data)} giorni")
            
            # Processa i dati di click
            click_data = {}
            for row in click_response.rows:
                date = row.dimension_values[0].value
                events = int(row.metric_values[0].value)
                formatted_date = f"{date[:4]}-{date[4:6]}-{date[6:8]}"
                click_data[formatted_date] = events
                
            logger.info(f"🔍 Dati click processati: {len(click_data)} giorni")
            
            # Combina i dati in un DataFrame
            all_dates = set(users_data.keys()) | set(scroll_data.keys()) | set(click_data.keys())
            logger.info(f"🔍 Date totali trovate: {len(all_dates)}")
            
            if not all_dates:
                logger.warning("⚠️ Nessuna data trovata per le metriche blog")
                return None
            
            data_rows = []
            for date in sorted(all_dates):
                users = users_data.get(date, 0)
                scroll_events = scroll_data.get(date, 0)
                click_events = click_data.get(date, 0)
                
                data_rows.append({
                    'Date': date,
                    'Page_Users': users,  # Rinominato da 'Users' a 'Page_Users'
                    'Scroll_Events': scroll_events,  # Rinominato da 'ScrollEvents' a 'Scroll_Events'
                    'Click_Events': click_events  # Rinominato da 'ClickEvents' a 'Click_Events'
                })
                
                logger.info(f"🔍 {date}: {users} users, {scroll_events} scrolls, {click_events} clicks")
            
            if data_rows:
                df = pd.DataFrame(data_rows)
                # Converti Date a datetime per migliore gestione
                df['Date'] = pd.to_datetime(df['Date'])
                df = df.sort_values('Date').reset_index(drop=True)
                
                # Converti Date a formato stringa per consistenza con altri metodi
                df['Date'] = df['Date'].dt.strftime('%d/%m/%Y')
                
                logger.info(f"✅ Recuperate {len(df)} righe di dati blog")
                logger.info(f"📊 Periodo: {df['Date'].min()} - {df['Date'].max()}")
                logger.info(f"📈 Totale Page_Users: {df['Page_Users'].sum()}, Scroll_Events: {df['Scroll_Events'].sum()}, Click_Events: {df['Click_Events'].sum()}")
                
                return df
            else:
                logger.warning("⚠️ Nessun dato blog trovato per il periodo specificato")
                return None
                
        except Exception as e:
            logger.error(f"❌ Errore recupero metriche blog: {e}")
            import traceback
            logger.error(f"🔍 Traceback completo: {traceback.format_exc()}")
            return None
