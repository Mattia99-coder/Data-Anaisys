"""
Modulo per l'analisi dei dati e calcolo delle correlazioni.
Implementa le funzionalità di analisi descrittiva e correlazione tra piattaforme.
"""

import pandas as pd
import numpy as np
from scipy import stats
from sklearn.preprocessing import StandardScaler
from typing import Dict, List, Tuple, Optional, Any
import logging

logger = logging.getLogger(__name__)


class Analyzer:
    """Classe principale per l'analisi dei dati di marketing."""
    
    def __init__(self):
        self.instagram_data = None
        self.linkedin_data = None
        self.ga_data = None
        self.blog_data = None
        self.joined_data = None
    
    def set_data(self, instagram_df: Optional[pd.DataFrame] = None,
                 linkedin_df: Optional[pd.DataFrame] = None,
                 ga_df: Optional[pd.DataFrame] = None,
                 blog_df: Optional[pd.DataFrame] = None) -> None:
        """
        Imposta i dataframe per l'analisi.
        
        Args:
            instagram_df: DataFrame con dati Instagram
            linkedin_df: DataFrame con dati LinkedIn
            ga_df: DataFrame con dati Google Analytics
            blog_df: DataFrame con dati Blog
        """
        self.instagram_data = instagram_df
        self.linkedin_data = linkedin_df
        self.ga_data = ga_df
        self.blog_data = blog_df
        logger.info("Dati impostati per l'analisi")
    
    def join_data_by_date(self, period: str = 'D') -> pd.DataFrame:
        """
        Unisce i dati delle diverse piattaforme per data.
        
        Args:
            period: Periodo di aggregazione ('D', 'W', 'M')
            
        Returns:
            DataFrame con dati uniti per data
        """
        logger.info(f"Join dei dati per periodo: {period}")
        
        # Inizializza con il dataframe GA aggregato se disponibile
        if self.ga_data is not None:
            # Aggrega GA per data (somma per source/medium)
            ga_agg = self.ga_data.groupby(pd.Grouper(key='Date', freq=period)).agg({
                'Users': 'sum',
                'Sessions': 'sum',
                'Pageviews': 'sum',
                'Link_Clicks': 'sum',
                'Conversions': 'sum'
            }).reset_index()
            
            # Ricalcola metriche
            ga_agg['Conversion_Rate'] = (ga_agg['Conversions'] / ga_agg['Sessions'].replace(0, np.nan) * 100).fillna(0)
            ga_agg['Pages_Per_Session'] = (ga_agg['Pageviews'] / ga_agg['Sessions'].replace(0, np.nan)).fillna(0)
            
            # Prefisso per colonne GA
            ga_agg.columns = ['Date'] + [f'GA_{col}' for col in ga_agg.columns if col != 'Date']
            
            joined = ga_agg.copy()
        else:
            joined = pd.DataFrame()
        
        # Aggiungi dati Instagram
        if self.instagram_data is not None:
            insta_agg = self.instagram_data.groupby(pd.Grouper(key='Date', freq=period)).agg({
                'Likes': 'sum',
                'Comments': 'sum',
                'Profile_Views': 'sum',
                'Link_Clicks': 'sum',
                'Post_ID': 'count'
            }).reset_index()
            
            # Ricalcola metriche
            insta_agg['Engagement_Rate'] = ((insta_agg['Likes'] + insta_agg['Comments']) / 
                                          insta_agg['Profile_Views'].replace(0, np.nan) * 100).fillna(0)
            insta_agg['CTR'] = (insta_agg['Link_Clicks'] / insta_agg['Profile_Views'].replace(0, np.nan) * 100).fillna(0)
            
            # Prefisso per colonne Instagram
            insta_agg.rename(columns={'Post_ID': 'Post_Count'}, inplace=True)
            insta_cols = ['Date'] + [f'IG_{col}' for col in insta_agg.columns if col != 'Date']
            insta_agg.columns = insta_cols
            
            if joined.empty:
                joined = insta_agg.copy()
            else:
                joined = pd.merge(joined, insta_agg, on='Date', how='outer')
        
        # Aggiungi dati LinkedIn
        if self.linkedin_data is not None:
            linkedin_agg = self.linkedin_data.groupby(pd.Grouper(key='Date', freq=period)).agg({
                'Likes': 'sum',
                'Comments': 'sum',
                'Shares': 'sum',
                'Link_Clicks': 'sum',
                'Impressions': 'sum',
                'Post_ID': 'count'
            }).reset_index()
            
            # Ricalcola metriche
            linkedin_agg['Engagement_Rate'] = ((linkedin_agg['Likes'] + linkedin_agg['Comments'] + linkedin_agg['Shares']) / 
                                             linkedin_agg['Impressions'].replace(0, np.nan) * 100).fillna(0)
            linkedin_agg['CTR'] = (linkedin_agg['Link_Clicks'] / linkedin_agg['Impressions'].replace(0, np.nan) * 100).fillna(0)
            
            # Prefisso per colonne LinkedIn
            linkedin_agg.rename(columns={'Post_ID': 'Post_Count'}, inplace=True)
            linkedin_cols = ['Date'] + [f'LI_{col}' for col in linkedin_agg.columns if col != 'Date']
            linkedin_agg.columns = linkedin_cols
            
            if joined.empty:
                joined = linkedin_agg.copy()
            else:
                joined = pd.merge(joined, linkedin_agg, on='Date', how='outer')

        # Aggiungi dati Blog
        if self.blog_data is not None:
            blog_agg = self.blog_data.groupby(pd.Grouper(key='Date', freq=period)).agg({
                'Users': 'sum',
                'ScrollEvents': 'sum',
                'ClickEvents': 'sum'
            }).reset_index()
            
            # Calcola metriche derivate
            blog_agg['Events_Per_User'] = (blog_agg['ScrollEvents'] + blog_agg['ClickEvents']) / blog_agg['Users'].replace(0, np.nan)
            blog_agg['Events_Per_User'] = blog_agg['Events_Per_User'].fillna(0)
            blog_agg['Click_Rate'] = (blog_agg['ClickEvents'] / blog_agg['ScrollEvents'].replace(0, np.nan) * 100).fillna(0)
            
            # Prefisso per colonne Blog
            blog_cols = ['Date'] + [f'Blog_{col}' for col in blog_agg.columns if col != 'Date']
            blog_agg.columns = blog_cols
            
            if joined.empty:
                joined = blog_agg.copy()
            else:
                joined = pd.merge(joined, blog_agg, on='Date', how='outer')
        
        # Riempi valori mancanti con 0
        joined = joined.fillna(0)
        
        # Ordina per data
        joined = joined.sort_values('Date').reset_index(drop=True)
        
        self.joined_data = joined
        logger.info(f"Dati uniti: {len(joined)} righe, {len(joined.columns)} colonne")
        
        return joined
    
    def calculate_correlations(self, method: str = 'pearson') -> Dict[str, pd.DataFrame]:
        """
        Calcola le correlazioni tra le metriche delle diverse piattaforme.
        
        Args:
            method: Metodo di correlazione ('pearson', 'spearman', 'kendall')
            
        Returns:
            Dizionario con matrici di correlazione
        """
        if self.joined_data is None:
            raise ValueError("Eseguire prima il join dei dati")
        
        logger.info(f"Calcolo correlazioni con metodo: {method}")
        
        correlations = {}
        
        # Separa le colonne per piattaforma
        ig_cols = [col for col in self.joined_data.columns if col.startswith('IG_')]
        li_cols = [col for col in self.joined_data.columns if col.startswith('LI_')]
        ga_cols = [col for col in self.joined_data.columns if col.startswith('GA_')]
        
        # Correlazioni Instagram vs Google Analytics
        if ig_cols and ga_cols:
            ig_ga_data = self.joined_data[ig_cols + ga_cols]
            correlations['Instagram_vs_GA'] = ig_ga_data.corr(method=method)
        
        # Correlazioni LinkedIn vs Google Analytics
        if li_cols and ga_cols:
            li_ga_data = self.joined_data[li_cols + ga_cols]
            correlations['LinkedIn_vs_GA'] = li_ga_data.corr(method=method)
        
        # Correlazioni Instagram vs LinkedIn
        if ig_cols and li_cols:
            ig_li_data = self.joined_data[ig_cols + li_cols]
            correlations['Instagram_vs_LinkedIn'] = ig_li_data.corr(method=method)
        
        # Correlazione generale
        numeric_cols = [col for col in self.joined_data.columns if col != 'Date']
        if numeric_cols:
            correlations['All_Platforms'] = self.joined_data[numeric_cols].corr(method=method)
        
        return correlations
    
    def find_top_correlations(self, correlation_matrix: pd.DataFrame, 
                             threshold: float = 0.5, exclude_self: bool = True) -> List[Tuple[str, str, float]]:
        """
        Trova le correlazioni più forti in una matrice.
        
        Args:
            correlation_matrix: Matrice di correlazione
            threshold: Soglia minima per considerare una correlazione
            exclude_self: Se escludere le correlazioni di una variabile con se stessa
            
        Returns:
            Lista di tuple (var1, var2, correlation_value) ordinate per valore assoluto
        """
        correlations = []
        
        for i in range(len(correlation_matrix.columns)):
            for j in range(i if exclude_self else 0, len(correlation_matrix.columns)):
                if exclude_self and i == j:
                    continue
                
                var1 = correlation_matrix.columns[i]
                var2 = correlation_matrix.columns[j]
                corr_value = correlation_matrix.iloc[i, j]
                
                if not pd.isna(corr_value) and abs(corr_value) >= threshold:
                    correlations.append((var1, var2, corr_value))
        
        # Ordina per valore assoluto decrescente
        correlations.sort(key=lambda x: abs(x[2]), reverse=True)
        
        return correlations
    
    def analyze_time_series_trends(self) -> Dict[str, Any]:
        """
        Analizza i trend temporali delle metriche.
        
        Returns:
            Dizionario con analisi dei trend
        """
        if self.joined_data is None:
            raise ValueError("Eseguire prima il join dei dati")
        
        logger.info("Analisi trend temporali")
        
        trends = {}
        
        # Calcola trend per ogni colonna numerica
        numeric_cols = [col for col in self.joined_data.columns if col != 'Date']
        
        for col in numeric_cols:
            if self.joined_data[col].sum() > 0:  # Solo se ci sono dati
                # Calcola il trend lineare
                x = np.arange(len(self.joined_data))
                y = self.joined_data[col].values
                
                # Rimuovi valori nan
                mask = ~np.isnan(y)
                if mask.sum() > 1:
                    slope, intercept, r_value, p_value, std_err = stats.linregress(x[mask], y[mask])
                    
                    trends[col] = {
                        'slope': slope,
                        'r_squared': r_value**2,
                        'p_value': p_value,
                        'trend_direction': 'crescente' if slope > 0 else 'decrescente' if slope < 0 else 'stabile',
                        'is_significant': p_value < 0.05,
                        'mean': y[mask].mean(),
                        'std': y[mask].std(),
                        'min': y[mask].min(),
                        'max': y[mask].max()
                    }
        
        return trends
    
    def calculate_cross_platform_metrics(self) -> Dict[str, float]:
        """
        Calcola metriche aggregate cross-platform.
        
        Returns:
            Dizionario con metriche aggregate
        """
        if self.joined_data is None:
            raise ValueError("Eseguire prima il join dei dati")
        
        logger.info("Calcolo metriche cross-platform")
        
        metrics = {}
        
        # Total reach (somma unique views/impressions)
        total_reach = 0
        if 'IG_Profile_Views' in self.joined_data.columns:
            total_reach += self.joined_data['IG_Profile_Views'].sum()
        if 'LI_Impressions' in self.joined_data.columns:
            total_reach += self.joined_data['LI_Impressions'].sum()
        if 'GA_Users' in self.joined_data.columns:
            total_reach += self.joined_data['GA_Users'].sum()
        
        metrics['Total_Reach'] = total_reach
        
        # Total engagement
        total_engagement = 0
        if 'IG_Likes' in self.joined_data.columns:
            total_engagement += self.joined_data['IG_Likes'].sum()
        if 'IG_Comments' in self.joined_data.columns:
            total_engagement += self.joined_data['IG_Comments'].sum()
        if 'LI_Likes' in self.joined_data.columns:
            total_engagement += self.joined_data['LI_Likes'].sum()
        if 'LI_Comments' in self.joined_data.columns:
            total_engagement += self.joined_data['LI_Comments'].sum()
        if 'LI_Shares' in self.joined_data.columns:
            total_engagement += self.joined_data['LI_Shares'].sum()
        
        metrics['Total_Engagement'] = total_engagement
        
        # Total conversions/clicks
        total_clicks = 0
        if 'IG_Link_Clicks' in self.joined_data.columns:
            total_clicks += self.joined_data['IG_Link_Clicks'].sum()
        if 'LI_Link_Clicks' in self.joined_data.columns:
            total_clicks += self.joined_data['LI_Link_Clicks'].sum()
        if 'GA_Link_Clicks' in self.joined_data.columns:
            total_clicks += self.joined_data['GA_Link_Clicks'].sum()
        
        metrics['Total_Clicks'] = total_clicks
        
        # Calcola rate aggregati
        if total_reach > 0:
            metrics['Overall_Engagement_Rate'] = (total_engagement / total_reach) * 100
            metrics['Overall_CTR'] = (total_clicks / total_reach) * 100
        
        # Conversioni totali
        if 'GA_Conversions' in self.joined_data.columns:
            total_conversions = self.joined_data['GA_Conversions'].sum()
            metrics['Total_Conversions'] = total_conversions
            
            if total_clicks > 0:
                metrics['Click_to_Conversion_Rate'] = (total_conversions / total_clicks) * 100
        
        return metrics
    
    def get_analysis_summary(self) -> Dict[str, Any]:
        """
        Restituisce un riassunto completo dell'analisi.
        
        Returns:
            Dizionario con riassunto dell'analisi
        """
        if self.joined_data is None:
            raise ValueError("Eseguire prima il join dei dati")
        
        summary = {
            'data_overview': {
                'date_range': {
                    'start': self.joined_data['Date'].min(),
                    'end': self.joined_data['Date'].max()
                },
                'total_records': len(self.joined_data),
                'platforms_analyzed': []
            },
            'correlations': {},
            'trends': {},
            'cross_platform_metrics': {},
            'top_insights': []
        }
        
        # Identifica piattaforme presenti
        if any(col.startswith('IG_') for col in self.joined_data.columns):
            summary['data_overview']['platforms_analyzed'].append('Instagram')
        if any(col.startswith('LI_') for col in self.joined_data.columns):
            summary['data_overview']['platforms_analyzed'].append('LinkedIn')
        if any(col.startswith('GA_') for col in self.joined_data.columns):
            summary['data_overview']['platforms_analyzed'].append('Google Analytics')
        
        # Calcola correlazioni
        try:
            correlations = self.calculate_correlations()
            summary['correlations'] = correlations
            
            # Trova top correlazioni per insights
            for key, corr_matrix in correlations.items():
                top_corr = self.find_top_correlations(corr_matrix, threshold=0.3)
                if top_corr:
                    summary['top_insights'].extend([
                        f"Forte correlazione in {key}: {var1} ↔ {var2} (r={corr:.3f})"
                        for var1, var2, corr in top_corr[:3]
                    ])
        except Exception as e:
            logger.warning(f"Errore nel calcolo correlazioni: {e}")
        
        # Analizza trend
        try:
            trends = self.analyze_time_series_trends()
            summary['trends'] = trends
            
            # Aggiungi insights sui trend
            for metric, trend_data in trends.items():
                if trend_data['is_significant']:
                    direction = trend_data['trend_direction']
                    summary['top_insights'].append(
                        f"{metric}: trend {direction} significativo (R²={trend_data['r_squared']:.3f})"
                    )
        except Exception as e:
            logger.warning(f"Errore nell'analisi trend: {e}")
        
        # Calcola metriche cross-platform
        try:
            cross_metrics = self.calculate_cross_platform_metrics()
            summary['cross_platform_metrics'] = cross_metrics
        except Exception as e:
            logger.warning(f"Errore nel calcolo metriche cross-platform: {e}")
        
        return summary
