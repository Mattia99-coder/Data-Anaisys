"""
Modulo specifico per il calcolo e l'analisi delle correlazioni.
Contiene funzioni specializzate per analisi di correlazione avanzate.
"""

import pandas as pd
import numpy as np
from scipy import stats
from scipy.stats import pearsonr, spearmanr, kendalltau
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from typing import Dict, List, Tuple, Optional, Any
import logging

logger = logging.getLogger(__name__)


class CorrelationAnalyzer:
    """Classe specializzata per analisi di correlazione avanzate."""
    
    def __init__(self):
        self.data = None
        self.correlation_cache = {}
    
    def set_data(self, data: pd.DataFrame) -> None:
        """
        Imposta i dati per l'analisi di correlazione.
        
        Args:
            data: DataFrame con i dati da analizzare
        """
        self.data = data.copy()
        self.correlation_cache = {}  # Reset cache
        logger.info(f"Dati impostati: {len(data)} righe, {len(data.columns)} colonne")
    
    def calculate_correlation_matrix(self, columns: Optional[List[str]] = None, 
                                   method: str = 'pearson') -> pd.DataFrame:
        """
        Calcola la matrice di correlazione per le colonne specificate.
        
        Args:
            columns: Lista di colonne da includere (None = tutte le numeriche)
            method: Metodo di correlazione ('pearson', 'spearman', 'kendall')
            
        Returns:
            Matrice di correlazione
        """
        if self.data is None:
            raise ValueError("Impostare prima i dati")
        
        cache_key = f"{method}_{hash(tuple(columns or []))}"
        if cache_key in self.correlation_cache:
            return self.correlation_cache[cache_key]
        
        # Seleziona colonne numeriche
        if columns is None:
            numeric_cols = self.data.select_dtypes(include=[np.number]).columns.tolist()
        else:
            numeric_cols = [col for col in columns if col in self.data.columns]
        
        if not numeric_cols:
            raise ValueError("Nessuna colonna numerica trovata")
        
        data_subset = self.data[numeric_cols].dropna()
        
        if len(data_subset) < 2:
            raise ValueError("Dati insufficienti per il calcolo delle correlazioni")
        
        logger.info(f"Calcolo correlazione {method} per {len(numeric_cols)} colonne")
        
        correlation_matrix = data_subset.corr(method=method)
        self.correlation_cache[cache_key] = correlation_matrix
        
        return correlation_matrix
    
    def partial_correlation(self, x_col: str, y_col: str, control_cols: List[str]) -> float:
        """
        Calcola la correlazione parziale tra x e y controllando per le variabili di controllo.
        
        Args:
            x_col: Nome della prima variabile
            y_col: Nome della seconda variabile
            control_cols: Lista delle variabili di controllo
            
        Returns:
            Coefficiente di correlazione parziale
        """
        if self.data is None:
            raise ValueError("Impostare prima i dati")
        
        # Prepara i dati
        all_cols = [x_col, y_col] + control_cols
        data_subset = self.data[all_cols].dropna()
        
        if len(data_subset) < len(all_cols) + 1:
            raise ValueError("Dati insufficienti per correlazione parziale")
        
        # Standardizza i dati
        scaler = StandardScaler()
        data_scaled = scaler.fit_transform(data_subset)
        data_scaled_df = pd.DataFrame(data_scaled, columns=all_cols)
        
        # Calcola regressioni lineari
        from sklearn.linear_model import LinearRegression
        
        # Regressione x sui controlli
        X_control = data_scaled_df[control_cols]
        reg_x = LinearRegression().fit(X_control, data_scaled_df[x_col])
        residuals_x = data_scaled_df[x_col] - reg_x.predict(X_control)
        
        # Regressione y sui controlli
        reg_y = LinearRegression().fit(X_control, data_scaled_df[y_col])
        residuals_y = data_scaled_df[y_col] - reg_y.predict(X_control)
        
        # Correlazione tra i residui
        partial_corr, _ = pearsonr(residuals_x, residuals_y)
        
        return partial_corr
    
    def rolling_correlation(self, x_col: str, y_col: str, window: int = 30, 
                           method: str = 'pearson') -> pd.Series:
        """
        Calcola la correlazione mobile tra due variabili.
        
        Args:
            x_col: Nome della prima variabile
            y_col: Nome della seconda variabile
            window: Dimensione della finestra mobile
            method: Metodo di correlazione
            
        Returns:
            Serie con correlazioni mobili
        """
        if self.data is None:
            raise ValueError("Impostare prima i dati")
        
        if window > len(self.data):
            raise ValueError("Finestra troppo grande per i dati disponibili")
        
        logger.info(f"Calcolo correlazione mobile {method} tra {x_col} e {y_col}, finestra={window}")
        
        # Assicurati che abbiamo una colonna temporale per l'indice
        data_subset = self.data[[x_col, y_col]].dropna()
        
        if method == 'pearson':
            rolling_corr = data_subset[x_col].rolling(window).corr(data_subset[y_col])
        else:
            # Per Spearman e Kendall, calcola manualmente
            rolling_corr = []
            for i in range(window-1, len(data_subset)):
                subset = data_subset.iloc[i-window+1:i+1]
                if method == 'spearman':
                    corr, _ = spearmanr(subset[x_col], subset[y_col])
                elif method == 'kendall':
                    corr, _ = kendalltau(subset[x_col], subset[y_col])
                else:
                    corr, _ = pearsonr(subset[x_col], subset[y_col])
                rolling_corr.append(corr)
            
            rolling_corr = pd.Series([np.nan] * (window-1) + rolling_corr, 
                                   index=data_subset.index)
        
        return rolling_corr
    
    def correlation_significance_test(self, x_col: str, y_col: str, 
                                    method: str = 'pearson', alpha: float = 0.05) -> Dict[str, Any]:
        """
        Testa la significatività statistica di una correlazione.
        
        Args:
            x_col: Nome della prima variabile
            y_col: Nome della seconda variabile
            method: Metodo di correlazione
            alpha: Livello di significatività
            
        Returns:
            Dizionario con risultati del test
        """
        if self.data is None:
            raise ValueError("Impostare prima i dati")
        
        data_subset = self.data[[x_col, y_col]].dropna()
        
        if len(data_subset) < 3:
            raise ValueError("Dati insufficienti per il test di significatività")
        
        if method == 'pearson':
            corr, p_value = pearsonr(data_subset[x_col], data_subset[y_col])
        elif method == 'spearman':
            corr, p_value = spearmanr(data_subset[x_col], data_subset[y_col])
        elif method == 'kendall':
            corr, p_value = kendalltau(data_subset[x_col], data_subset[y_col])
        else:
            raise ValueError(f"Metodo non supportato: {method}")
        
        # Calcola intervallo di confidenza (solo per Pearson)
        confidence_interval = None
        if method == 'pearson' and len(data_subset) > 3:
            n = len(data_subset)
            z_alpha = stats.norm.ppf(1 - alpha/2)
            
            # Trasformazione di Fisher
            fisher_z = np.arctanh(corr)
            se = 1 / np.sqrt(n - 3)
            
            ci_lower = np.tanh(fisher_z - z_alpha * se)
            ci_upper = np.tanh(fisher_z + z_alpha * se)
            confidence_interval = (ci_lower, ci_upper)
        
        result = {
            'correlation': corr,
            'p_value': p_value,
            'is_significant': p_value < alpha,
            'sample_size': len(data_subset),
            'method': method,
            'alpha': alpha,
            'confidence_interval': confidence_interval
        }
        
        return result
    
    def detect_correlation_outliers(self, x_col: str, y_col: str, 
                                   threshold: float = 2.0) -> pd.DataFrame:
        """
        Identifica outlier che influenzano la correlazione.
        
        Args:
            x_col: Nome della prima variabile
            y_col: Nome della seconda variabile
            threshold: Soglia per identificare outlier (in deviazioni standard)
            
        Returns:
            DataFrame con outlier identificati
        """
        if self.data is None:
            raise ValueError("Impostare prima i dati")
        
        data_subset = self.data[[x_col, y_col]].dropna().copy()
        
        if len(data_subset) < 10:
            logger.warning("Pochi dati per rilevazione outlier affidabile")
        
        # Standardizza i dati
        scaler = StandardScaler()
        data_scaled = scaler.fit_transform(data_subset)
        
        # Calcola distanza di Mahalanobis
        mean = np.mean(data_scaled, axis=0)
        cov = np.cov(data_scaled.T)
        
        try:
            inv_cov = np.linalg.inv(cov)
            distances = []
            
            for i in range(len(data_scaled)):
                diff = data_scaled[i] - mean
                distance = np.sqrt(diff.T @ inv_cov @ diff)
                distances.append(distance)
            
            data_subset['mahalanobis_distance'] = distances
            
            # Identifica outlier
            outlier_threshold = np.mean(distances) + threshold * np.std(distances)
            data_subset['is_outlier'] = data_subset['mahalanobis_distance'] > outlier_threshold
            
            # Calcola correlazione senza outlier
            data_no_outliers = data_subset[~data_subset['is_outlier']]
            if len(data_no_outliers) >= 3:
                corr_with_outliers, _ = pearsonr(data_subset[x_col], data_subset[y_col])
                corr_without_outliers, _ = pearsonr(data_no_outliers[x_col], data_no_outliers[y_col])
                
                data_subset['correlation_impact'] = abs(corr_with_outliers - corr_without_outliers)
            else:
                data_subset['correlation_impact'] = 0
            
        except np.linalg.LinAlgError:
            logger.warning("Impossibile calcolare distanza di Mahalanobis, uso deviazioni standard")
            
            # Fallback: usa deviazioni standard semplici
            z_scores_x = np.abs(stats.zscore(data_subset[x_col]))
            z_scores_y = np.abs(stats.zscore(data_subset[y_col]))
            
            data_subset['is_outlier'] = (z_scores_x > threshold) | (z_scores_y > threshold)
            data_subset['mahalanobis_distance'] = np.maximum(z_scores_x, z_scores_y)
            data_subset['correlation_impact'] = 0
        
        outliers = data_subset[data_subset['is_outlier']].copy()
        
        return outliers
    
    def correlation_heatmap_data(self, columns: Optional[List[str]] = None, 
                               method: str = 'pearson') -> Dict[str, Any]:
        """
        Prepara i dati per la creazione di una heatmap di correlazione.
        
        Args:
            columns: Colonne da includere
            method: Metodo di correlazione
            
        Returns:
            Dizionario con dati per heatmap
        """
        correlation_matrix = self.calculate_correlation_matrix(columns, method)
        
        # Prepara annotazioni con significatività
        annotations = np.full(correlation_matrix.shape, '', dtype=object)
        significance_matrix = np.full(correlation_matrix.shape, True, dtype=bool)
        
        for i, col1 in enumerate(correlation_matrix.columns):
            for j, col2 in enumerate(correlation_matrix.columns):
                if i != j:
                    try:
                        result = self.correlation_significance_test(col1, col2, method)
                        annotations[i, j] = f"{result['correlation']:.3f}"
                        if result['is_significant']:
                            annotations[i, j] += "*"
                        significance_matrix[i, j] = result['is_significant']
                    except:
                        annotations[i, j] = "N/A"
                        significance_matrix[i, j] = False
                else:
                    annotations[i, j] = "1.000"
        
        return {
            'correlation_matrix': correlation_matrix,
            'annotations': annotations,
            'significance_matrix': significance_matrix,
            'method': method
        }
    
    def find_strongest_correlations(self, threshold: float = 0.5, 
                                  exclude_self: bool = True) -> List[Dict[str, Any]]:
        """
        Trova le correlazioni più forti nel dataset.
        
        Args:
            threshold: Soglia minima per correlazione
            exclude_self: Se escludere autocorrelazioni
            
        Returns:
            Lista di dizionari con informazioni sulle correlazioni forti
        """
        if self.data is None:
            raise ValueError("Impostare prima i dati")
        
        correlation_matrix = self.calculate_correlation_matrix()
        strong_correlations = []
        
        for i, col1 in enumerate(correlation_matrix.columns):
            for j, col2 in enumerate(correlation_matrix.columns):
                if exclude_self and i == j:
                    continue
                if i >= j:  # Evita duplicati
                    continue
                
                corr_value = correlation_matrix.iloc[i, j]
                
                if not pd.isna(corr_value) and abs(corr_value) >= threshold:
                    try:
                        # Test di significatività
                        sig_test = self.correlation_significance_test(col1, col2)
                        
                        strong_correlations.append({
                            'variable_1': col1,
                            'variable_2': col2,
                            'correlation': corr_value,
                            'abs_correlation': abs(corr_value),
                            'p_value': sig_test['p_value'],
                            'is_significant': sig_test['is_significant'],
                            'sample_size': sig_test['sample_size'],
                            'relationship_type': 'positiva' if corr_value > 0 else 'negativa'
                        })
                    except Exception as e:
                        logger.warning(f"Errore nel test di significatività per {col1}-{col2}: {e}")
        
        # Ordina per correlazione assoluta decrescente
        strong_correlations.sort(key=lambda x: x['abs_correlation'], reverse=True)
        
        return strong_correlations
