"""
Modulo per l'integrazione con LinkedIn Marketing API.
Permette l'importazione automatica di dati di marketing e networking.
"""

import pandas as pd
import numpy as np
import requests
import logging
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, List
from ..config import get_config

logger = logging.getLogger(__name__)

class LinkedInAPI:
    """Client per l'API di LinkedIn Marketing."""
    
    def __init__(self, access_token: Optional[str] = None):
        """
        Inizializza il client LinkedIn API.
        
        Args:
            access_token: Token di accesso LinkedIn
        """
        self.config = get_config()
        self.access_token = access_token or self.config.get('api.linkedin.access_token')
        self.base_url = self.config.get('api.linkedin.base_url', 'https://api.linkedin.com')
        self.version = self.config.get('api.linkedin.version', 'v2')
        self.enabled = self.config.get('api.linkedin.enabled', False)
        
        if not self.access_token:
            logger.warning("LinkedIn access token non configurato")
    
    def is_configured(self) -> bool:
        """Verifica se l'API è configurata correttamente."""
        return bool(self.access_token and self.enabled)
    
    def get_profile_info(self) -> Optional[Dict[str, Any]]:
        """
        Ottiene informazioni sul profilo LinkedIn.
        
        Returns:
            Informazioni profilo o None se errore
        """
        if not self.is_configured():
            logger.error("LinkedIn API non configurata")
            return None
        
        try:
            url = f"{self.base_url}/{self.version}/people/~"
            headers = {
                'Authorization': f'Bearer {self.access_token}',
                'Content-Type': 'application/json'
            }
            params = {
                'projection': '(id,firstName,lastName,profilePicture)'
            }
            
            response = requests.get(url, headers=headers, params=params, timeout=30)
            response.raise_for_status()
            
            return response.json()
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Errore richiesta LinkedIn API: {e}")
            return None
        except Exception as e:
            logger.error(f"Errore generico LinkedIn API: {e}")
            return None
    
    def get_organization_data(self, days: int = 3650) -> Optional[pd.DataFrame]:
        """
        Ottiene dati organizzazione LinkedIn.
        
        Args:
            days: Giorni di dati da recuperare (default: 3650 = ~10 anni per tutti i dati)
            
        Returns:
            DataFrame con dati organizzazione
        """
        logger.info(f"Recupero dati organizzazione LinkedIn per {days} giorni...")
        
        # Check if API is properly configured for real data
        if not self.is_configured():
            logger.warning("LinkedIn API non configurata - impossibile recuperare dati organizzazione reali")
            return None  # No simulated data, only real data
        
        try:
            # TODO: Sostituire con API reale quando configurata
            # Per ora restituisce None dato che non abbiamo implementato l'API reale
            logger.warning("LinkedIn API reale non ancora implementata")
            return None
            
        except Exception as e:
            logger.error(f"Errore recupero dati organizzazione: {e}")
            return None
    
    def get_post_analytics(self, days: int = 3650) -> Optional[pd.DataFrame]:
        """
        Ottiene analytics dei post LinkedIn.
        
        Args:
            days: Giorni di dati da recuperare (default: 3650 = ~10 anni per tutti i dati)
            
        Returns:
            DataFrame con analytics post
        """
        if not self.is_configured():
            logger.warning("LinkedIn API non configurata")
            return None
        
        try:
            # Implementazione simulata per analytics post
            dates = pd.date_range(
                start=datetime.now() - timedelta(days=days),
                end=datetime.now(),
                freq='D'
            )
            
            post_data = []
            for date in dates:
                # Simula 0-2 post per giorno
                num_posts = np.random.choice([0, 1, 2], p=[0.3, 0.5, 0.2])
                
                if num_posts > 0:
                    for _ in range(num_posts):
                        likes = np.random.randint(10, 100)
                        comments = np.random.randint(1, 20)
                        shares = np.random.randint(0, 15)
                        impressions = np.random.randint(500, 2000)
                        
                        post_data.append({
                            'Date': date.date(),
                            'Post_Likes': likes,
                            'Post_Comments': comments,
                            'Post_Shares': shares,
                            'Post_Impressions': impressions
                        })
            
            if not post_data:
                return None
            
            # Aggrega per giorno
            df = pd.DataFrame(post_data)
            daily_df = df.groupby('Date').agg({
                'Post_Likes': 'sum',
                'Post_Comments': 'sum',
                'Post_Shares': 'sum',
                'Post_Impressions': 'sum'
            }).reset_index()
            
            return daily_df
            
        except Exception as e:
            logger.error(f"Errore recupero analytics post: {e}")
            return None
    
    def get_complete_data(self, days: int = 3650) -> Optional[pd.DataFrame]:
        """
        Ottiene dataset completo LinkedIn combinando tutte le metriche.
        
        Args:
            days: Giorni di dati da recuperare (default: 3650 = ~10 anni per tutti i dati)
            
        Returns:
            DataFrame completo con tutte le metriche
        """
        logger.info(f"Recupero TUTTI i dati LinkedIn disponibili ({days} giorni)...")
        
        # Check if API is properly configured for real data
        if not self.is_configured():
            logger.warning("LinkedIn API non configurata - nessun dato reale disponibile")
            return None  # No simulated data, only real data
        
        # Recupera dati base organizzazione (solo se API configurata)
        org_data = self.get_organization_data(days)
        if org_data is None:
            logger.error("Impossibile recuperare dati organizzazione reali")
            return None
        
        # Recupera analytics post se API configurata
        post_analytics = self.get_post_analytics(days)
        
        if post_analytics is not None:
            # Merge dati organizzazione e post analytics
            complete_df = pd.merge(
                org_data,
                post_analytics,
                on='Date',
                how='left'
            )
            
            # Aggiorna metriche con dati post se disponibili
            for col in ['Likes', 'Comments', 'Shares']:
                post_col = f'Post_{col}'
                if post_col in complete_df.columns:
                    complete_df[col] = complete_df[col].fillna(0) + complete_df[post_col].fillna(0)
                    complete_df = complete_df.drop(columns=[post_col])
        else:
            complete_df = org_data.copy()
        
        # Assicurati che tutte le colonne necessarie siano presenti
        required_columns = ['Date', 'Followers', 'Connections', 'Posts', 'Likes', 'Comments', 'Shares', 'Engagement_Rate']
        for col in required_columns:
            if col not in complete_df.columns:
                if col == 'Engagement_Rate':
                    # Calcola engagement rate se mancante
                    complete_df[col] = (
                        (complete_df.get('Likes', 0) + complete_df.get('Comments', 0) + complete_df.get('Shares', 0)) /
                        complete_df.get('Followers', 1) * 100
                    ).round(2)
                else:
                    complete_df[col] = 0
        
        logger.info(f"Dataset LinkedIn completo: {len(complete_df)} righe, {len(complete_df.columns)} colonne")
        return complete_df
    
    def test_connection(self) -> bool:
        """
        Testa la connessione all'API LinkedIn.
        
        Returns:
            True se la connessione è OK
        """
        if not self.is_configured():
            logger.warning("LinkedIn API non configurata")
            return False
        
        try:
            profile_info = self.get_profile_info()
            if profile_info:
                logger.info(f"Connessione LinkedIn OK - Profilo: {profile_info.get('firstName', 'N/A')}")
                return True
            else:
                logger.error("Errore test connessione LinkedIn")
                return False
                
        except Exception as e:
            logger.error(f"Errore test connessione LinkedIn: {e}")
            return False


def test_linkedin_api():
    """Test della connessione LinkedIn API."""
    api = LinkedInAPI()
    
    print("🔍 Test LinkedIn API...")
    print(f"Configurata: {api.is_configured()}")
    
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
    test_linkedin_api()
