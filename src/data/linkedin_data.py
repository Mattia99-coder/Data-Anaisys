"""
Modulo per la gestione dei dati LinkedIn.
Implementa l'importazione, pulizia e normalizzazione dei dati LinkedIn.
"""

import pandas as pd
import numpy as np
from datetime import datetime
from typing import Optional, Dict, Any
import logging

logger = logging.getLogger(__name__)


class LinkedInData:
    """Classe per gestire i dati LinkedIn."""
    
    def __init__(self):
        self.data = None
        self.raw_data = None
        self.required_columns = [
            'Date', 'Post_ID', 'Likes', 'Comments', 
            'Shares', 'Link_Clicks', 'Impressions'
        ]
    
    def load_from_csv(self, file_path: str, encoding: str = 'utf-8') -> pd.DataFrame:
        """
        Carica i dati LinkedIn da file CSV.
        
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
            logger.info(f"Caricamento dati LinkedIn da: {file_path}")
            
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
            logger.error(f"Errore nel caricamento dati LinkedIn: {e}")
            raise
    
    def clean_and_normalize(self, data: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        """
        Pulisce e normalizza i dati LinkedIn.
        
        Args:
            data: DataFrame da pulire (se None, usa self.raw_data)
            
        Returns:
            DataFrame pulito e normalizzato
        """
        if data is None:
            data = self.raw_data.copy()
        
        if data is None:
            raise ValueError("Nessun dato da pulire. Caricare prima i dati.")
        
        logger.info("Pulizia e normalizzazione dati LinkedIn...")
        
        df = data.copy()
        
        # Normalizzazione date
        df['Date'] = pd.to_datetime(df['Date'], errors='coerce')
        
        # Rimozione righe con date invalid
        df = df.dropna(subset=['Date'])
        
        # Conversione colonne numeriche
        numeric_columns = ['Likes', 'Comments', 'Shares', 'Link_Clicks', 'Impressions']
        for col in numeric_columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
        
        # Rimozione duplicati
        df = df.drop_duplicates(subset=['Date', 'Post_ID'])
        
        # Ordinamento per data
        df = df.sort_values('Date').reset_index(drop=True)
        
        # Calcolo metriche derivate
        df['Engagement_Rate'] = self._calculate_engagement_rate(df)
        df['CTR'] = self._calculate_ctr(df)
        df['Viral_Rate'] = self._calculate_viral_rate(df)
        
        self.data = df
        logger.info(f"Dati puliti: {len(df)} righe mantenute")
        
        return df
    
    def _calculate_engagement_rate(self, df: pd.DataFrame) -> pd.Series:
        """Calcola l'engagement rate."""
        # Engagement Rate = (Likes + Comments + Shares) / Impressions * 100
        engagement = (df['Likes'] + df['Comments'] + df['Shares']) / df['Impressions'].replace(0, np.nan) * 100
        return engagement.fillna(0)
    
    def _calculate_ctr(self, df: pd.DataFrame) -> pd.Series:
        """Calcola il Click-Through Rate."""
        # CTR = Link_Clicks / Impressions * 100
        ctr = df['Link_Clicks'] / df['Impressions'].replace(0, np.nan) * 100
        return ctr.fillna(0)
    
    def _calculate_viral_rate(self, df: pd.DataFrame) -> pd.Series:
        """Calcola il Viral Rate (tasso di condivisione)."""
        # Viral Rate = Shares / Impressions * 100
        viral_rate = df['Shares'] / df['Impressions'].replace(0, np.nan) * 100
        return viral_rate.fillna(0)
    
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
        
        logger.info(f"Aggregazione dati LinkedIn per periodo: {period}")
        
        # Aggregazione numerica
        agg_dict = {
            'Likes': 'sum',
            'Comments': 'sum',
            'Shares': 'sum',
            'Link_Clicks': 'sum',
            'Impressions': 'sum',
            'Post_ID': 'count'  # Numero di post
        }
        
        aggregated = self.data.groupby(pd.Grouper(key='Date', freq=period)).agg(agg_dict)
        aggregated = aggregated.reset_index()
        aggregated.rename(columns={'Post_ID': 'Post_Count'}, inplace=True)
        
        # Ricalcolo metriche aggregate
        aggregated['Engagement_Rate'] = self._calculate_engagement_rate(aggregated)
        aggregated['CTR'] = self._calculate_ctr(aggregated)
        aggregated['Viral_Rate'] = self._calculate_viral_rate(aggregated)
        
        return aggregated
    
    def get_summary_stats(self) -> Dict[str, Any]:
        """
        Restituisce statistiche descrittive.
        
        Returns:
            Dizionario con statistiche descrittive
        """
        if self.data is None:
            raise ValueError("Nessun dato disponibile.")
        
        stats = {
            'total_posts': len(self.data),
            'date_range': {
                'start': self.data['Date'].min(),
                'end': self.data['Date'].max()
            },
            'metrics': {
                'total_likes': self.data['Likes'].sum(),
                'total_comments': self.data['Comments'].sum(),
                'total_shares': self.data['Shares'].sum(),
                'total_link_clicks': self.data['Link_Clicks'].sum(),
                'total_impressions': self.data['Impressions'].sum(),
                'avg_engagement_rate': self.data['Engagement_Rate'].mean(),
                'avg_ctr': self.data['CTR'].mean(),
                'avg_viral_rate': self.data['Viral_Rate'].mean()
            },
            'descriptive_stats': self.data[['Likes', 'Comments', 'Shares', 'Link_Clicks', 'Impressions']].describe()
        }
        
        return stats
    
    def export_to_csv(self, file_path: str) -> None:
        """
        Esporta i dati puliti in CSV.
        
        Args:
            file_path: Percorso del file di output
        """
        if self.data is None:
            raise ValueError("Nessun dato da esportare.")
        
        self.data.to_csv(file_path, index=False)
        logger.info(f"Dati LinkedIn esportati in: {file_path}")
