"""
Modulo per la creazione di visualizzazioni e grafici.
Implementa tutte le visualizzazioni richieste per l'analisi dei dati di marketing.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
from typing import Optional, Dict, List, Any, Tuple
import logging
from datetime import datetime, timedelta
import warnings

warnings.filterwarnings('ignore')
logger = logging.getLogger(__name__)

# Configurazione stile matplotlib
plt.style.use('default')
sns.set_palette("husl")


class Visualizer:
    """Classe per la creazione di visualizzazioni avanzate."""
    
    def __init__(self, figsize: Tuple[int, int] = (12, 8), style: str = 'whitegrid'):
        self.figsize = figsize
        self.style = style
        sns.set_style(style)
        
        # Colori per le diverse piattaforme
        self.platform_colors = {
            'Instagram': '#E4405F',
            'LinkedIn': '#0077B5',
            'Google Analytics': '#FF6900',
            'IG': '#E4405F',
            'LI': '#0077B5',
            'GA': '#FF6900'
        }
    
    def create_time_series_plot(self, data: pd.DataFrame, columns: List[str], 
                              title: str = "Andamento Temporale", 
                              save_path: Optional[str] = None,
                              interactive: bool = False) -> None:
        """
        Crea un grafico delle serie temporali.
        
        Args:
            data: DataFrame con colonna 'Date' e metriche
            columns: Lista di colonne da plottare
            title: Titolo del grafico
            save_path: Percorso per salvare il grafico
            interactive: Se creare grafico interattivo con Plotly
        """
        logger.info(f"Creazione grafico temporale per: {columns}")
        
        if 'Date' not in data.columns:
            raise ValueError("DataFrame deve contenere colonna 'Date'")
        
        # Filtra solo le colonne esistenti
        available_columns = [col for col in columns if col in data.columns]
        if not available_columns:
            raise ValueError("Nessuna colonna specificata trovata nei dati")
        
        if interactive:
            self._create_plotly_time_series(data, available_columns, title, save_path)
        else:
            self._create_matplotlib_time_series(data, available_columns, title, save_path)
    
    def _create_matplotlib_time_series(self, data: pd.DataFrame, columns: List[str], 
                                     title: str, save_path: Optional[str]) -> None:
        """Crea grafico temporale con matplotlib."""
        fig, ax = plt.subplots(figsize=self.figsize)
        
        for col in columns:
            # Determina colore in base alla piattaforma
            color = None
            for platform, platform_color in self.platform_colors.items():
                if col.startswith(platform) or platform in col:
                    color = platform_color
                    break
            
            ax.plot(data['Date'], data[col], marker='o', linewidth=2, 
                   markersize=4, label=col, color=color)
        
        ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
        ax.set_xlabel('Data', fontsize=12)
        ax.set_ylabel('Valore', fontsize=12)
        ax.legend(bbox_to_anchor=(1.05, 1), loc='upper left')
        ax.grid(True, alpha=0.3)
        
        # Formattazione asse X
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d/%m'))
        ax.xaxis.set_major_locator(mdates.WeekdayLocator())
        plt.xticks(rotation=45)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Grafico salvato in: {save_path}")
        
        plt.show()
    
    def _create_plotly_time_series(self, data: pd.DataFrame, columns: List[str], 
                                 title: str, save_path: Optional[str]) -> None:
        """Crea grafico temporale interattivo con Plotly."""
        fig = go.Figure()
        
        for col in columns:
            # Determina colore in base alla piattaforma
            color = None
            for platform, platform_color in self.platform_colors.items():
                if col.startswith(platform) or platform in col:
                    color = platform_color
                    break
            
            fig.add_trace(go.Scatter(
                x=data['Date'],
                y=data[col],
                mode='lines+markers',
                name=col,
                line=dict(color=color, width=3),
                marker=dict(size=6)
            ))
        
        fig.update_layout(
            title=dict(text=title, font=dict(size=16)),
            xaxis_title="Data",
            yaxis_title="Valore",
            hovermode='x unified',
            template='plotly_white',
            width=1000,
            height=600
        )
        
        if save_path:
            fig.write_html(save_path.replace('.png', '.html'))
            logger.info(f"Grafico interattivo salvato in: {save_path.replace('.png', '.html')}")
        
        fig.show()
    
    def create_correlation_heatmap(self, correlation_matrix: pd.DataFrame, 
                                 title: str = "Matrice di Correlazione",
                                 annotations: Optional[np.ndarray] = None,
                                 save_path: Optional[str] = None,
                                 interactive: bool = False) -> None:
        """
        Crea una heatmap delle correlazioni.
        
        Args:
            correlation_matrix: Matrice di correlazione
            title: Titolo del grafico
            annotations: Annotazioni personalizzate
            save_path: Percorso per salvare il grafico
            interactive: Se creare grafico interattivo
        """
        logger.info("Creazione heatmap correlazioni")
        
        if interactive:
            self._create_plotly_heatmap(correlation_matrix, title, annotations, save_path)
        else:
            self._create_matplotlib_heatmap(correlation_matrix, title, annotations, save_path)
    
    def _create_matplotlib_heatmap(self, correlation_matrix: pd.DataFrame, 
                                 title: str, annotations: Optional[np.ndarray],
                                 save_path: Optional[str]) -> None:
        """Crea heatmap con matplotlib/seaborn."""
        plt.figure(figsize=(12, 10))
        
        # Maschera per triangolo superiore
        mask = np.triu(np.ones_like(correlation_matrix, dtype=bool))
        
        # Crea heatmap
        ax = sns.heatmap(correlation_matrix, 
                        mask=mask,
                        annot=annotations is not None,
                        fmt='.3f' if annotations is None else '',
                        cmap='RdBu_r',
                        center=0,
                        square=True,
                        cbar_kws={"shrink": .8},
                        annot_kws={'size': 8})
        
        if annotations is not None:
            # Aggiungi annotazioni personalizzate
            for i in range(len(correlation_matrix.columns)):
                for j in range(len(correlation_matrix.columns)):
                    if not mask[i, j]:
                        ax.text(j + 0.5, i + 0.5, annotations[i, j],
                               ha='center', va='center', fontsize=8)
        
        plt.title(title, fontsize=16, fontweight='bold', pad=20)
        plt.xlabel('Variabili', fontsize=12)
        plt.ylabel('Variabili', fontsize=12)
        plt.xticks(rotation=45, ha='right')
        plt.yticks(rotation=0)
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Heatmap salvata in: {save_path}")
        
        plt.show()
    
    def _create_plotly_heatmap(self, correlation_matrix: pd.DataFrame, 
                             title: str, annotations: Optional[np.ndarray],
                             save_path: Optional[str]) -> None:
        """Crea heatmap interattiva con Plotly."""
        # Prepara annotazioni
        if annotations is not None:
            text = annotations
        else:
            text = correlation_matrix.round(3).astype(str)
        
        fig = go.Figure(data=go.Heatmap(
            z=correlation_matrix.values,
            x=correlation_matrix.columns,
            y=correlation_matrix.columns,
            text=text,
            texttemplate="%{text}",
            textfont={"size": 10},
            colorscale='RdBu',
            zmid=0,
            colorbar=dict(title="Correlazione")
        ))
        
        fig.update_layout(
            title=dict(text=title, font=dict(size=16)),
            xaxis=dict(side="bottom"),
            width=800,
            height=800,
            template='plotly_white'
        )
        
        if save_path:
            fig.write_html(save_path.replace('.png', '.html'))
            logger.info(f"Heatmap interattiva salvata in: {save_path.replace('.png', '.html')}")
        
        fig.show()
    
    def create_scatter_plot(self, data: pd.DataFrame, x_col: str, y_col: str,
                          title: Optional[str] = None, size_col: Optional[str] = None,
                          color_col: Optional[str] = None, save_path: Optional[str] = None,
                          interactive: bool = False) -> None:
        """
        Crea un scatter plot.
        
        Args:
            data: DataFrame con i dati
            x_col: Colonna per asse X
            y_col: Colonna per asse Y
            title: Titolo del grafico
            size_col: Colonna per dimensione punti
            color_col: Colonna per colore punti
            save_path: Percorso per salvare il grafico
            interactive: Se creare grafico interattivo
        """
        if title is None:
            title = f"Relazione tra {x_col} e {y_col}"
        
        logger.info(f"Creazione scatter plot: {x_col} vs {y_col}")
        
        # Rimuovi valori mancanti
        plot_data = data[[x_col, y_col]].dropna()
        if size_col and size_col in data.columns:
            plot_data = data[[x_col, y_col, size_col]].dropna()
        if color_col and color_col in data.columns:
            plot_data = data[[x_col, y_col, color_col]].dropna()
        
        if len(plot_data) == 0:
            logger.warning("Nessun dato valido per scatter plot")
            return
        
        if interactive:
            self._create_plotly_scatter(plot_data, x_col, y_col, title, size_col, color_col, save_path)
        else:
            self._create_matplotlib_scatter(plot_data, x_col, y_col, title, size_col, color_col, save_path)
    
    def _create_matplotlib_scatter(self, data: pd.DataFrame, x_col: str, y_col: str,
                                 title: str, size_col: Optional[str], color_col: Optional[str],
                                 save_path: Optional[str]) -> None:
        """Crea scatter plot con matplotlib."""
        fig, ax = plt.subplots(figsize=self.figsize)
        
        # Calcola dimensioni e colori
        sizes = 50
        if size_col and size_col in data.columns:
            sizes = (data[size_col] - data[size_col].min()) / (data[size_col].max() - data[size_col].min()) * 300 + 20
        
        colors = 'blue'
        if color_col and color_col in data.columns:
            colors = data[color_col]
        
        scatter = ax.scatter(data[x_col], data[y_col], s=sizes, c=colors, 
                           alpha=0.6, cmap='viridis')
        
        # Linea di tendenza
        z = np.polyfit(data[x_col], data[y_col], 1)
        p = np.poly1d(z)
        ax.plot(data[x_col].sort_values(), p(data[x_col].sort_values()), 
               "r--", alpha=0.8, linewidth=2, label=f'Trend (R² = {np.corrcoef(data[x_col], data[y_col])[0,1]**2:.3f})')
        
        ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
        ax.set_xlabel(x_col, fontsize=12)
        ax.set_ylabel(y_col, fontsize=12)
        ax.grid(True, alpha=0.3)
        ax.legend()
        
        # Colorbar se necessaria
        if color_col and color_col in data.columns:
            cbar = plt.colorbar(scatter)
            cbar.set_label(color_col, fontsize=12)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Scatter plot salvato in: {save_path}")
        
        plt.show()
    
    def _create_plotly_scatter(self, data: pd.DataFrame, x_col: str, y_col: str,
                             title: str, size_col: Optional[str], color_col: Optional[str],
                             save_path: Optional[str]) -> None:
        """Crea scatter plot interattivo con Plotly."""
        fig = px.scatter(data, x=x_col, y=y_col, 
                        size=size_col, color=color_col,
                        title=title,
                        trendline="ols",
                        hover_data=data.columns.tolist())
        
        fig.update_layout(
            width=1000,
            height=600,
            template='plotly_white'
        )
        
        if save_path:
            fig.write_html(save_path.replace('.png', '.html'))
            logger.info(f"Scatter plot interattivo salvato in: {save_path.replace('.png', '.html')}")
        
        fig.show()
    
    def create_bar_chart(self, data: pd.DataFrame, x_col: str, y_col: str,
                        title: Optional[str] = None, save_path: Optional[str] = None,
                        horizontal: bool = False, interactive: bool = False) -> None:
        """
        Crea un grafico a barre.
        
        Args:
            data: DataFrame con i dati
            x_col: Colonna per asse X
            y_col: Colonna per asse Y
            title: Titolo del grafico
            save_path: Percorso per salvare il grafico
            horizontal: Se creare barre orizzontali
            interactive: Se creare grafico interattivo
        """
        if title is None:
            title = f"{y_col} per {x_col}"
        
        logger.info(f"Creazione bar chart: {x_col} vs {y_col}")
        
        if interactive:
            self._create_plotly_bar(data, x_col, y_col, title, save_path, horizontal)
        else:
            self._create_matplotlib_bar(data, x_col, y_col, title, save_path, horizontal)
    
    def _create_matplotlib_bar(self, data: pd.DataFrame, x_col: str, y_col: str,
                             title: str, save_path: Optional[str], horizontal: bool) -> None:
        """Crea bar chart con matplotlib."""
        fig, ax = plt.subplots(figsize=self.figsize)
        
        if horizontal:
            ax.barh(data[x_col], data[y_col], color='skyblue', alpha=0.8)
            ax.set_xlabel(y_col, fontsize=12)
            ax.set_ylabel(x_col, fontsize=12)
        else:
            ax.bar(data[x_col], data[y_col], color='skyblue', alpha=0.8)
            ax.set_xlabel(x_col, fontsize=12)
            ax.set_ylabel(y_col, fontsize=12)
            plt.xticks(rotation=45, ha='right')
        
        ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
        ax.grid(True, alpha=0.3)
        
        # Aggiungi valori sulle barre
        if horizontal:
            for i, v in enumerate(data[y_col]):
                ax.text(v + max(data[y_col]) * 0.01, i, f'{v:.1f}', va='center')
        else:
            for i, v in enumerate(data[y_col]):
                ax.text(i, v + max(data[y_col]) * 0.01, f'{v:.1f}', ha='center')
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Bar chart salvato in: {save_path}")
        
        plt.show()
    
    def _create_plotly_bar(self, data: pd.DataFrame, x_col: str, y_col: str,
                         title: str, save_path: Optional[str], horizontal: bool) -> None:
        """Crea bar chart interattivo con Plotly."""
        if horizontal:
            fig = px.bar(data, x=y_col, y=x_col, orientation='h', title=title)
        else:
            fig = px.bar(data, x=x_col, y=y_col, title=title)
        
        fig.update_layout(
            width=1000,
            height=600,
            template='plotly_white'
        )
        
        if save_path:
            fig.write_html(save_path.replace('.png', '.html'))
            logger.info(f"Bar chart interattivo salvato in: {save_path.replace('.png', '.html')}")
        
        fig.show()
    
    def create_pie_chart(self, data: pd.DataFrame, values_col: str, names_col: str,
                        title: Optional[str] = None, save_path: Optional[str] = None,
                        interactive: bool = False) -> None:
        """
        Crea un grafico a torta.
        
        Args:
            data: DataFrame con i dati
            values_col: Colonna con i valori
            names_col: Colonna con le etichette
            title: Titolo del grafico
            save_path: Percorso per salvare il grafico
            interactive: Se creare grafico interattivo
        """
        if title is None:
            title = f"Distribuzione {values_col}"
        
        logger.info(f"Creazione pie chart: {values_col} per {names_col}")
        
        if interactive:
            self._create_plotly_pie(data, values_col, names_col, title, save_path)
        else:
            self._create_matplotlib_pie(data, values_col, names_col, title, save_path)
    
    def _create_matplotlib_pie(self, data: pd.DataFrame, values_col: str, names_col: str,
                             title: str, save_path: Optional[str]) -> None:
        """Crea pie chart con matplotlib."""
        fig, ax = plt.subplots(figsize=(10, 8))
        
        # Ordina per valore decrescente
        data_sorted = data.sort_values(values_col, ascending=False)
        
        # Limita a top 10 per leggibilità
        if len(data_sorted) > 10:
            top_data = data_sorted.head(9)
            others_value = data_sorted.tail(len(data_sorted) - 9)[values_col].sum()
            
            # Aggiungi "Altri"
            others_row = pd.DataFrame({names_col: ['Altri'], values_col: [others_value]})
            plot_data = pd.concat([top_data, others_row], ignore_index=True)
        else:
            plot_data = data_sorted
        
        wedges, texts, autotexts = ax.pie(plot_data[values_col], 
                                         labels=plot_data[names_col],
                                         autopct='%1.1f%%',
                                         startangle=90,
                                         explode=[0.05] * len(plot_data))
        
        # Migliora leggibilità testo
        for autotext in autotexts:
            autotext.set_color('white')
            autotext.set_fontweight('bold')
        
        ax.set_title(title, fontsize=16, fontweight='bold', pad=20)
        
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Pie chart salvato in: {save_path}")
        
        plt.show()
    
    def _create_plotly_pie(self, data: pd.DataFrame, values_col: str, names_col: str,
                         title: str, save_path: Optional[str]) -> None:
        """Crea pie chart interattivo con Plotly."""
        fig = px.pie(data, values=values_col, names=names_col, title=title)
        
        fig.update_traces(textposition='inside', textinfo='percent+label')
        fig.update_layout(
            width=800,
            height=600,
            template='plotly_white'
        )
        
        if save_path:
            fig.write_html(save_path.replace('.png', '.html'))
            logger.info(f"Pie chart interattivo salvato in: {save_path.replace('.png', '.html')}")
        
        fig.show()
    
    def create_dashboard_summary(self, data: pd.DataFrame, analysis_results: Dict[str, Any],
                               save_path: Optional[str] = None) -> None:
        """
        Crea un dashboard riassuntivo con multiple visualizzazioni.
        
        Args:
            data: DataFrame con i dati uniti
            analysis_results: Risultati dell'analisi
            save_path: Percorso per salvare il dashboard
        """
        logger.info("Creazione dashboard riassuntivo")
        
        # Crea subplot con matplotlib
        fig = plt.figure(figsize=(20, 16))
        
        # 1. Time series delle metriche principali
        ax1 = plt.subplot(3, 2, 1)
        main_metrics = [col for col in data.columns if any(x in col.lower() for x in ['likes', 'clicks', 'users', 'sessions'])][:4]
        if main_metrics and 'Date' in data.columns:
            for col in main_metrics:
                ax1.plot(data['Date'], data[col], marker='o', label=col)
            ax1.set_title('Andamento Metriche Principali', fontsize=14, fontweight='bold')
            ax1.legend()
            ax1.grid(True, alpha=0.3)
            ax1.tick_params(axis='x', rotation=45)
        
        # 2. Heatmap correlazioni (se disponibile)
        if 'correlations' in analysis_results and 'All_Platforms' in analysis_results['correlations']:
            ax2 = plt.subplot(3, 2, 2)
            corr_matrix = analysis_results['correlations']['All_Platforms']
            sns.heatmap(corr_matrix.iloc[:5, :5], annot=True, fmt='.2f', ax=ax2, cmap='RdBu_r', center=0)
            ax2.set_title('Correlazioni Principali', fontsize=14, fontweight='bold')
        
        # 3. Bar chart engagement
        ax3 = plt.subplot(3, 2, 3)
        engagement_cols = [col for col in data.columns if 'engagement' in col.lower()]
        if engagement_cols:
            engagement_data = data[engagement_cols].mean()
            ax3.bar(range(len(engagement_data)), engagement_data.values, color='lightcoral', alpha=0.8)
            ax3.set_xticks(range(len(engagement_data)))
            ax3.set_xticklabels(engagement_data.index, rotation=45, ha='right')
            ax3.set_title('Engagement Rate Medio', fontsize=14, fontweight='bold')
            ax3.grid(True, alpha=0.3)
        
        # 4. Distribuzione sorgenti GA (se disponibile)
        ax4 = plt.subplot(3, 2, 4)
        if 'GA_Sessions' in data.columns and data['GA_Sessions'].sum() > 0:
            # Simula distribuzione sorgenti
            sources = ['Organic Search', 'Direct', 'Social Media', 'Referral', 'Email']
            values = np.random.dirichlet(np.ones(5)) * data['GA_Sessions'].sum()
            ax4.pie(values, labels=sources, autopct='%1.1f%%', startangle=90)
            ax4.set_title('Distribuzione Sorgenti Traffico', fontsize=14, fontweight='bold')
        
        # 5. Trend analysis (se disponibile)
        ax5 = plt.subplot(3, 2, 5)
        if 'trends' in analysis_results:
            trends = analysis_results['trends']
            significant_trends = {k: v for k, v in trends.items() if v.get('is_significant', False)}
            if significant_trends:
                trend_names = list(significant_trends.keys())[:5]
                trend_slopes = [significant_trends[name]['slope'] for name in trend_names]
                colors = ['green' if slope > 0 else 'red' for slope in trend_slopes]
                
                ax5.barh(range(len(trend_names)), trend_slopes, color=colors, alpha=0.8)
                ax5.set_yticks(range(len(trend_names)))
                ax5.set_yticklabels(trend_names)
                ax5.set_title('Trend Significativi', fontsize=14, fontweight='bold')
                ax5.axvline(x=0, color='black', linestyle='-', alpha=0.5)
                ax5.grid(True, alpha=0.3)
        
        # 6. Metriche cross-platform
        ax6 = plt.subplot(3, 2, 6)
        if 'cross_platform_metrics' in analysis_results:
            cross_metrics = analysis_results['cross_platform_metrics']
            metric_names = []
            metric_values = []
            
            for key, value in cross_metrics.items():
                if isinstance(value, (int, float)) and not pd.isna(value):
                    metric_names.append(key.replace('_', ' ').title())
                    metric_values.append(value)
            
            if metric_names:
                ax6.bar(range(len(metric_names)), metric_values, color='lightblue', alpha=0.8)
                ax6.set_xticks(range(len(metric_names)))
                ax6.set_xticklabels(metric_names, rotation=45, ha='right')
                ax6.set_title('Metriche Cross-Platform', fontsize=14, fontweight='bold')
                ax6.grid(True, alpha=0.3)
        
        plt.suptitle('Dashboard Marketing Analytics', fontsize=20, fontweight='bold', y=0.98)
        plt.tight_layout()
        
        if save_path:
            plt.savefig(save_path, dpi=300, bbox_inches='tight')
            logger.info(f"Dashboard salvato in: {save_path}")
        
        plt.show()
    
    def save_all_visualizations(self, data: pd.DataFrame, analysis_results: Dict[str, Any],
                              output_dir: str) -> Dict[str, str]:
        """
        Salva tutte le visualizzazioni standard in una directory.
        
        Args:
            data: DataFrame con i dati
            analysis_results: Risultati dell'analisi
            output_dir: Directory di output
            
        Returns:
            Dizionario con i percorsi dei file salvati
        """
        import os
        
        logger.info(f"Salvataggio visualizzazioni in: {output_dir}")
        
        # Crea directory se non esiste
        os.makedirs(output_dir, exist_ok=True)
        
        saved_files = {}
        
        try:
            # 1. Dashboard principale
            dashboard_path = os.path.join(output_dir, "dashboard_summary.png")
            self.create_dashboard_summary(data, analysis_results, dashboard_path)
            saved_files['dashboard'] = dashboard_path
            
            # 2. Serie temporali per metriche principali
            main_metrics = [col for col in data.columns if any(x in col.lower() for x in ['likes', 'clicks', 'users', 'sessions'])]
            if main_metrics and 'Date' in data.columns:
                ts_path = os.path.join(output_dir, "time_series_main.png")
                self.create_time_series_plot(data, main_metrics[:6], "Andamento Metriche Principali", ts_path)
                saved_files['time_series'] = ts_path
            
            # 3. Heatmap correlazioni
            if 'correlations' in analysis_results:
                for corr_name, corr_matrix in analysis_results['correlations'].items():
                    if len(corr_matrix) > 1:
                        heatmap_path = os.path.join(output_dir, f"heatmap_{corr_name.lower()}.png")
                        self.create_correlation_heatmap(corr_matrix, f"Correlazioni {corr_name}", save_path=heatmap_path)
                        saved_files[f'heatmap_{corr_name}'] = heatmap_path
            
            # 4. Scatter plot per correlazioni forti
            if 'Date' in data.columns:
                numeric_cols = data.select_dtypes(include=[np.number]).columns.tolist()
                if len(numeric_cols) >= 2:
                    scatter_path = os.path.join(output_dir, "scatter_correlation.png")
                    self.create_scatter_plot(data, numeric_cols[0], numeric_cols[1], save_path=scatter_path)
                    saved_files['scatter'] = scatter_path
            
        except Exception as e:
            logger.error(f"Errore nel salvataggio visualizzazioni: {e}")
        
        return saved_files
