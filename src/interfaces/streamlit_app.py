"""
Dashboard web con Streamlit per l'applicazione di marketing analytics.
Fornisce un'interfaccia web moderna e interattiva.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import io
import sys
import os
from typing import Optional, Dict, Any
import logging

# Aggiungi il path del progetto
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from ..controllers.data_controller import DataController
except ImportError:
    # Fallback per esecuzione diretta
    sys.path.append(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    from src.controllers.data_controller import DataController

# Configurazione logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Configurazione pagina Streamlit
st.set_page_config(
    page_title="Marketing Analytics Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS personalizzato
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1e3a8a;
        text-align: center;
        margin-bottom: 2rem;
    }
    
    .metric-card {
        background-color: #f8fafc;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #3b82f6;
        margin: 0.5rem 0;
    }
    
    .status-success {
        color: #10b981;
        font-weight: bold;
    }
    
    .status-error {
        color: #ef4444;
        font-weight: bold;
    }
    
    .insight-box {
        background-color: #fef3c7;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #f59e0b;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)


class StreamlitDashboard:
    """Classe per il dashboard Streamlit."""
    
    def __init__(self):
        # Inizializza controller nella sessione se non esiste
        if 'controller' not in st.session_state:
            st.session_state.controller = DataController()
        
        # Inizializza stato della sessione
        if 'data_loaded' not in st.session_state:
            st.session_state.data_loaded = {
                'instagram': False,
                'linkedin': False,
                'google_analytics': False
            }
        
        if 'analysis_complete' not in st.session_state:
            st.session_state.analysis_complete = False
        
        if 'joined_data' not in st.session_state:
            st.session_state.joined_data = None
        
        if 'analysis_results' not in st.session_state:
            st.session_state.analysis_results = None
    
    def render_header(self):
        """Renderizza l'header del dashboard."""
        st.markdown('<h1 class="main-header">📊 Marketing Analytics Dashboard</h1>', 
                   unsafe_allow_html=True)
        st.markdown("**Analisi e correlazione metriche di marketing tra social media e traffico web**")
        st.markdown("---")
    
    def render_sidebar(self):
        """Renderizza la sidebar con controlli."""
        st.sidebar.header("🎛️ Controlli")
        
        # Sezione caricamento dati
        st.sidebar.subheader("📁 Caricamento Dati")
        
        # Upload Instagram
        instagram_file = st.sidebar.file_uploader(
            "File Instagram CSV",
            type=['csv'],
            key='instagram_upload',
            help="Formato: Date,Post_ID,Likes,Comments,Profile_Views,Link_Clicks"
        )
        
        # Upload LinkedIn
        linkedin_file = st.sidebar.file_uploader(
            "File LinkedIn CSV",
            type=['csv'],
            key='linkedin_upload',
            help="Formato: Date,Post_ID,Likes,Comments,Shares,Link_Clicks,Impressions"
        )
        
        # Upload Google Analytics
        ga_file = st.sidebar.file_uploader(
            "File Google Analytics CSV",
            type=['csv'],
            key='ga_upload',
            help="Formato: Date,Users,Sessions,Source_Medium,Pageviews,Link_Clicks,Conversions"
        )
        
        # Processamento upload
        self.process_uploads(instagram_file, linkedin_file, ga_file)
        
        # Configurazione analisi
        st.sidebar.subheader("⚙️ Configurazione")
        
        period = st.sidebar.selectbox(
            "Periodo Aggregazione",
            ['D', 'W', 'M'],
            format_func=lambda x: {'D': 'Giornaliero', 'W': 'Settimanale', 'M': 'Mensile'}[x],
            key='aggregation_period'
        )
        
        # Bottoni azione
        st.sidebar.subheader("🚀 Azioni")
        
        if st.sidebar.button("🔗 Unisci Dati", use_container_width=True):
            self.join_data(period)
        
        if st.sidebar.button("🔍 Analizza", use_container_width=True):
            self.run_analysis()
        
        if st.sidebar.button("📊 Genera Dati Esempio", use_container_width=True):
            self.generate_sample_data()
        
        if st.sidebar.button("🔄 Reset", use_container_width=True):
            self.reset_data()
        
        # Status
        st.sidebar.subheader("📊 Status")
        self.render_status()
    
    def process_uploads(self, instagram_file, linkedin_file, ga_file):
        """Processa i file caricati."""
        # Instagram
        if instagram_file is not None and not st.session_state.data_loaded['instagram']:
            try:
                with st.spinner("Caricamento dati Instagram..."):
                    # Salva temporaneamente il file
                    temp_path = f"temp_instagram_{instagram_file.name}"
                    with open(temp_path, "wb") as f:
                        f.write(instagram_file.getbuffer())
                    
                    success = st.session_state.controller.load_instagram_data(temp_path)
                    
                    # Rimuovi file temporaneo
                    os.remove(temp_path)
                    
                    if success:
                        st.session_state.data_loaded['instagram'] = True
                        st.sidebar.success("✅ Instagram caricato!")
                    else:
                        st.sidebar.error("❌ Errore caricamento Instagram")
            except Exception as e:
                st.sidebar.error(f"❌ Errore Instagram: {e}")
        
        # LinkedIn
        if linkedin_file is not None and not st.session_state.data_loaded['linkedin']:
            try:
                with st.spinner("Caricamento dati LinkedIn..."):
                    temp_path = f"temp_linkedin_{linkedin_file.name}"
                    with open(temp_path, "wb") as f:
                        f.write(linkedin_file.getbuffer())
                    
                    success = st.session_state.controller.load_linkedin_data(temp_path)
                    os.remove(temp_path)
                    
                    if success:
                        st.session_state.data_loaded['linkedin'] = True
                        st.sidebar.success("✅ LinkedIn caricato!")
                    else:
                        st.sidebar.error("❌ Errore caricamento LinkedIn")
            except Exception as e:
                st.sidebar.error(f"❌ Errore LinkedIn: {e}")
        
        # Google Analytics
        if ga_file is not None and not st.session_state.data_loaded['google_analytics']:
            try:
                with st.spinner("Caricamento dati Google Analytics..."):
                    temp_path = f"temp_ga_{ga_file.name}"
                    with open(temp_path, "wb") as f:
                        f.write(ga_file.getbuffer())
                    
                    success = st.session_state.controller.load_ga_data(temp_path)
                    os.remove(temp_path)
                    
                    if success:
                        st.session_state.data_loaded['google_analytics'] = True
                        st.sidebar.success("✅ Google Analytics caricato!")
                    else:
                        st.sidebar.error("❌ Errore caricamento GA")
            except Exception as e:
                st.sidebar.error(f"❌ Errore GA: {e}")
    
    def render_status(self):
        """Renderizza lo status dei dati caricati."""
        status = st.session_state.controller.get_data_status()
        
        for platform, loaded in status.items():
            if platform == 'Analysis_Complete':
                continue
                
            platform_name = platform.replace('_', ' ')
            if loaded:
                st.sidebar.markdown(f'<span class="status-success">✅ {platform_name}</span>', 
                                  unsafe_allow_html=True)
            else:
                st.sidebar.markdown(f'<span class="status-error">❌ {platform_name}</span>', 
                                  unsafe_allow_html=True)
        
        if status.get('Analysis_Complete', False):
            st.sidebar.markdown('<span class="status-success">✅ Analisi Completata</span>', 
                              unsafe_allow_html=True)
    
    def join_data(self, period):
        """Unisce i dati delle piattaforme."""
        if not any(st.session_state.data_loaded.values()):
            st.error("❌ Caricare almeno una piattaforma prima del join")
            return
        
        try:
            with st.spinner(f"Unione dati con aggregazione {period}..."):
                success = st.session_state.controller.join_all_data(period)
                
                if success:
                    st.session_state.joined_data = st.session_state.controller.joined_data
                    st.success("✅ Dati uniti con successo!")
                    st.rerun()
                else:
                    st.error("❌ Errore nell'unione dei dati")
        except Exception as e:
            st.error(f"❌ Errore: {e}")
    
    def run_analysis(self):
        """Esegue l'analisi completa."""
        if st.session_state.joined_data is None:
            st.error("❌ Eseguire prima il join dei dati")
            return
        
        try:
            with st.spinner("Esecuzione analisi completa..."):
                results = st.session_state.controller.run_complete_analysis()
                st.session_state.analysis_results = results
                st.session_state.analysis_complete = True
                st.success("✅ Analisi completata!")
                st.rerun()
        except Exception as e:
            st.error(f"❌ Errore nell'analisi: {e}")
    
    def generate_sample_data(self):
        """Sample data generation is disabled - only real data is used."""
        st.info("📝 Sample data generation is disabled.")
        st.write("This application now uses only real data from:")
        st.write("• Configured APIs (Google Analytics, Instagram, LinkedIn)")
        st.write("• Imported CSV/Excel files")
        st.write("")
        st.write("💡 To load real data:")
        st.write("• Configure your APIs in config/config.yaml")
        st.write("• Use the file upload sections to import real data files")
    
    def reset_data(self):
        """Reset di tutti i dati."""
        st.session_state.controller.reset_data()
        st.session_state.data_loaded = {
            'instagram': False,
            'linkedin': False,
            'google_analytics': False
        }
        st.session_state.analysis_complete = False
        st.session_state.joined_data = None
        st.session_state.analysis_results = None
        
        st.success("🔄 Reset completato!")
        st.rerun()
    
    def render_overview_tab(self):
        """Renderizza il tab overview."""
        if st.session_state.analysis_results is None:
            st.info("📋 Eseguire prima l'analisi per visualizzare l'overview")
            return
        
        results = st.session_state.analysis_results
        
        # Metriche principali
        if 'cross_platform_metrics' in results:
            metrics = results['cross_platform_metrics']
            
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                total_reach = metrics.get('Total_Reach', 0)
                st.metric("👥 Total Reach", f"{total_reach:,.0f}")
            
            with col2:
                total_engagement = metrics.get('Total_Engagement', 0)
                st.metric("❤️ Total Engagement", f"{total_engagement:,.0f}")
            
            with col3:
                total_clicks = metrics.get('Total_Clicks', 0)
                st.metric("🖱️ Total Clicks", f"{total_clicks:,.0f}")
            
            with col4:
                conversion_rate = metrics.get('Click_to_Conversion_Rate', 0)
                st.metric("💰 Conversion Rate", f"{conversion_rate:.2f}%")
        
        # Overview dati
        if 'data_overview' in results:
            overview = results['data_overview']
            
            st.subheader("📊 Panoramica Dati")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("**Piattaforme Analizzate:**")
                for platform in overview.get('platforms_analyzed', []):
                    st.markdown(f"• {platform}")
            
            with col2:
                date_range = overview.get('date_range', {})
                start_date = date_range.get('start', 'N/A')
                end_date = date_range.get('end', 'N/A')
                
                # Formatta le date in italiano
                if start_date != 'N/A' and hasattr(start_date, 'strftime'):
                    start_date = start_date.strftime('%d/%m/%Y')
                if end_date != 'N/A' and hasattr(end_date, 'strftime'):
                    end_date = end_date.strftime('%d/%m/%Y')
                
                st.markdown("**Periodo Analisi:**")
                st.markdown(f"Dal: {start_date}")
                st.markdown(f"Al: {end_date}")
                st.markdown(f"**Record Totali:** {overview.get('total_records', 'N/A')}")
        
        # Top insights
        if 'top_insights' in results and results['top_insights']:
            st.subheader("💡 Insights Principali")
            
            for i, insight in enumerate(results['top_insights'][:10], 1):
                st.markdown(f'<div class="insight-box">{i}. {insight}</div>', 
                          unsafe_allow_html=True)
    
    def render_visualizations_tab(self):
        """Renderizza il tab visualizzazioni."""
        if st.session_state.joined_data is None:
            st.info("📊 Unire prima i dati per visualizzare i grafici")
            return
        
        data = st.session_state.joined_data
        
        # Selezione metriche da visualizzare
        st.subheader("📈 Visualizzazioni Interattive")
        
        # Grafici temporali
        st.subheader("⏰ Serie Temporali")
        
        # Filtra colonne numeriche
        numeric_cols = [col for col in data.columns if col != 'Date' and data[col].dtype in ['int64', 'float64']]
        
        if numeric_cols and 'Date' in data.columns:
            selected_metrics = st.multiselect(
                "Seleziona metriche da visualizzare:",
                numeric_cols,
                default=numeric_cols[:4] if len(numeric_cols) >= 4 else numeric_cols
            )
            
            if selected_metrics:
                fig = go.Figure()
                
                for metric in selected_metrics:
                    fig.add_trace(go.Scatter(
                        x=data['Date'],
                        y=data[metric],
                        mode='lines+markers',
                        name=metric,
                        line=dict(width=2),
                        marker=dict(size=4)
                    ))
                
                fig.update_layout(
                    title="Andamento Temporale Metriche",
                    xaxis_title="Data",
                    yaxis_title="Valore",
                    hovermode='x unified',
                    height=500
                )
                
                st.plotly_chart(fig, use_container_width=True)
        
        # Heatmap correlazioni
        if st.session_state.analysis_results and 'correlations' in st.session_state.analysis_results:
            st.subheader("🔥 Heatmap Correlazioni")
            
            correlations = st.session_state.analysis_results['correlations']
            
            # Selezione tipo correlazione
            corr_type = st.selectbox(
                "Tipo di correlazione:",
                list(correlations.keys())
            )
            
            if corr_type in correlations:
                corr_matrix = correlations[corr_type]
                
                fig = px.imshow(
                    corr_matrix,
                    text_auto='.2f',
                    aspect="auto",
                    color_continuous_scale='RdBu_r',
                    color_continuous_midpoint=0,
                    title=f"Matrice Correlazione - {corr_type}"
                )
                
                fig.update_layout(height=600)
                st.plotly_chart(fig, use_container_width=True)
        
        # Scatter plot
        st.subheader("📊 Scatter Plot")
        
        if len(numeric_cols) >= 2:
            col1, col2 = st.columns(2)
            
            with col1:
                x_var = st.selectbox("Variabile X:", numeric_cols, key='scatter_x')
            
            with col2:
                y_var = st.selectbox("Variabile Y:", numeric_cols, 
                                   index=1 if len(numeric_cols) > 1 else 0, key='scatter_y')
            
            if x_var != y_var:
                fig = px.scatter(
                    data, 
                    x=x_var, 
                    y=y_var,
                    title=f"Relazione: {x_var} vs {y_var}",
                    trendline="ols"
                )
                
                fig.update_layout(height=500)
                st.plotly_chart(fig, use_container_width=True)
    
    def render_data_tab(self):
        """Renderizza il tab dati."""
        if st.session_state.joined_data is None:
            st.info("📋 Unire prima i dati per visualizzare la tabella")
            return
        
        data = st.session_state.joined_data
        
        st.subheader("📋 Dati Uniti")
        
        # Informazioni dataset
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("📊 Righe", len(data))
        
        with col2:
            st.metric("📈 Colonne", len(data.columns))
        
        with col3:
            date_range = data['Date'].max() - data['Date'].min()
            st.metric("📅 Giorni", date_range.days)
        
        # Filtri
        st.subheader("🔍 Filtri")
        
        col1, col2 = st.columns(2)
        
        with col1:
            if 'Date' in data.columns:
                date_range = st.date_input(
                    "Intervallo Date:",
                    value=(data['Date'].min().date(), data['Date'].max().date()),
                    min_value=data['Date'].min().date(),
                    max_value=data['Date'].max().date()
                )
        
        with col2:
            # Selezione colonne da mostrare
            columns_to_show = st.multiselect(
                "Colonne da visualizzare:",
                data.columns.tolist(),
                default=data.columns.tolist()[:10]
            )
        
        # Applica filtri
        filtered_data = data.copy()
        
        if len(date_range) == 2 and 'Date' in data.columns:
            start_date, end_date = date_range
            filtered_data = filtered_data[
                (filtered_data['Date'].dt.date >= start_date) & 
                (filtered_data['Date'].dt.date <= end_date)
            ]
        
        if columns_to_show:
            filtered_data = filtered_data[columns_to_show]
        
        # Visualizza tabella
        st.dataframe(filtered_data, use_container_width=True, height=400)
        
        # Statistiche descrittive
        if st.checkbox("📊 Mostra statistiche descrittive"):
            numeric_data = filtered_data.select_dtypes(include=[np.number])
            if not numeric_data.empty:
                st.subheader("📊 Statistiche Descrittive")
                st.dataframe(numeric_data.describe(), use_container_width=True)
    
    def render_export_tab(self):
        """Renderizza il tab export."""
        if st.session_state.analysis_results is None:
            st.info("💾 Completare prima l'analisi per esportare i risultati")
            return
        
        st.subheader("💾 Export Risultati")
        
        # Opzioni export
        col1, col2 = st.columns(2)
        
        with col1:
            export_data = st.checkbox("📊 Esporta dati uniti", value=True)
            export_analysis = st.checkbox("🔍 Esporta risultati analisi", value=True)
        
        with col2:
            export_visualizations = st.checkbox("📈 Genera visualizzazioni", value=True)
            interactive_viz = st.checkbox("🎯 Visualizzazioni interattive", value=False)
        
        if st.button("💾 Esporta Risultati", use_container_width=True):
            try:
                with st.spinner("Esportazione in corso..."):
                    # Export tramite controller
                    exported_files = st.session_state.controller.export_results()
                    
                    if export_visualizations:
                        viz_files = st.session_state.controller.generate_visualizations(
                            interactive=interactive_viz
                        )
                        exported_files.update(viz_files)
                    
                    if exported_files:
                        st.success(f"✅ {len(exported_files)} file esportati!")
                        
                        # Mostra lista file
                        st.subheader("📁 File Generati")
                        for name, path in exported_files.items():
                            st.markdown(f"• **{name}**: `{path}`")
                    else:
                        st.warning("⚠️ Nessun file esportato")
                        
            except Exception as e:
                st.error(f"❌ Errore nell'export: {e}")
        
        # Download dati attuali
        if st.session_state.joined_data is not None:
            st.subheader("⬇️ Download Diretto")
            
            # Converti in CSV
            csv_buffer = io.StringIO()
            st.session_state.joined_data.to_csv(csv_buffer, index=False)
            csv_data = csv_buffer.getvalue()
            
            st.download_button(
                label="📥 Scarica Dati CSV",
                data=csv_data,
                file_name="marketing_analytics_data.csv",
                mime="text/csv"
            )
        
        # Report JSON
        if st.session_state.analysis_results is not None:
            import json
            
            # Converti risultati in JSON serializzabile
            def make_serializable(obj):
                if isinstance(obj, dict):
                    return {k: make_serializable(v) for k, v in obj.items()}
                elif isinstance(obj, list):
                    return [make_serializable(item) for item in obj]
                elif isinstance(obj, pd.DataFrame):
                    return obj.to_dict('records')
                elif isinstance(obj, pd.Series):
                    return obj.to_dict()
                elif isinstance(obj, (pd.Timestamp, pd.Timedelta)):
                    return str(obj)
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
            
            serializable_results = make_serializable(st.session_state.analysis_results)
            json_data = json.dumps(serializable_results, indent=2, default=str)
            
            st.download_button(
                label="📥 Scarica Report JSON",
                data=json_data,
                file_name="marketing_analytics_report.json",
                mime="application/json"
            )
    
    def run(self):
        """Esegue il dashboard."""
        self.render_header()
        self.render_sidebar()
        
        # Tab principali
        tab1, tab2, tab3, tab4 = st.tabs(["📊 Overview", "📈 Visualizzazioni", "📋 Dati", "💾 Export"])
        
        with tab1:
            self.render_overview_tab()
        
        with tab2:
            self.render_visualizations_tab()
        
        with tab3:
            self.render_data_tab()
        
        with tab4:
            self.render_export_tab()


def main():
    """Funzione principale per avviare il dashboard Streamlit."""
    dashboard = StreamlitDashboard()
    dashboard.run()


if __name__ == "__main__":
    main()
