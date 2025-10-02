"""
Modulo per l'integrazione API diretta con le piattaforme social media.
Permette l'importazione automatica dei dati senza scaricare file CSV.
"""

import os
import logging
import requests
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import pandas as pd
from abc import ABC, abstractmethod

from ..config import get_config

logger = logging.getLogger(__name__)


class PlatformAPIError(Exception):
    """Eccezione per errori API delle piattaforme."""
    pass


class BasePlatformAPI(ABC):
    """Classe base per tutte le integrazioni API delle piattaforme."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.session = requests.Session()
        self.session.timeout = config.get('timeout', 30)
        
    @abstractmethod
    def authenticate(self) -> bool:
        """Autentica con la piattaforma."""
        pass
    
    @abstractmethod
    def fetch_data(self, start_date: str, end_date: str) -> pd.DataFrame:
        """Recupera i dati dalla piattaforma."""
        pass
    
    @abstractmethod
    def validate_data(self, data: pd.DataFrame) -> bool:
        """Valida i dati recuperati."""
        pass


class InstagramAPI(BasePlatformAPI):
    """
    Integrazione API per Instagram Business.
    Utilizza l'API Graph di Facebook/Meta.
    """
    
    def __init__(self, access_token: str, user_id: str):
        config = get_config().get('api.instagram', {})
        super().__init__(config)
        
        self.access_token = access_token
        self.user_id = user_id
        self.base_url = config.get('base_url', 'https://graph.instagram.com')
        self.version = config.get('version', 'v18.0')
        
        # Headers per le richieste
        self.session.headers.update({
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json'
        })
    
    def authenticate(self) -> bool:
        """Verifica l'autenticazione con Instagram."""
        try:
            url = f"{self.base_url}/{self.version}/me"
            params = {
                'fields': 'id,username',
                'access_token': self.access_token
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            user_data = response.json()
            logger.info(f"Instagram API autenticata per: {user_data.get('username', 'N/A')}")
            return True
            
        except Exception as e:
            logger.error(f"Errore autenticazione Instagram: {e}")
            return False
    
    def fetch_data(self, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Recupera i dati Instagram per il periodo specificato.
        
        Args:
            start_date: Data inizio formato YYYY-MM-DD
            end_date: Data fine formato YYYY-MM-DD
            
        Returns:
            DataFrame con dati Instagram
        """
        try:
            # Recupera informazioni account
            account_data = self._get_account_info()
            
            # Recupera insights metriche
            insights_data = self._get_insights(start_date, end_date)
            
            # Recupera posts nel periodo
            posts_data = self._get_posts_metrics(start_date, end_date)
            
            # Combina i dati
            combined_data = self._combine_instagram_data(
                account_data, insights_data, posts_data, start_date, end_date
            )
            
            return combined_data
            
        except Exception as e:
            logger.error(f"Errore recupero dati Instagram: {e}")
            raise PlatformAPIError(f"Impossibile recuperare dati Instagram: {e}")
    
    def _get_account_info(self) -> Dict[str, Any]:
        """Recupera informazioni base dell'account."""
        url = f"{self.base_url}/{self.version}/{self.user_id}"
        params = {
            'fields': 'followers_count,follows_count,media_count',
            'access_token': self.access_token
        }
        
        response = self.session.get(url, params=params)
        response.raise_for_status()
        return response.json()
    
    def _get_insights(self, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """Recupera insights dell'account."""
        url = f"{self.base_url}/{self.version}/{self.user_id}/insights"
        params = {
            'metric': 'impressions,reach,profile_views',
            'period': 'day',
            'since': start_date,
            'until': end_date,
            'access_token': self.access_token
        }
        
        response = self.session.get(url, params=params)
        response.raise_for_status()
        return response.json().get('data', [])
    
    def _get_posts_metrics(self, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """Recupera metriche dei posts nel periodo."""
        # Prima recupera lista posts
        posts_url = f"{self.base_url}/{self.version}/{self.user_id}/media"
        posts_params = {
            'fields': 'id,timestamp,like_count,comments_count,media_type',
            'limit': 100,
            'access_token': self.access_token
        }
        
        posts_response = self.session.get(posts_url, params=posts_params)
        posts_response.raise_for_status()
        posts = posts_response.json().get('data', [])
        
        # Filtra posts per periodo
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        
        filtered_posts = []
        for post in posts:
            post_date = datetime.fromisoformat(post['timestamp'].replace('Z', '+00:00')).date()
            if start_dt.date() <= post_date <= end_dt.date():
                filtered_posts.append(post)
        
        return filtered_posts
    
    def _combine_instagram_data(self, account_data: Dict[str, Any], 
                              insights_data: List[Dict[str, Any]], 
                              posts_data: List[Dict[str, Any]],
                              start_date: str, end_date: str) -> pd.DataFrame:
        """Combina tutti i dati Instagram in un DataFrame."""
        
        # Genera date per il periodo
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        
        date_range = []
        current_date = start_dt
        while current_date <= end_dt:
            date_range.append(current_date.strftime('%Y-%m-%d'))
            current_date += timedelta(days=1)
        
        # Crea DataFrame base
        data = []
        for date_str in date_range:
            # Dati base (assumendo costanti per semplicità - in realtà andrebbero interpolati)
            row = {
                'Date': date_str,
                'Followers': account_data.get('followers_count', 0),
                'Following': account_data.get('follows_count', 0),
                'Posts': 0,
                'Likes': 0,
                'Comments': 0,
                'Engagement_Rate': 0.0
            }
            
            # Aggrega posts per data
            date_posts = [p for p in posts_data 
                         if datetime.fromisoformat(p['timestamp'].replace('Z', '+00:00')).date().strftime('%Y-%m-%d') == date_str]
            
            if date_posts:
                row['Posts'] = len(date_posts)
                row['Likes'] = sum(p.get('like_count', 0) for p in date_posts)
                row['Comments'] = sum(p.get('comments_count', 0) for p in date_posts)
                
                # Calcola engagement rate
                if row['Followers'] > 0:
                    row['Engagement_Rate'] = ((row['Likes'] + row['Comments']) / row['Followers']) * 100
            
            data.append(row)
        
        return pd.DataFrame(data)
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """Valida i dati Instagram recuperati."""
        required_columns = ['Date', 'Followers', 'Following', 'Posts', 'Likes', 'Comments', 'Engagement_Rate']
        return all(col in data.columns for col in required_columns)


class LinkedInAPI(BasePlatformAPI):
    """
    Integrazione API per LinkedIn.
    Utilizza l'API LinkedIn Marketing/Organizations.
    """
    
    def __init__(self, access_token: str, organization_id: str):
        config = get_config().get('api.linkedin', {})
        super().__init__(config)
        
        self.access_token = access_token
        self.organization_id = organization_id
        self.base_url = config.get('base_url', 'https://api.linkedin.com')
        self.version = config.get('version', 'v2')
        
        self.session.headers.update({
            'Authorization': f'Bearer {self.access_token}',
            'Content-Type': 'application/json',
            'X-Restli-Protocol-Version': '2.0.0'
        })
    
    def authenticate(self) -> bool:
        """Verifica l'autenticazione con LinkedIn."""
        try:
            url = f"{self.base_url}/{self.version}/people/~"
            params = {
                'projection': '(id,firstName,lastName)'
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            
            user_data = response.json()
            logger.info(f"LinkedIn API autenticata per: {user_data.get('firstName', {}).get('localized', {}).get('en_US', 'N/A')}")
            return True
            
        except Exception as e:
            logger.error(f"Errore autenticazione LinkedIn: {e}")
            return False
    
    def fetch_data(self, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Recupera i dati LinkedIn per il periodo specificato.
        
        Args:
            start_date: Data inizio formato YYYY-MM-DD
            end_date: Data fine formato YYYY-MM-DD
            
        Returns:
            DataFrame con dati LinkedIn
        """
        try:
            # Recupera informazioni organizzazione
            org_data = self._get_organization_info()
            
            # Recupera posts e metriche
            posts_data = self._get_organization_posts(start_date, end_date)
            
            # Recupera follower analytics
            follower_data = self._get_follower_analytics(start_date, end_date)
            
            # Combina i dati
            combined_data = self._combine_linkedin_data(
                org_data, posts_data, follower_data, start_date, end_date
            )
            
            return combined_data
            
        except Exception as e:
            logger.error(f"Errore recupero dati LinkedIn: {e}")
            raise PlatformAPIError(f"Impossibile recuperare dati LinkedIn: {e}")
    
    def _get_organization_info(self) -> Dict[str, Any]:
        """Recupera informazioni base dell'organizzazione."""
        url = f"{self.base_url}/{self.version}/organizations/{self.organization_id}"
        params = {
            'projection': '(id,name,followerCount)'
        }
        
        response = self.session.get(url, params=params)
        response.raise_for_status()
        return response.json()
    
    def _get_organization_posts(self, start_date: str, end_date: str) -> List[Dict[str, Any]]:
        """Recupera posts dell'organizzazione."""
        url = f"{self.base_url}/{self.version}/shares"
        params = {
            'q': 'owners',
            'owners': f'urn:li:organization:{self.organization_id}',
            'sortBy': 'CREATED',
            'count': 100
        }
        
        response = self.session.get(url, params=params)
        response.raise_for_status()
        
        posts = response.json().get('elements', [])
        
        # Filtra per periodo
        start_ts = int(datetime.strptime(start_date, '%Y-%m-%d').timestamp() * 1000)
        end_ts = int(datetime.strptime(end_date, '%Y-%m-%d').timestamp() * 1000)
        
        filtered_posts = []
        for post in posts:
            created_time = post.get('created', {}).get('time', 0)
            if start_ts <= created_time <= end_ts:
                # Recupera statistiche del post
                post_stats = self._get_post_statistics(post['id'])
                post.update(post_stats)
                filtered_posts.append(post)
        
        return filtered_posts
    
    def _get_post_statistics(self, post_id: str) -> Dict[str, Any]:
        """Recupera statistiche di un singolo post."""
        try:
            url = f"{self.base_url}/{self.version}/socialActions/{post_id}/statistics"
            response = self.session.get(url)
            response.raise_for_status()
            return response.json()
        except:
            # Ritorna dati mock se l'API non è disponibile
            return {'likeCount': 0, 'commentCount': 0, 'shareCount': 0}
    
    def _get_follower_analytics(self, start_date: str, end_date: str) -> Dict[str, Any]:
        """Recupera analytics dei follower."""
        try:
            url = f"{self.base_url}/{self.version}/organizationalEntityFollowerStatistics"
            params = {
                'q': 'organizationalEntity',
                'organizationalEntity': f'urn:li:organization:{self.organization_id}',
                'timeIntervals.timeGranularityType': 'DAY',
                'timeIntervals.timeRange.start': int(datetime.strptime(start_date, '%Y-%m-%d').timestamp() * 1000),
                'timeIntervals.timeRange.end': int(datetime.strptime(end_date, '%Y-%m-%d').timestamp() * 1000)
            }
            
            response = self.session.get(url, params=params)
            response.raise_for_status()
            return response.json()
        except:
            return {'elements': []}
    
    def _combine_linkedin_data(self, org_data: Dict[str, Any], 
                             posts_data: List[Dict[str, Any]], 
                             follower_data: Dict[str, Any],
                             start_date: str, end_date: str) -> pd.DataFrame:
        """Combina tutti i dati LinkedIn in un DataFrame."""
        
        # Genera date per il periodo
        start_dt = datetime.strptime(start_date, '%Y-%m-%d')
        end_dt = datetime.strptime(end_date, '%Y-%m-%d')
        
        date_range = []
        current_date = start_dt
        while current_date <= end_dt:
            date_range.append(current_date.strftime('%Y-%m-%d'))
            current_date += timedelta(days=1)
        
        # Crea DataFrame
        data = []
        base_followers = org_data.get('followerCount', 0)
        
        for date_str in date_range:
            row = {
                'Date': date_str,
                'Followers': base_followers,
                'Connections': base_followers,  # Per LinkedIn sono simili
                'Posts': 0,
                'Likes': 0,
                'Comments': 0,
                'Shares': 0,
                'Engagement_Rate': 0.0
            }
            
            # Aggrega posts per data
            date_posts = []
            for post in posts_data:
                post_date = datetime.fromtimestamp(post.get('created', {}).get('time', 0) / 1000).date()
                if post_date.strftime('%Y-%m-%d') == date_str:
                    date_posts.append(post)
            
            if date_posts:
                row['Posts'] = len(date_posts)
                row['Likes'] = sum(p.get('likeCount', 0) for p in date_posts)
                row['Comments'] = sum(p.get('commentCount', 0) for p in date_posts)
                row['Shares'] = sum(p.get('shareCount', 0) for p in date_posts)
                
                # Calcola engagement rate
                if row['Followers'] > 0:
                    total_engagement = row['Likes'] + row['Comments'] + row['Shares']
                    row['Engagement_Rate'] = (total_engagement / row['Followers']) * 100
            
            data.append(row)
        
        return pd.DataFrame(data)
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """Valida i dati LinkedIn recuperati."""
        required_columns = ['Date', 'Followers', 'Connections', 'Posts', 'Likes', 'Comments', 'Shares', 'Engagement_Rate']
        return all(col in data.columns for col in required_columns)


class GoogleAnalyticsAPI(BasePlatformAPI):
    """
    Integrazione API per Google Analytics 4.
    Utilizza l'API Google Analytics Data.
    """
    
    def __init__(self, credentials_path: str, property_id: str):
        config = get_config().get('api.google_analytics', {})
        super().__init__(config)
        
        self.credentials_path = credentials_path
        self.property_id = property_id
        self.base_url = config.get('base_url', 'https://analyticsdata.googleapis.com')
        self.version = config.get('version', 'v1beta')
        
        # Inizializza credenziali Google
        self._setup_google_auth()
    
    def _setup_google_auth(self):
        """Configura l'autenticazione Google."""
        try:
            from google.oauth2 import service_account
            from google.auth.transport.requests import Request
            
            # Carica credenziali
            credentials = service_account.Credentials.from_service_account_file(
                self.credentials_path,
                scopes=['https://www.googleapis.com/auth/analytics.readonly']
            )
            
            # Refresh token se necessario
            if not credentials.valid:
                credentials.refresh(Request())
            
            self.credentials = credentials
            self.session.headers.update({
                'Authorization': f'Bearer {credentials.token}',
                'Content-Type': 'application/json'
            })
            
        except ImportError:
            logger.error("google-auth non installato. Installare con: pip install google-auth google-analytics-data")
            raise PlatformAPIError("Dipendenze Google Analytics mancanti")
        except Exception as e:
            logger.error(f"Errore setup Google Auth: {e}")
            raise PlatformAPIError(f"Errore autenticazione Google: {e}")
    
    def authenticate(self) -> bool:
        """Verifica l'autenticazione con Google Analytics."""
        try:
            # Test con una query semplice
            url = f"{self.base_url}/{self.version}/properties/{self.property_id}:runReport"
            
            payload = {
                "dateRanges": [{"startDate": "7daysAgo", "endDate": "yesterday"}],
                "metrics": [{"name": "sessions"}],
                "dimensions": [{"name": "date"}],
                "limit": 1
            }
            
            response = self.session.post(url, json=payload)
            response.raise_for_status()
            
            logger.info(f"Google Analytics API autenticata per property: {self.property_id}")
            return True
            
        except Exception as e:
            logger.error(f"Errore autenticazione Google Analytics: {e}")
            return False
    
    def fetch_data(self, start_date: str, end_date: str) -> pd.DataFrame:
        """
        Recupera i dati Google Analytics per il periodo specificato.
        
        Args:
            start_date: Data inizio formato YYYY-MM-DD
            end_date: Data fine formato YYYY-MM-DD
            
        Returns:
            DataFrame con dati Google Analytics
        """
        try:
            # Esegui query per metriche principali
            url = f"{self.base_url}/{self.version}/properties/{self.property_id}:runReport"
            
            payload = {
                "dateRanges": [{"startDate": start_date, "endDate": end_date}],
                "metrics": [
                    {"name": "sessions"},
                    {"name": "users"},
                    {"name": "pageviews"},
                    {"name": "bounceRate"},
                    {"name": "averageSessionDuration"},
                    {"name": "conversions"}
                ],
                "dimensions": [{"name": "date"}],
                "orderBys": [{"dimension": {"dimensionName": "date"}}]
            }
            
            response = self.session.post(url, json=payload)
            response.raise_for_status()
            
            # Processa risposta
            ga_data = response.json()
            df = self._process_ga_response(ga_data)
            
            return df
            
        except Exception as e:
            logger.error(f"Errore recupero dati Google Analytics: {e}")
            raise PlatformAPIError(f"Impossibile recuperare dati Google Analytics: {e}")
    
    def _process_ga_response(self, response_data: Dict[str, Any]) -> pd.DataFrame:
        """Processa la risposta dell'API Google Analytics."""
        
        rows = response_data.get('rows', [])
        if not rows:
            return pd.DataFrame()
        
        data = []
        for row in rows:
            dimension_values = row.get('dimensionValues', [])
            metric_values = row.get('metricValues', [])
            
            if dimension_values and metric_values:
                # Formatta data
                date_str = dimension_values[0].get('value', '')
                formatted_date = f"{date_str[:4]}-{date_str[4:6]}-{date_str[6:8]}"
                
                # Estrai metriche
                metrics = [m.get('value', '0') for m in metric_values]
                
                row_data = {
                    'Date': formatted_date,
                    'Sessions': int(float(metrics[0])) if metrics[0] else 0,
                    'Users': int(float(metrics[1])) if metrics[1] else 0,
                    'Page_Views': int(float(metrics[2])) if metrics[2] else 0,
                    'Bounce_Rate': round(float(metrics[3]) * 100, 2) if metrics[3] else 0.0,
                    'Session_Duration': round(float(metrics[4]), 2) if metrics[4] else 0.0,
                    'Conversions': int(float(metrics[5])) if metrics[5] else 0
                }
                
                data.append(row_data)
        
        return pd.DataFrame(data)
    
    def validate_data(self, data: pd.DataFrame) -> bool:
        """Valida i dati Google Analytics recuperati."""
        required_columns = ['Date', 'Sessions', 'Users', 'Page_Views', 'Bounce_Rate', 'Session_Duration', 'Conversions']
        return all(col in data.columns for col in required_columns)


class APIManager:
    """
    Manager centrale per tutte le integrazioni API.
    Gestisce l'autenticazione e il recupero dati dalle varie piattaforme.
    """
    
    def __init__(self):
        self.config = get_config()
        self.apis = {}
        self._setup_apis()
    
    def _setup_apis(self):
        """Configura le API abilitate."""
        # Instagram
        if self.config.get('api.instagram.enabled', False):
            instagram_config = self._get_instagram_credentials()
            if instagram_config:
                self.apis['instagram'] = InstagramAPI(
                    instagram_config['access_token'],
                    instagram_config['user_id']
                )
        
        # LinkedIn
        if self.config.get('api.linkedin.enabled', False):
            linkedin_config = self._get_linkedin_credentials()
            if linkedin_config:
                self.apis['linkedin'] = LinkedInAPI(
                    linkedin_config['access_token'],
                    linkedin_config['organization_id']
                )
        
        # Google Analytics
        if self.config.get('api.google_analytics.enabled', False):
            ga_config = self._get_ga_credentials()
            if ga_config:
                self.apis['google_analytics'] = GoogleAnalyticsAPI(
                    ga_config['credentials_path'],
                    ga_config['property_id']
                )
    
    def _get_instagram_credentials(self) -> Optional[Dict[str, str]]:
        """Recupera credenziali Instagram da variabili ambiente o config."""
        access_token = os.getenv('INSTAGRAM_ACCESS_TOKEN')
        user_id = os.getenv('INSTAGRAM_USER_ID')
        
        if access_token and user_id:
            return {'access_token': access_token, 'user_id': user_id}
        return None
    
    def _get_linkedin_credentials(self) -> Optional[Dict[str, str]]:
        """Recupera credenziali LinkedIn da variabili ambiente o config."""
        access_token = os.getenv('LINKEDIN_ACCESS_TOKEN')
        organization_id = os.getenv('LINKEDIN_ORGANIZATION_ID')
        
        if access_token and organization_id:
            return {'access_token': access_token, 'organization_id': organization_id}
        return None
    
    def _get_ga_credentials(self) -> Optional[Dict[str, str]]:
        """Recupera credenziali Google Analytics da variabili ambiente o config."""
        credentials_path = os.getenv('GOOGLE_ANALYTICS_CREDENTIALS_PATH')
        property_id = os.getenv('GOOGLE_ANALYTICS_PROPERTY_ID')
        
        if credentials_path and property_id and os.path.exists(credentials_path):
            return {'credentials_path': credentials_path, 'property_id': property_id}
        return None
    
    def is_platform_available(self, platform: str) -> bool:
        """Verifica se una piattaforma è disponibile e configurata."""
        return platform in self.apis
    
    def get_available_platforms(self) -> List[str]:
        """Ritorna lista delle piattaforme disponibili."""
        return list(self.apis.keys())
    
    def authenticate_platform(self, platform: str) -> bool:
        """Autentica una specifica piattaforma."""
        if platform not in self.apis:
            return False
        
        try:
            return self.apis[platform].authenticate()
        except Exception as e:
            logger.error(f"Errore autenticazione {platform}: {e}")
            return False
    
    def fetch_platform_data(self, platform: str, start_date: str, end_date: str) -> Optional[pd.DataFrame]:
        """
        Recupera dati da una piattaforma specifica.
        
        Args:
            platform: Nome piattaforma (instagram/linkedin/google_analytics)
            start_date: Data inizio YYYY-MM-DD
            end_date: Data fine YYYY-MM-DD
            
        Returns:
            DataFrame con i dati o None se errore
        """
        if platform not in self.apis:
            logger.error(f"Piattaforma non configurata: {platform}")
            return None
        
        try:
            # Autentica se necessario
            if not self.authenticate_platform(platform):
                logger.error(f"Autenticazione fallita per {platform}")
                return None
            
            # Recupera dati
            data = self.apis[platform].fetch_data(start_date, end_date)
            
            # Valida dati
            if not self.apis[platform].validate_data(data):
                logger.error(f"Dati non validi per {platform}")
                return None
            
            logger.info(f"Dati recuperati da {platform}: {len(data)} record")
            return data
            
        except Exception as e:
            logger.error(f"Errore recupero dati {platform}: {e}")
            return None
    
    def fetch_all_available_data(self, start_date: str, end_date: str) -> Dict[str, pd.DataFrame]:
        """
        Recupera dati da tutte le piattaforme disponibili.
        
        Args:
            start_date: Data inizio YYYY-MM-DD
            end_date: Data fine YYYY-MM-DD
            
        Returns:
            Dizionario con i dati di ogni piattaforma
        """
        results = {}
        
        for platform in self.get_available_platforms():
            logger.info(f"Recupero dati da {platform}...")
            data = self.fetch_platform_data(platform, start_date, end_date)
            
            if data is not None and not data.empty:
                results[platform] = data
                logger.info(f"✅ {platform}: {len(data)} record recuperati")
            else:
                logger.warning(f"⚠️ {platform}: nessun dato recuperato")
        
        return results


# Singleton instance
api_manager = APIManager()


def get_api_manager() -> APIManager:
    """Ottiene l'istanza del manager API."""
    return api_manager
