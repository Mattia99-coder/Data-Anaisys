"""
Interfaccia a riga di comando (CLI) per l'applicazione di marketing analytics.
Fornisce un'interfaccia testuale per interagire con l'applicazione.
"""

import argparse
import os
import sys
from typing import Optional, List
import logging
import pandas as pd

# Aggiungi il path del progetto
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ..controllers.data_controller import DataController

# Configurazione logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('marketing_analytics.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


class CLIInterface:
    """Interfaccia a riga di comando per l'applicazione."""
    
    def __init__(self):
        self.controller = DataController()
        self.current_files = {
            'instagram': None,
            'linkedin': None,
            'google_analytics': None
        }
    
    def display_banner(self) -> None:
        """Mostra il banner dell'applicazione."""
        banner = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                          MARKETING ANALYTICS CLI                              ║
║                     Analisi e Correlazione Dati Social                        ║
╠══════════════════════════════════════════════════════════════════════════════╣
║  Piattaforme supportate: Instagram, LinkedIn, Google Analytics                ║
║  Formati: CSV con struttura predefinita                                       ║
║  Output: Grafici, tabelle, correlazioni                                       ║
╚══════════════════════════════════════════════════════════════════════════════╝
"""
        print(banner)
    
    def display_help(self) -> None:
        """Mostra l'aiuto dei comandi."""
        help_text = """
COMANDI DISPONIBILI:

1. load instagram <file_path>     - Carica dati Instagram da CSV
2. load linkedin <file_path>      - Carica dati LinkedIn da CSV  
3. load ga <file_path>            - Carica dati Google Analytics da CSV
4. status                         - Mostra stato dati caricati
5. join [period]                  - Unisce dati (period: D/W/M, default: D)
6. analyze                        - Esegue analisi completa
7. visualize [interactive]        - Genera visualizzazioni (interactive: y/n)
8. export [directory]             - Esporta risultati
9. sample                         - Genera dati di esempio
10. reset                         - Reset dati caricati
11. help                          - Mostra questo aiuto
12. quit/exit                     - Esce dall'applicazione

ESEMPI:
  > load instagram data/instagram.csv
  > join W
  > analyze
  > visualize y
  > export results/
"""
        print(help_text)
    
    def display_status(self) -> None:
        """Mostra lo stato corrente dei dati."""
        status = self.controller.get_data_status()
        
        print("\n" + "="*60)
        print("STATO DATI CARICATI")
        print("="*60)
        
        for platform, loaded in status.items():
            status_icon = "✓" if loaded else "✗"
            status_text = "CARICATO" if loaded else "NON CARICATO"
            print(f"{status_icon} {platform.replace('_', ' ')}: {status_text}")
        
        print("\nFILE CORRENTI:")
        for platform, file_path in self.current_files.items():
            file_status = file_path if file_path else "Nessun file"
            print(f"  {platform.title()}: {file_status}")
        
        print("="*60)
    
    def load_data(self, platform: str, file_path: str) -> bool:
        """
        Carica i dati per una piattaforma specifica.
        
        Args:
            platform: Nome della piattaforma (instagram/linkedin/ga)
            file_path: Percorso del file CSV
            
        Returns:
            True se il caricamento ha successo
        """
        if not os.path.exists(file_path):
            print(f"❌ Errore: File non trovato: {file_path}")
            return False
        
        print(f"📁 Caricamento dati {platform.title()} da: {file_path}")
        
        try:
            success = False
            
            if platform.lower() == 'instagram':
                success = self.controller.load_instagram_data(file_path)
            elif platform.lower() == 'linkedin':
                success = self.controller.load_linkedin_data(file_path)
            elif platform.lower() in ['ga', 'google_analytics']:
                success = self.controller.load_ga_data(file_path)
            else:
                print(f"❌ Piattaforma non supportata: {platform}")
                return False
            
            if success:
                self.current_files[platform.lower().replace('ga', 'google_analytics')] = file_path
                print(f"✅ Dati {platform.title()} caricati con successo!")
                return True
            else:
                print(f"❌ Errore nel caricamento dati {platform.title()}")
                return False
                
        except Exception as e:
            print(f"❌ Errore: {e}")
            return False
    
    def join_data(self, period: str = 'D') -> bool:
        """
        Unisce i dati delle diverse piattaforme.
        
        Args:
            period: Periodo di aggregazione
            
        Returns:
            True se l'unione ha successo
        """
        valid_periods = ['D', 'W', 'M']
        if period.upper() not in valid_periods:
            print(f"❌ Periodo non valido: {period}. Usare: {', '.join(valid_periods)}")
            return False
        
        status = self.controller.get_data_status()
        if not any([status['Instagram'], status['LinkedIn'], status['Google_Analytics']]):
            print("❌ Nessun dato caricato. Caricare almeno una piattaforma prima del join.")
            return False
        
        print(f"🔗 Unione dati con aggregazione: {period}")
        
        try:
            success = self.controller.join_all_data(period.upper())
            if success:
                print("✅ Dati uniti con successo!")
                return True
            else:
                print("❌ Errore nell'unione dei dati")
                return False
        except Exception as e:
            print(f"❌ Errore: {e}")
            return False
    
    def run_analysis(self) -> bool:
        """
        Esegue l'analisi completa dei dati.
        
        Returns:
            True se l'analisi ha successo
        """
        status = self.controller.get_data_status()
        if not status['Joined']:
            print("❌ Eseguire prima il join dei dati")
            return False
        
        print("🔍 Avvio analisi completa...")
        print("   - Calcolo correlazioni")
        print("   - Analisi trend temporali")
        print("   - Statistiche descrittive")
        print("   - Metriche cross-platform")
        
        try:
            results = self.controller.run_complete_analysis()
            
            print("✅ Analisi completata!")
            
            # Mostra riassunto risultati
            self.display_analysis_summary(results)
            
            return True
            
        except Exception as e:
            print(f"❌ Errore nell'analisi: {e}")
            return False
    
    def display_analysis_summary(self, results: dict) -> None:
        """Mostra un riassunto dei risultati dell'analisi."""
        print("\n" + "="*80)
        print("RIASSUNTO ANALISI")
        print("="*80)
        
        # Overview
        if 'data_overview' in results:
            overview = results['data_overview']
            print(f"📊 Piattaforme: {', '.join(overview.get('platforms_analyzed', []))}")
            
            # Formatta le date in italiano
            date_range = overview.get('date_range', {})
            start_date = date_range.get('start', 'N/A')
            end_date = date_range.get('end', 'N/A')
            
            # Converti in formato italiano se sono date valide
            if start_date != 'N/A' and hasattr(start_date, 'strftime'):
                start_date = start_date.strftime('%d/%m/%Y')
            if end_date != 'N/A' and hasattr(end_date, 'strftime'):
                end_date = end_date.strftime('%d/%m/%Y')
                
            print(f"📅 Periodo: {start_date} - {end_date}")
            print(f"📈 Record totali: {overview.get('total_records', 'N/A')}")
        
        # Top insights
        if 'top_insights' in results and results['top_insights']:
            print(f"\n🔍 TOP INSIGHTS:")
            for i, insight in enumerate(results['top_insights'][:5], 1):
                print(f"   {i}. {insight}")
        
        # Metriche cross-platform
        if 'cross_platform_metrics' in results:
            cross_metrics = results['cross_platform_metrics']
            print(f"\n📊 METRICHE AGGREGATE:")
            for metric, value in cross_metrics.items():
                if isinstance(value, (int, float)) and not pd.isna(value):
                    print(f"   • {metric.replace('_', ' ').title()}: {value:,.2f}")
        
        print("="*80)
    
    def generate_visualizations(self, interactive: bool = False) -> bool:
        """
        Genera le visualizzazioni.
        
        Args:
            interactive: Se generare grafici interattivi
            
        Returns:
            True se la generazione ha successo
        """
        status = self.controller.get_data_status()
        if not status['Analysis_Complete']:
            print("❌ Eseguire prima l'analisi completa")
            return False
        
        viz_type = "interattive" if interactive else "statiche"
        print(f"📊 Generazione visualizzazioni {viz_type}...")
        
        try:
            saved_files = self.controller.generate_visualizations(interactive=interactive)
            
            if saved_files:
                print(f"✅ Visualizzazioni generate: {len(saved_files)} file")
                print("📁 File generati:")
                for name, path in saved_files.items():
                    print(f"   • {name}: {path}")
            else:
                print("⚠️ Nessuna visualizzazione generata")
            
            return True
            
        except Exception as e:
            print(f"❌ Errore generazione visualizzazioni: {e}")
            return False
    
    def export_results(self, output_dir: Optional[str] = None) -> bool:
        """
        Esporta tutti i risultati.
        
        Args:
            output_dir: Directory di output
            
        Returns:
            True se l'esportazione ha successo
        """
        status = self.controller.get_data_status()
        if not status['Analysis_Complete']:
            print("❌ Eseguire prima l'analisi completa")
            return False
        
        print(f"💾 Esportazione risultati...")
        if output_dir:
            print(f"📁 Directory: {output_dir}")
        
        try:
            exported_files = self.controller.export_results(output_dir)
            
            if exported_files:
                print(f"✅ Risultati esportati: {len(exported_files)} file")
                print("📁 File esportati:")
                for name, path in exported_files.items():
                    print(f"   • {name}: {path}")
            else:
                print("⚠️ Nessun file esportato")
            
            return True
            
        except Exception as e:
            print(f"❌ Errore esportazione: {e}")
            return False
    
    def generate_sample_data(self) -> None:
        """Sample data generation is disabled - only real data is used."""
        print("📝 Sample data generation is disabled.")
        print("")
        print("This application now uses only real data from:")
        print("   • Configured APIs (Google Analytics, Instagram, LinkedIn)")
        print("   • Imported CSV/Excel files")
        print("")
        print("💡 To load real data:")
        print("   • Configure your APIs in config/config.yaml")
        print("   • Use 'load <platform> <file_path>' to import real data files")
    
    def reset_data(self) -> None:
        """Reset di tutti i dati."""
        self.controller.reset_data()
        self.current_files = {
            'instagram': None,
            'linkedin': None,
            'google_analytics': None
        }
        print("🔄 Reset completato - tutti i dati rimossi")
    
    def run_interactive_mode(self) -> None:
        """Esegue la modalità interattiva."""
        self.display_banner()
        print("🚀 Modalità interattiva avviata - Digita 'help' per i comandi disponibili\\n")
        
        while True:
            try:
                command = input("MarketingAnalytics> ").strip()
                
                if not command:
                    continue
                
                parts = command.split()
                cmd = parts[0].lower()
                
                if cmd in ['quit', 'exit']:
                    print("👋 Arrivederci!")
                    break
                
                elif cmd == 'help':
                    self.display_help()
                
                elif cmd == 'status':
                    self.display_status()
                
                elif cmd == 'load':
                    if len(parts) < 3:
                        print("❌ Uso: load <platform> <file_path>")
                        print("   Piattaforme: instagram, linkedin, ga")
                    else:
                        platform = parts[1]
                        file_path = ' '.join(parts[2:])  # Supporta percorsi con spazi
                        self.load_data(platform, file_path)
                
                elif cmd == 'join':
                    period = parts[1] if len(parts) > 1 else 'D'
                    self.join_data(period)
                
                elif cmd == 'analyze':
                    self.run_analysis()
                
                elif cmd == 'visualize':
                    interactive = len(parts) > 1 and parts[1].lower() in ['y', 'yes', 'true', '1']
                    self.generate_visualizations(interactive)
                
                elif cmd == 'export':
                    output_dir = parts[1] if len(parts) > 1 else None
                    self.export_results(output_dir)
                
                elif cmd == 'sample':
                    self.generate_sample_data()
                
                elif cmd == 'reset':
                    confirm = input("⚠️ Confermi il reset di tutti i dati? (y/N): ")
                    if confirm.lower() in ['y', 'yes']:
                        self.reset_data()
                
                else:
                    print(f"❌ Comando non riconosciuto: {cmd}")
                    print("💡 Digita 'help' per vedere i comandi disponibili")
                
            except KeyboardInterrupt:
                print("\\n👋 Arrivederci!")
                break
            except Exception as e:
                print(f"❌ Errore: {e}")
                logger.error(f"Errore comando CLI: {e}")
    
    def run_batch_mode(self, args: argparse.Namespace) -> None:
        """Esegue la modalità batch con argomenti da linea di comando."""
        print("🚀 Modalità batch avviata")
        
        success = True
        
        # Carica dati se specificati
        if args.instagram:
            success &= self.load_data('instagram', args.instagram)
        
        if args.linkedin:
            success &= self.load_data('linkedin', args.linkedin)
        
        if args.google_analytics:
            success &= self.load_data('ga', args.google_analytics)
        
        if not success:
            print("❌ Errori nel caricamento dati - interrotto")
            return
        
        # Join dati
        if args.join_period:
            success &= self.join_data(args.join_period)
        else:
            success &= self.join_data()  # Default 'D'
        
        if not success:
            print("❌ Errore nel join dati - interrotto")
            return
        
        # Analisi
        success &= self.run_analysis()
        
        if not success:
            print("❌ Errore nell'analisi - interrotto")
            return
        
        # Visualizzazioni
        if args.visualize:
            success &= self.generate_visualizations(args.interactive)
        
        # Export
        if args.export:
            success &= self.export_results(args.output_dir)
        
        if success:
            print("✅ Elaborazione batch completata con successo!")
        else:
            print("⚠️ Elaborazione batch completata con alcuni errori")


