"""
Controller principale per l'orchestrazione dei dati e delle analisi.
Coordina l'importazione, pulizia, analisi e visualizzazione dei dati.
"""

import pandas as pd
import numpy as np
from typing import Optional, Dict, List, Any, Tuple
import logging
import os
from datetime import datetime, timedelta

# Import dei moduli personalizzati
from ..data.instagram_data import InstagramData
from ..data.linkedin_data import LinkedInData
from ..data.google_analytics_data import GoogleAnalyticsData
from ..analysis.analyzer import Analyzer
from ..analysis.correlations import CorrelationAnalyzer
from ..visualization.visualizer import Visualizer

logger = logging.getLogger(__name__)


class DataController:
    """Controller principale per la gestione del flusso di lavoro dell'analisi."""
    
    def __init__(self):
        # Inizializzazione componenti
        self.instagram_handler = InstagramData()
        self.linkedin_handler = LinkedInData()
        self.ga_handler = GoogleAnalyticsData()
        self.analyzer = Analyzer()
        self.correlation_analyzer = CorrelationAnalyzer()
        self.visualizer = Visualizer()
        
        # Stato dei dati
        self.instagram_data = None
        self.linkedin_data = None
        self.ga_data = None
        self.blog_data = None
        self.joined_data = None
        self.analysis_results = None
        
        # Configurazione
        self.output_dir = "data/output"
        self.current_session = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # Auto-configurazione GA4 API se disponibile
        self._auto_setup_ga4_api()
        
        logger.info("DataController inizializzato")
    
    def _auto_setup_ga4_api(self):
        """Configura automaticamente GA4 API usando il config.yaml."""
        try:
            from ..config import get_config
            config = get_config()
            
            if (config.get('api.google_analytics.enabled') and 
                self.ga_handler and 
                hasattr(self.ga_handler, 'setup_ga4_api')):
                
                success = self.ga_handler.setup_ga4_api()
                if success:
                    logger.info("GA4 API configurata automaticamente")
                else:
                    logger.warning("Configurazione automatica GA4 API fallita")
        except Exception as e:
            logger.warning(f"Errore auto-configurazione GA4: {e}")
    
    def load_data_file(self, file_path: str, encoding: str = 'utf-8') -> Optional[pd.DataFrame]:
        """
        Carica un file CSV generico e restituisce il DataFrame.
        
        Args:
            file_path: Percorso del file CSV
            encoding: Encoding del file
            
        Returns:
            DataFrame caricato o None se errore
        """
        try:
            logger.info(f"Caricamento file dati: {file_path}")
            
            # Prova diversi encoding se quello specificato fallisce
            encodings = [encoding, 'utf-8', 'latin-1', 'cp1252']
            
            for enc in encodings:
                try:
                    df = pd.read_csv(file_path, encoding=enc)
                    logger.info(f"File caricato con encoding {enc}: {len(df)} righe, {len(df.columns)} colonne")
                    return df
                except UnicodeDecodeError:
                    continue
                except Exception as e:
                    logger.warning(f"Errore con encoding {enc}: {e}")
                    continue
            
            # Se tutti gli encoding falliscono
            logger.error(f"Impossibile caricare il file {file_path} con nessun encoding")
            return None
            
        except Exception as e:
            logger.error(f"Errore caricamento file {file_path}: {e}")
            return None

    def load_data_from_dataframes(self, data_dict: Dict[str, pd.DataFrame]) -> Dict[str, bool]:
        """
        Carica dati direttamente da un dizionario di DataFrame.
        
        Args:
            data_dict: Dizionario con chiavi 'instagram', 'linkedin', 'google_analytics'
            
        Returns:
            Dizionario con risultati del caricamento per ogni piattaforma
        """
        results = {}
        
        try:
            # Carica Instagram
            if 'instagram' in data_dict and data_dict['instagram'] is not None:
                try:
                    self.instagram_data = data_dict['instagram']
                    results['instagram'] = True
                    logger.info(f"Instagram data caricati: {len(self.instagram_data)} righe")
                except Exception as e:
                    logger.error(f"Errore caricamento Instagram da DataFrame: {e}")
                    results['instagram'] = False
            else:
                results['instagram'] = False
            
            # Carica LinkedIn
            if 'linkedin' in data_dict and data_dict['linkedin'] is not None:
                try:
                    self.linkedin_data = data_dict['linkedin']
                    results['linkedin'] = True
                    logger.info(f"LinkedIn data caricati: {len(self.linkedin_data)} righe")
                except Exception as e:
                    logger.error(f"Errore caricamento LinkedIn da DataFrame: {e}")
                    results['linkedin'] = False
            else:
                results['linkedin'] = False
            
            # Carica Google Analytics
            if 'google_analytics' in data_dict and data_dict['google_analytics'] is not None:
                try:
                    self.ga_data = data_dict['google_analytics']
                    results['google_analytics'] = True
                    logger.info(f"Google Analytics data caricati: {len(self.ga_data)} righe")
                except Exception as e:
                    logger.error(f"Errore caricamento Google Analytics da DataFrame: {e}")
                    results['google_analytics'] = False
            else:
                results['google_analytics'] = False
            
            return results
            
        except Exception as e:
            logger.error(f"Errore caricamento dati da DataFrame: {e}")
            return {'instagram': False, 'linkedin': False, 'google_analytics': False}

    def load_instagram_data(self, file_path: str, encoding: str = 'utf-8') -> bool:
        """
        Carica e pulisce i dati Instagram.
        
        Args:
            file_path: Percorso del file CSV
            encoding: Encoding del file
            
        Returns:
            True se successo, False altrimenti
        """
        try:
            logger.info(f"Caricamento dati Instagram: {file_path}")
            
            # Carica dati raw
            self.instagram_handler.load_from_csv(file_path, encoding)
            
            # Pulisci e normalizza
            self.instagram_data = self.instagram_handler.clean_and_normalize()
            
            logger.info(f"Instagram data caricati: {len(self.instagram_data)} righe")
            return True
            
        except Exception as e:
            logger.error(f"Errore caricamento Instagram: {e}")
            return False
    
    def load_linkedin_data(self, file_path: str, encoding: str = 'utf-8') -> bool:
        """
        Carica e pulisce i dati LinkedIn.
        
        Args:
            file_path: Percorso del file CSV
            encoding: Encoding del file
            
        Returns:
            True se successo, False altrimenti
        """
        try:
            logger.info(f"Caricamento dati LinkedIn: {file_path}")
            
            # Carica dati raw
            self.linkedin_handler.load_from_csv(file_path, encoding)
            
            # Pulisci e normalizza
            self.linkedin_data = self.linkedin_handler.clean_and_normalize()
            
            logger.info(f"LinkedIn data caricati: {len(self.linkedin_data)} righe")
            return True
            
        except Exception as e:
            logger.error(f"Errore caricamento LinkedIn: {e}")
            return False
    
    def load_ga_data(self, file_path: str, encoding: str = 'utf-8') -> bool:
        """
        Carica e pulisce i dati Google Analytics.
        
        Args:
            file_path: Percorso del file CSV
            encoding: Encoding del file
            
        Returns:
            True se successo, False altrimenti
        """
        try:
            logger.info(f"Caricamento dati Google Analytics: {file_path}")
            
            # Carica dati raw
            self.ga_handler.load_from_csv(file_path, encoding)
            
            # Pulisci e normalizza
            self.ga_data = self.ga_handler.clean_and_normalize()
            
            logger.info(f"Google Analytics data caricati: {len(self.ga_data)} righe")
            return True
            
        except Exception as e:
            logger.error(f"Errore caricamento Google Analytics: {e}")
            return False

    def load_blog_data_from_ga4(self, start_date: str = None, end_date: str = None) -> bool:
        """
        Carica i dati del blog tramite API GA4.
        
        Args:
            start_date: Data inizio in formato YYYY-MM-DD (se None, usa periodo dati GA esistenti)
            end_date: Data fine in formato YYYY-MM-DD (se None, usa periodo dati GA esistenti)
            
        Returns:
            True se successo, False altrimenti
        """
        try:
            # Verifica se GA4 API è configurato, altrimenti prova a configurarlo
            if not hasattr(self.ga_handler, 'ga4_client') or self.ga_handler.ga4_client is None:
                logger.info("GA4 client non trovato, tentativo di configurazione automatica...")
                
                # Prova a configurare GA4 API
                setup_success = self.ga_handler.setup_ga4_api()
                if not setup_success:
                    logger.error("❌ Impossibile configurare GA4 API per il caricamento dati blog")
                    return False
                
                logger.info("✅ GA4 API configurato con successo")
            
            # Se non sono specificate le date, usa il periodo dei dati GA esistenti
            if start_date is None or end_date is None:
                if self.ga_data is not None and not self.ga_data.empty:
                    # Estrai il periodo dai dati GA esistenti
                    ga_dates = pd.to_datetime(self.ga_data['Date'], format='%d/%m/%Y', errors='coerce')
                    ga_dates = ga_dates.dropna()
                    
                    if not ga_dates.empty:
                        ga_start = ga_dates.min()
                        ga_end = ga_dates.max()
                        
                        # Converti nel formato richiesto dall'API (YYYY-MM-DD)
                        if start_date is None:
                            start_date = ga_start.strftime('%Y-%m-%d')
                        if end_date is None:
                            end_date = ga_end.strftime('%Y-%m-%d')
                            
                        logger.info(f"📅 Usando periodo dai dati GA esistenti: {start_date} - {end_date}")
                    else:
                        logger.warning("⚠️ Date non valide nei dati GA, uso periodo default")
                        # Fallback ai valori default
                        if end_date is None:
                            end_date = datetime.now().strftime('%Y-%m-%d')
                        if start_date is None:
                            start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
                else:
                    logger.info("📅 Nessun dato GA esistente, uso periodo default (ultimi 30 giorni)")
                    # Fallback ai valori default se non ci sono dati GA
                    if end_date is None:
                        end_date = datetime.now().strftime('%Y-%m-%d')
                    if start_date is None:
                        start_date = (datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d')
            
            logger.info(f"Caricamento dati blog da GA4 per periodo: {start_date} - {end_date}")
            
            # Usa il metodo appena creato nel GA4ApiClient
            blog_data = self.ga_handler.ga4_client.get_blog_metrics(
                start_date=start_date,
                end_date=end_date
            )
            
            if blog_data is not None and not blog_data.empty:
                self.blog_data = blog_data
                logger.info(f"✅ Dati blog caricati: {len(blog_data)} righe")
                logger.info(f"📊 Colonne: {list(blog_data.columns)}")
                logger.info(f"📈 Periodo blog: {blog_data['Date'].min()} - {blog_data['Date'].max()}")
                
                # Verifica sincronizzazione periodo se ci sono dati GA
                if self.ga_data is not None and not self.ga_data.empty:
                    ga_period = f"{self.ga_data['Date'].min()} - {self.ga_data['Date'].max()}"
                    blog_period = f"{blog_data['Date'].min()} - {blog_data['Date'].max()}"
                    logger.info(f"🔄 Confronto periodi - GA: {ga_period}, Blog: {blog_period}")
                
                return True
            else:
                logger.warning("⚠️ Nessun dato blog ricevuto da GA4")
                return False
                
        except Exception as e:
            logger.error(f"Errore caricamento dati blog: {e}")
            return False
    
    def join_all_data(self, period: str = 'D') -> bool:
        """
        Unisce tutti i dati caricati per data.
        
        Args:
            period: Periodo di aggregazione ('D', 'W', 'M')
            
        Returns:
            True se successo, False altrimenti
        """
        try:
            if not any([self.instagram_data is not None, 
                       self.linkedin_data is not None, 
                       self.ga_data is not None,
                       self.blog_data is not None]):
                raise ValueError("Nessun dato caricato")
            
            logger.info(f"Join dei dati per periodo: {period}")
            
            # Imposta dati nell'analyzer
            self.analyzer.set_data(
                instagram_df=self.instagram_data,
                linkedin_df=self.linkedin_data,
                ga_df=self.ga_data,
                blog_df=self.blog_data
            )
            
            # Esegui join
            self.joined_data = self.analyzer.join_data_by_date(period)
            
            # Imposta dati nel correlation analyzer
            self.correlation_analyzer.set_data(self.joined_data)
            
            logger.info(f"Dati uniti: {len(self.joined_data)} righe")
            return True
            
        except Exception as e:
            logger.error(f"Errore nel join dei dati: {e}")
            return False
    
    def run_complete_analysis(self) -> Dict[str, Any]:
        """
        Esegue l'analisi completa dei dati.
        
        Returns:
            Dizionario con tutti i risultati dell'analisi
        """
        if self.joined_data is None:
            raise ValueError("Eseguire prima il join dei dati")
        
        logger.info("Avvio analisi completa")
        
        try:
            # Ottieni summary dall'analyzer principale
            analysis_summary = self.analyzer.get_analysis_summary()
            
            # Aggiungi analisi di correlazione avanzate
            correlation_results = self._run_correlation_analysis()
            analysis_summary['advanced_correlations'] = correlation_results
            
            # Aggiungi statistiche descrittive per piattaforma
            platform_stats = self._get_platform_statistics()
            analysis_summary['platform_statistics'] = platform_stats
            
            # Salva risultati
            self.analysis_results = analysis_summary
            
            logger.info("Analisi completa completata")
            return analysis_summary
            
        except Exception as e:
            logger.error(f"Errore nell'analisi: {e}")
            raise
    
    def _run_correlation_analysis(self) -> Dict[str, Any]:
        """Esegue analisi di correlazione avanzate."""
        try:
            correlation_results = {}
            
            # Matrice di correlazione generale
            correlation_matrix = self.correlation_analyzer.calculate_correlation_matrix()
            correlation_results['correlation_matrix'] = correlation_matrix
            
            # Correlazioni più forti
            strong_correlations = self.correlation_analyzer.find_strongest_correlations(threshold=0.3)
            correlation_results['strong_correlations'] = strong_correlations
            
            # Test di significatività per correlazioni forti
            significance_tests = []
            for corr in strong_correlations[:10]:  # Top 10
                try:
                    test_result = self.correlation_analyzer.correlation_significance_test(
                        corr['variable_1'], corr['variable_2']
                    )
                    significance_tests.append({
                        'variables': f"{corr['variable_1']} vs {corr['variable_2']}",
                        **test_result
                    })
                except:
                    continue
            
            correlation_results['significance_tests'] = significance_tests
            
            return correlation_results
            
        except Exception as e:
            logger.warning(f"Errore nell'analisi correlazioni avanzate: {e}")
            return {}
    
    def _get_platform_statistics(self) -> Dict[str, Any]:
        """Calcola statistiche per ogni piattaforma."""
        platform_stats = {}
        
        try:
            # Statistiche Instagram
            if self.instagram_data is not None:
                platform_stats['Instagram'] = self.instagram_handler.get_summary_stats()
            
            # Statistiche LinkedIn
            if self.linkedin_data is not None:
                platform_stats['LinkedIn'] = self.linkedin_handler.get_summary_stats()
            
            # Statistiche Google Analytics
            if self.ga_data is not None:
                platform_stats['Google_Analytics'] = self.ga_handler.get_summary_stats()
            
        except Exception as e:
            logger.warning(f"Errore nel calcolo statistiche piattaforma: {e}")
        
        return platform_stats
    
    def generate_visualizations(self, output_dir: Optional[str] = None, 
                              interactive: bool = False) -> Dict[str, str]:
        """
        Genera tutte le visualizzazioni.
        
        Args:
            output_dir: Directory di output (None = usa default)
            interactive: Se generare grafici interattivi
            
        Returns:
            Dizionario con percorsi dei file generati
        """
        if self.joined_data is None or self.analysis_results is None:
            raise ValueError("Eseguire prima analisi completa")
        
        if output_dir is None:
            output_dir = os.path.join(self.output_dir, f"visualizations_{self.current_session}")
        
        logger.info(f"Generazione visualizzazioni in: {output_dir}")
        
        try:
            # Imposta modalità interattiva nel visualizer
            if interactive:
                self.visualizer = Visualizer()  # Reinizializza per modalità interattiva
            
            # Genera tutte le visualizzazioni standard
            saved_files = self.visualizer.save_all_visualizations(
                self.joined_data, self.analysis_results, output_dir
            )
            
            # Genera visualizzazioni aggiuntive
            additional_files = self._generate_additional_visualizations(output_dir, interactive)
            saved_files.update(additional_files)
            
            logger.info(f"Visualizzazioni generate: {len(saved_files)} file")
            return saved_files
            
        except Exception as e:
            logger.error(f"Errore generazione visualizzazioni: {e}")
            return {}
    
    def _generate_additional_visualizations(self, output_dir: str, 
                                          interactive: bool) -> Dict[str, str]:
        """Genera visualizzazioni aggiuntive specifiche."""
        additional_files = {}
        
        try:
            # Scatter plot per correlazioni forti
            if 'advanced_correlations' in self.analysis_results:
                strong_corr = self.analysis_results['advanced_correlations'].get('strong_correlations', [])
                
                for i, corr in enumerate(strong_corr[:3]):  # Top 3 correlazioni
                    try:
                        scatter_path = os.path.join(output_dir, f"scatter_correlation_{i+1}.png")
                        self.visualizer.create_scatter_plot(
                            self.joined_data,
                            corr['variable_1'],
                            corr['variable_2'],
                            title=f"Correlazione: {corr['variable_1']} vs {corr['variable_2']} (r={corr['correlation']:.3f})",
                            save_path=scatter_path,
                            interactive=interactive
                        )
                        additional_files[f'scatter_{i+1}'] = scatter_path
                    except:
                        continue
            
            # Grafici temporali per metriche di engagement
            engagement_cols = [col for col in self.joined_data.columns if 'engagement' in col.lower()]
            if engagement_cols and 'Date' in self.joined_data.columns:
                engagement_path = os.path.join(output_dir, "engagement_trends.png")
                self.visualizer.create_time_series_plot(
                    self.joined_data,
                    engagement_cols,
                    "Andamento Engagement Rate",
                    save_path=engagement_path,
                    interactive=interactive
                )
                additional_files['engagement_trends'] = engagement_path
            
            # Bar chart per metriche aggregate
            if 'cross_platform_metrics' in self.analysis_results:
                cross_metrics = self.analysis_results['cross_platform_metrics']
                if cross_metrics:
                    # Prepara dati per bar chart
                    metrics_df = pd.DataFrame([
                        {'Metric': k.replace('_', ' ').title(), 'Value': v}
                        for k, v in cross_metrics.items()
                        if isinstance(v, (int, float)) and not pd.isna(v) and v > 0
                    ])
                    
                    if not metrics_df.empty:
                        bar_path = os.path.join(output_dir, "cross_platform_metrics.png")
                        self.visualizer.create_bar_chart(
                            metrics_df,
                            'Metric',
                            'Value',
                            "Metriche Cross-Platform",
                            save_path=bar_path,
                            interactive=interactive
                        )
                        additional_files['cross_platform_bar'] = bar_path
            
        except Exception as e:
            logger.warning(f"Errore generazione visualizzazioni aggiuntive: {e}")
        
        return additional_files
    
    def export_results(self, output_dir: Optional[str] = None) -> Dict[str, str]:
        """
        Esporta tutti i risultati in file.
        
        Args:
            output_dir: Directory di output
            
        Returns:
            Dizionario con percorsi dei file esportati
        """
        if output_dir is None:
            output_dir = os.path.join(self.output_dir, f"export_{self.current_session}")
        
        os.makedirs(output_dir, exist_ok=True)
        
        logger.info(f"Esportazione risultati in: {output_dir}")
        
        exported_files = {}
        
        try:
            # Esporta dati puliti
            if self.instagram_data is not None:
                instagram_path = os.path.join(output_dir, "instagram_clean.csv")
                self.instagram_data.to_csv(instagram_path, index=False)
                exported_files['instagram_clean'] = instagram_path
            
            if self.linkedin_data is not None:
                linkedin_path = os.path.join(output_dir, "linkedin_clean.csv")
                self.linkedin_data.to_csv(linkedin_path, index=False)
                exported_files['linkedin_clean'] = linkedin_path
            
            if self.ga_data is not None:
                ga_path = os.path.join(output_dir, "google_analytics_clean.csv")
                self.ga_data.to_csv(ga_path, index=False)
                exported_files['ga_clean'] = ga_path
            
            # Esporta dati uniti
            if self.joined_data is not None:
                joined_path = os.path.join(output_dir, "joined_data.csv")
                self.joined_data.to_csv(joined_path, index=False)
                exported_files['joined_data'] = joined_path
            
            # Esporta risultati analisi
            if self.analysis_results is not None:
                import json
                
                # Converte risultati in formato serializzabile
                serializable_results = self._make_serializable(self.analysis_results)
                
                results_path = os.path.join(output_dir, "analysis_results.json")
                with open(results_path, 'w', encoding='utf-8') as f:
                    json.dump(serializable_results, f, indent=2, ensure_ascii=False, default=str)
                exported_files['analysis_results'] = results_path
            
            # Esporta report riassuntivo
            report_path = os.path.join(output_dir, "executive_summary.txt")
            self._generate_text_report(report_path)
            exported_files['executive_summary'] = report_path
            
            logger.info(f"Risultati esportati: {len(exported_files)} file")
            return exported_files
            
        except Exception as e:
            logger.error(f"Errore esportazione: {e}")
            return exported_files
    
    def _make_serializable(self, obj: Any) -> Any:
        """Converte oggetti in formato serializzabile JSON."""
        if isinstance(obj, dict):
            return {k: self._make_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, list):
            return [self._make_serializable(item) for item in obj]
        elif isinstance(obj, pd.DataFrame):
            return obj.to_dict('records')
        elif isinstance(obj, pd.Series):
            return obj.to_dict()
        elif isinstance(obj, (pd.Timestamp, datetime)):
            return obj.isoformat()
        elif isinstance(obj, np.integer):
            return int(obj)
        elif isinstance(obj, np.floating):
            return float(obj)
        elif isinstance(obj, np.ndarray):
            return obj.tolist()
        elif pd.isna(obj):
            return None
        else:
            return obj
    
    def _generate_text_report(self, file_path: str) -> None:
        """Genera un report testuale riassuntivo."""
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write("=== MARKETING ANALYTICS - EXECUTIVE SUMMARY ===\n\n")
                f.write(f"Report generato il: {datetime.now().strftime('%d/%m/%Y %H:%M:%S')}\n\n")
                
                # Overview dati
                if self.analysis_results and 'data_overview' in self.analysis_results:
                    overview = self.analysis_results['data_overview']
                    f.write("1. PANORAMICA DATI\n")
                    f.write(f"   - Piattaforme analizzate: {', '.join(overview.get('platforms_analyzed', []))}\n")
                    
                    # Formatta le date in italiano
                    date_range = overview.get('date_range', {})
                    start_date = date_range.get('start', 'N/A')
                    end_date = date_range.get('end', 'N/A')
                    
                    # Converti in formato italiano se sono date valide
                    if start_date != 'N/A' and hasattr(start_date, 'strftime'):
                        start_date = start_date.strftime('%d/%m/%Y')
                    if end_date != 'N/A' and hasattr(end_date, 'strftime'):
                        end_date = end_date.strftime('%d/%m/%Y')
                        
                    f.write(f"   - Periodo analisi: {start_date} - {end_date}\n")
                    f.write(f"   - Record totali: {overview.get('total_records', 'N/A')}\n\n")
                
                # Insights principali
                if self.analysis_results and 'top_insights' in self.analysis_results:
                    f.write("2. INSIGHTS PRINCIPALI\n")
                    for i, insight in enumerate(self.analysis_results['top_insights'][:10], 1):
                        f.write(f"   {i}. {insight}\n")
                    f.write("\n")
                
                # Metriche cross-platform
                if self.analysis_results and 'cross_platform_metrics' in self.analysis_results:
                    cross_metrics = self.analysis_results['cross_platform_metrics']
                    f.write("3. METRICHE AGGREGATE\n")
                    for metric, value in cross_metrics.items():
                        if isinstance(value, (int, float)) and not pd.isna(value):
                            f.write(f"   - {metric.replace('_', ' ').title()}: {value:,.2f}\n")
                    f.write("\n")
                
                # Correlazioni forti
                if (self.analysis_results and 'advanced_correlations' in self.analysis_results 
                    and 'strong_correlations' in self.analysis_results['advanced_correlations']):
                    strong_corr = self.analysis_results['advanced_correlations']['strong_correlations']
                    f.write("4. CORRELAZIONI PRINCIPALI\n")
                    for i, corr in enumerate(strong_corr[:5], 1):
                        f.write(f"   {i}. {corr['variable_1']} ↔ {corr['variable_2']}: r={corr['correlation']:.3f} ({corr['relationship_type']})\n")
                    f.write("\n")
                
                f.write("=== FINE REPORT ===\n")
                
        except Exception as e:
            logger.warning(f"Errore generazione report testuale: {e}")
    
    def get_data_status(self) -> Dict[str, bool]:
        """
        Restituisce lo stato dei dati caricati.
        
        Returns:
            Dizionario con stato di ogni piattaforma
        """
        return {
            'Instagram': self.instagram_data is not None,
            'LinkedIn': self.linkedin_data is not None,
            'Google_Analytics': self.ga_data is not None,
            'Blog': self.blog_data is not None,
            'Joined': self.joined_data is not None,
            'Analysis_Complete': self.analysis_results is not None
        }
    
    def get_all_data(self) -> Dict[str, Optional[pd.DataFrame]]:
        """
        Restituisce tutti i dati caricati delle piattaforme.
        
        Returns:
            Dizionario con i dati di ogni piattaforma (o None se non caricati)
        """
        return {
            'instagram': self.instagram_data,
            'linkedin': self.linkedin_data,
            'google_analytics': self.ga_data,
            'blog': self.blog_data
        }
    
    
    def get_api_config_status(self) -> Dict[str, bool]:
        """
        Restituisce lo stato di configurazione delle API.
        
        Returns:
            Dizionario con stato di configurazione di ogni API
        """
        try:
            from ..api.instagram_api import InstagramAPI
            from ..api.linkedin_api import LinkedInAPI  
            from ..api.google_analytics_api import GoogleAnalyticsAPI
            
            ig_api = InstagramAPI()
            li_api = LinkedInAPI()
            ga_api = GoogleAnalyticsAPI()
            
            return {
                'Instagram_API': ig_api.is_configured(),
                'LinkedIn_API': li_api.is_configured(),
                'Google_Analytics_API': ga_api.is_configured()
            }
        except Exception as e:
            logger.error(f"Error checking API configuration status: {e}")
            return {
                'Instagram_API': False,
                'LinkedIn_API': False,
                'Google_Analytics_API': False
            }
    
    def reset_data(self) -> None:
        """Reset di tutti i dati caricati."""
        self.instagram_data = None
        self.linkedin_data = None
        self.ga_data = None
        self.joined_data = None
        self.analysis_results = None
        
        # Reset handlers
        self.instagram_handler = InstagramData()
        self.linkedin_handler = LinkedInData()
        self.ga_handler = GoogleAnalyticsData()
        self.analyzer = Analyzer()
        self.correlation_analyzer = CorrelationAnalyzer()
        
        logger.info("Reset dati completato")
    
    def get_joined_data(self) -> Optional[pd.DataFrame]:
        """
        Restituisce i dati uniti (joined) se disponibili.
        
        Returns:
            Optional[pd.DataFrame]: DataFrame dei dati uniti o None se non disponibili
        """
        return self.joined_data
    
    def get_analysis_results(self) -> Optional[Dict[str, Any]]:
        """
        Restituisce i risultati dell'analisi se disponibili.
        
        Returns:
            Optional[Dict[str, Any]]: Risultati dell'analisi o None se non disponibili
        """
        return self.analysis_results
    
    def has_joined_data(self) -> bool:
        """
        Verifica se i dati uniti sono disponibili.
        
        Returns:
            bool: True se i dati uniti sono disponibili
        """
        return self.joined_data is not None and not self.joined_data.empty
    
    def load_data(self, platform: str, file_path: str, encoding: str = 'utf-8') -> Dict[str, Any]:
        """
        Carica dati per una piattaforma specifica.
        
        Args:
            platform (str): Nome della piattaforma ('instagram', 'linkedin', 'google_analytics')
            file_path (str): Percorso del file CSV
            encoding (str): Encoding del file
            
        Returns:
            Dict[str, Any]: Risultato del caricamento con 'success' e eventuale 'error'
        """
        try:
            if platform.lower() == 'instagram':
                success = self.load_instagram_data(file_path, encoding)
            elif platform.lower() == 'linkedin':
                success = self.load_linkedin_data(file_path, encoding)
            elif platform.lower() in ['google_analytics', 'ga']:
                success = self.load_ga_data(file_path, encoding)
            else:
                return {
                    'success': False,
                    'error': f"Piattaforma non supportata: {platform}"
                }
            
            if success:
                return {
                    'success': True,
                    'message': f"Dati {platform} caricati con successo"
                }
            else:
                return {
                    'success': False,
                    'error': f"Errore nel caricamento dati {platform}"
                }
                
        except Exception as e:
            logger.error(f"Errore caricamento {platform}: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
