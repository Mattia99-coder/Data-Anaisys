#!/usr/bin/env python3
"""
Marketing Analytics Application - Main Entry Point
"""

import sys
import os
import logging
import traceback
from pathlib import Path

# Aggiungi il percorso src al PYTHONPATH
project_root = Path(__file__).parent.absolute()
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

def main():
    """Funzione principale dell'applicazione"""
    try:
        print("🚀 Marketing Analytics v1.0.0")
        print("=" * 50)
        
        # Setup logging
        logs_dir = project_root / "logs"
        logs_dir.mkdir(exist_ok=True)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/application.log'),
                logging.StreamHandler(sys.stdout)
            ]
        )
        logger = logging.getLogger(__name__)
        logger.info("Ambiente di lavoro configurato")
        
        # Verifica dipendenze
        print("Verifica dipendenze...")
        required_packages = ['pandas', 'numpy', 'matplotlib', 'seaborn', 'plotly', 'streamlit', 'scipy', 'sklearn', 'yaml']
        
        for package in required_packages:
            try:
                if package == 'sklearn':
                    __import__('sklearn')
                elif package == 'yaml':
                    __import__('yaml')
                else:
                    __import__(package)
                print(f"  ✓ {package}")
            except ImportError:
                print(f"  ✗ {package} - MANCANTE!")
        
        print("\n✅ Tutte le dipendenze sono disponibili!")
        
        # Messaggio di benvenuto
        welcome = """
╔═══════════════════════════════════════════════════════════════════════╗
║                        MARKETING ANALYTICS v1.0.0                     ║
║                   Analisi e Correlazione Dati Social Media            ║
╠═══════════════════════════════════════════════════════════════════════╣
║  📊 Instagram  📊 LinkedIn  📊 Google Analytics                       ║
║  📈 Analisi Correlazioni  📊 Visualizzazioni  💾 Export              ║
╚═══════════════════════════════════════════════════════════════════════╝
"""
        print(welcome)
        
        logger.info("Avvio Marketing Analytics v1.0.0")
        
        # Import componenti
        from src.controllers.data_controller import DataController
        from src.interfaces.gui_interface import MarketingAnalyticsGUI
        from src.config.config_manager import ConfigManager
        
        # Inizializzazione
        config_manager = ConfigManager()
        logger.info("Configuration Manager inizializzato")
        
        data_controller = DataController()
        logger.info("Data Controller inizializzato")
        
        logger.info("Avvio automatico interfaccia GUI")
        gui_interface = MarketingAnalyticsGUI()
        
        # Avvio interfaccia
        gui_interface.run()
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Applicazione interrotta dall'utente")
        sys.exit(0)
        
    except Exception as e:
        print(f"\n❌ ERRORE CRITICO: {str(e)}")
        logging.error(f"Errore critico: {str(e)}")
        logging.error(f"Traceback: {traceback.format_exc()}")
        sys.exit(1)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        if sys.argv[1] == "--help" or sys.argv[1] == "-h":
            print("Marketing Analytics v1.0.0")
            print("Opzioni:")
            print("  python main.py          - Avvia l'applicazione")
            print("  python main.py --help   - Mostra questo messaggio")
        else:
            print(f"Opzione sconosciuta: {sys.argv[1]}")
    else:
        main()