def create_cli_parser() -> argparse.ArgumentParser:
    """Crea il parser per gli argomenti della CLI."""
    parser = argparse.ArgumentParser(
        description="Marketing Analytics CLI - Analisi e correlazione dati social media",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Esempi d'uso:

  Modalità interattiva:
    python -m src.interfaces.cli_interface

  Modalità batch:
    python -m src.interfaces.cli_interface --instagram data/ig.csv --linkedin data/li.csv --analyze --visualize

  Elaborazione completa:
    python -m src.interfaces.cli_interface --instagram data/ig.csv --ga data/ga.csv --join-period W --analyze --visualize --export
        """
    )
    
    # File di input
    parser.add_argument('--instagram', help='File CSV dati Instagram')
    parser.add_argument('--linkedin', help='File CSV dati LinkedIn')
    parser.add_argument('--google-analytics', help='File CSV dati Google Analytics')
    
    # Opzioni elaborazione
    parser.add_argument('--join-period', choices=['D', 'W', 'M'], default='D',
                       help='Periodo aggregazione join (D=giornaliero, W=settimanale, M=mensile)')
    
    # Azioni
    parser.add_argument('--analyze', action='store_true', help='Esegue analisi completa')
    parser.add_argument('--visualize', action='store_true', help='Genera visualizzazioni')
    parser.add_argument('--interactive', action='store_true', help='Visualizzazioni interattive')
    parser.add_argument('--export', action='store_true', help='Esporta risultati')
    
    # Output
    parser.add_argument('--output-dir', help='Directory output per risultati')
    
    return parser


def main():
    """Funzione principale CLI."""
    parser = create_cli_parser()
    args = parser.parse_args()
    
    cli = CLIInterface()
    
    # Determina modalità
    batch_mode = any([args.instagram, args.linkedin, args.google_analytics])
    
    if batch_mode:
        cli.run_batch_mode(args)
    else:
        cli.run_interactive_mode()


if __name__ == "__main__":
    main()
