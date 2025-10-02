"""
Marketing Analytics GUI - Modern Interface
Interface inspired by Sentiment Analysis Pro with marketing analytics functionality.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import queue
import os
import sys
from datetime import datetime, timedelta
import pandas as pd
from typing import Optional, Dict, Any

# Aggiungi il path del progetto
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ..controllers.data_controller import DataController
from ..api.api_manager import APIManager

# Theme configuration similar to app_utils.py
THEMES = {
    "light": {
        "bg": "#192536",
        "fg": "#ffffff",
        "accent": "#FFA801",
        "chart_bg": "#192536",
        "text": "#ffffff"
    }
}


class MarketingAnalyticsGUI:
    """Modern GUI for Marketing Analytics inspired by Sentiment Analysis Pro."""
    
    def __init__(self):
        self.root = tk.Tk()
        self.controller = DataController()
        self.api_manager = APIManager()
        self.message_queue = queue.Queue()
        
        # State management
        self.current_files = {
            'instagram': None,
            'linkedin': None,
            'google_analytics': None
        }
        self.filename = None
        self.results = {}
        self.current_theme = "light"
        self.analysis_running = False
        
        # Join period and settings
        self.join_period = 'D'
        self.interactive_viz = False
        self.output_directory = None
        
        # Initialize UI
        self.setup_ui()
        self.configure_styles()
        
        # Set up window close handler
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        
        # Start auto data import after GUI initialization
        self.root.after(1000, self.start_auto_data_import)
        
        # Polling for thread messages
        self.root.after(100, self.process_queue)
    
    def setup_ui(self):
        """Sets up the main user interface similar to Sentiment Analysis Pro."""
        self.root.title("Marketing Analytics Pro")
        self.root.geometry("1200x800")
        self.root.minsize(1000, 700)

        self.create_menu()

        main_frame = ttk.Frame(self.root)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Control frame at the top
        control_frame = ttk.Frame(main_frame)
        control_frame.pack(fill=tk.X, pady=5)

        # File operations frame
        file_frame = ttk.LabelFrame(control_frame, text="File Operations")
        file_frame.pack(side=tk.LEFT, padx=5, pady=5, fill=tk.X)

        self.btn_open = ttk.Button(file_frame, text="Open CSV Files", command=self.open_files)
        self.btn_open.pack(side=tk.LEFT, padx=5, pady=5)

        self.btn_analyze = ttk.Button(file_frame, text="Analyze Available Data", command=self.run_analysis, state=tk.DISABLED)
        self.btn_analyze.pack(side=tk.LEFT, padx=5, pady=5)

        self.btn_export = ttk.Button(file_frame, text="Export Results", command=self.export_results, state=tk.DISABLED)
        self.btn_export.pack(side=tk.LEFT, padx=5, pady=5)

        # Settings frame
        settings_frame = ttk.LabelFrame(control_frame, text="Analysis Settings")
        settings_frame.pack(side=tk.RIGHT, padx=5, pady=5)

        # Join period selection
        ttk.Label(settings_frame, text="Period:").pack(side=tk.LEFT, padx=5)
        self.period_var = tk.StringVar(value='D')
        period_combo = ttk.Combobox(settings_frame, textvariable=self.period_var, 
                                   values=['D', 'W', 'M'], width=5, state="readonly")
        period_combo.pack(side=tk.LEFT, padx=5)

        # Status frame
        status_frame = ttk.Frame(main_frame)
        status_frame.pack(fill=tk.X, pady=5)

        self.status_label = ttk.Label(status_frame, text="Ready - No files loaded")
        self.status_label.pack(side=tk.LEFT, padx=10)

        self.progress = ttk.Progressbar(status_frame, mode='indeterminate', length=200)
        self.progress.pack(side=tk.LEFT, padx=10)

        self.file_info_label = ttk.Label(status_frame, text="")
        self.file_info_label.pack(side=tk.RIGHT, padx=10)

        # Main notebook for tabs
        self.notebook = ttk.Notebook(main_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Data Preview tab
        self.preview_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.preview_frame, text="Data Preview")
        self.setup_preview_area()

        # Analysis Results tab
        self.results_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.results_frame, text="Analysis Results")
        self.setup_results_area()

        # Visualizations tab
        self.viz_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.viz_frame, text="Visualizations")
        self.setup_visualization_area()

        # Summary tab
        self.summary_frame = ttk.Frame(self.notebook)
        self.notebook.add(self.summary_frame, text="Summary")
        self.setup_summary_area()

        # Auto-caricamento dati GA4 se configurato
        self._auto_load_ga4_data()

        self.apply_theme()
    
    def create_menu(self):
        """Creates the application menu bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open CSV Files...", command=self.open_files)
        file_menu.add_command(label="Refresh API Data", command=self.refresh_api_data)
        file_menu.add_command(label="Generate Sample Data", command=self.generate_sample_data)
        file_menu.add_separator()
        file_menu.add_command(label="Export Results...", command=self.export_results)
        file_menu.add_separator()
        file_menu.add_command(label="Exit", command=self.on_close)

        analysis_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Analysis", menu=analysis_menu)
        analysis_menu.add_command(label="Start Analysis", command=self.run_analysis)
        analysis_menu.add_command(label="Generate Visualizations", command=self.generate_visualizations)
        analysis_menu.add_command(label="Clear Results", command=self.clear_results)

        view_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="View", menu=view_menu)
        view_menu.add_command(label="Update Status", command=self.update_status)
        view_menu.add_command(label="Clear Log", command=self.clear_log)

        help_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="Help", menu=help_menu)
        help_menu.add_command(label="CSV Formats", command=self.show_csv_formats)
        help_menu.add_command(label="About", command=self.show_about)

    def setup_preview_area(self):
        """Sets up the data preview area organized by platforms."""
        preview_container = ttk.Frame(self.preview_frame)
        preview_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Main label
        self.preview_label = ttk.Label(preview_container, text="Data Preview by Platform", style='Title.TLabel')
        self.preview_label.pack(fill=tk.X, padx=5, pady=5)

        # Create platform-organized preview
        self.setup_platform_preview_tabs(preview_container)

    def setup_platform_preview_tabs(self, parent_container):
        """Creates tabs for each platform's data preview."""
        # Main notebook for platforms
        self.preview_notebook = ttk.Notebook(parent_container)
        self.preview_notebook.pack(fill=tk.BOTH, expand=True)

        # Dictionary to store platform preview components
        self.platform_preview_frames = {}
        self.platform_status_texts = {}
        self.platform_data_trees = {}
        
        # Define platforms
        platforms = {
            'instagram': '📱 Instagram',
            'linkedin': '💼 LinkedIn', 
            'google_analytics': '📊 Google Analytics',
            'all_platforms': '🔄 All Platforms'
        }
        
        for platform_key, platform_name in platforms.items():
            # Create main frame for platform
            platform_frame = ttk.Frame(self.preview_notebook)
            self.platform_preview_frames[platform_key] = platform_frame
            self.preview_notebook.add(platform_frame, text=platform_name)
            
            # Create content for this platform
            self.setup_platform_preview_content(platform_frame, platform_key)
        
        # For backward compatibility, reference Instagram as default
        if 'instagram' in self.platform_data_trees:
            self.data_tree = self.platform_data_trees['instagram']
        if 'instagram' in self.platform_status_texts:
            self.file_status_text = self.platform_status_texts['instagram']

    def setup_platform_preview_content(self, parent_frame, platform_key):
        """Sets up preview content for a specific platform."""
        # Status frame
        status_frame = ttk.LabelFrame(parent_frame, text=f"{platform_key.replace('_', ' ').title()} Status")
        status_frame.pack(fill=tk.X, padx=5, pady=5)

        status_text = tk.Text(status_frame, height=3, wrap=tk.WORD, state=tk.DISABLED)
        status_text.pack(fill=tk.X, padx=5, pady=5)
        self.platform_status_texts[platform_key] = status_text

        # Data frame
        data_frame = ttk.LabelFrame(parent_frame, text=f"{platform_key.replace('_', ' ').title()} Data Sample")
        data_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # Data tree
        data_tree = ttk.Treeview(data_frame, height=15)
        scrollbar_y = ttk.Scrollbar(data_frame, orient=tk.VERTICAL, command=data_tree.yview)
        scrollbar_x = ttk.Scrollbar(data_frame, orient=tk.HORIZONTAL, command=data_tree.xview)
        
        data_tree.configure(yscrollcommand=scrollbar_y.set, xscrollcommand=scrollbar_x.set)
        
        # Pack components
        data_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        scrollbar_x.pack(side=tk.BOTTOM, fill=tk.X)
        
        self.platform_data_trees[platform_key] = data_tree
        
        # Initialize with welcome message
        self.show_platform_welcome_message(platform_key)

    def show_platform_welcome_message(self, platform_key):
        """Shows welcome message for a specific platform's data preview."""
        if platform_key in self.platform_data_trees:
            tree = self.platform_data_trees[platform_key]
            status_text = self.platform_status_texts[platform_key]
            
            # Clear tree
            for item in tree.get_children():
                tree.delete(item)
            
            # Set up basic columns for welcome message
            tree["columns"] = ("Status",)
            tree["show"] = "headings"
            tree.heading("Status", text="Status")
            tree.column("Status", width=400, minwidth=300)
            
            # Add welcome message
            platform_name = platform_key.replace('_', ' ').title()
            if platform_key == 'all_platforms':
                message = "🔄 Combined view of all platform data will appear here"
            else:
                message = f"📊 {platform_name} data will appear here automatically"
            
            tree.insert("", "end", values=(message,))
            
            # Update status
            status_text.config(state=tk.NORMAL)
            status_text.delete(1.0, tk.END)
            status_text.insert(1.0, f"📡 Waiting for {platform_name} data...")
            status_text.config(state=tk.DISABLED)

    def setup_results_area(self):
        """Sets up the analysis results area."""
        results_container = ttk.Frame(self.results_frame)
        results_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.results_label = ttk.Label(results_container, text="Analysis Results", style='Title.TLabel')
        self.results_label.pack(fill=tk.X, padx=5, pady=5)

        # Results table
        table_frame = ttk.LabelFrame(results_container, text="Correlation Results")
        table_frame.pack(fill=tk.BOTH, expand=True, pady=5)

        self.results_tree = ttk.Treeview(
            table_frame,
            columns=("Metric", "Instagram", "LinkedIn", "Analytics", "Correlation"),
            show="headings",
            height=15
        )

        for col in ("Metric", "Instagram", "LinkedIn", "Analytics", "Correlation"):
            self.results_tree.heading(col, text=col)
            self.results_tree.column(col, width=150, minwidth=100)

        scrollbar_results = ttk.Scrollbar(table_frame, orient=tk.VERTICAL, command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=scrollbar_results.set)

        self.results_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_results.pack(side=tk.RIGHT, fill=tk.Y)

    def setup_visualization_area(self):
        """Sets up the visualization area organized by platforms."""
        viz_container = ttk.Frame(self.viz_frame)
        viz_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Main notebook for platforms
        self.viz_notebook = ttk.Notebook(viz_container)
        self.viz_notebook.pack(fill=tk.BOTH, expand=True)

        # Create platform tabs
        self.setup_platform_tabs()

    def setup_platform_tabs(self):
        """Creates tabs for each platform with sub-notebooks for visualization types."""
        # Dictionary to store platform frames and notebooks
        self.platform_frames = {}
        self.platform_notebooks = {}
        self.viz_frames = {}
        self.viz_figures = {}
        self.viz_canvases = {}
        
        # Define platforms
        platforms = {
            'instagram': '📱 Instagram',
            'linkedin': '💼 LinkedIn', 
            'google_analytics': '📊 Google Analytics',
            'cross_platform': '🔄 Cross-Platform'
        }
        
        for platform_key, platform_name in platforms.items():
            # Create main frame for platform
            platform_frame = ttk.Frame(self.viz_notebook)
            self.platform_frames[platform_key] = platform_frame
            self.viz_notebook.add(platform_frame, text=platform_name)
            
            # Create sub-notebook for visualization types
            sub_notebook = ttk.Notebook(platform_frame)
            sub_notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            self.platform_notebooks[platform_key] = sub_notebook
            
            # Initialize storage for this platform
            self.viz_frames[platform_key] = {}
            self.viz_figures[platform_key] = {}
            self.viz_canvases[platform_key] = {}
            
            # Create visualization type tabs
            viz_types = {
                'correlations': '📈 Correlations',
                'trends': '📊 Trends',
                'performance': '🎯 Performance', 
                'dashboard': '🖥️ Dashboard'
            }
            
            for viz_key, viz_name in viz_types.items():
                # Create frame for this visualization type
                viz_frame = ttk.Frame(sub_notebook)
                self.viz_frames[platform_key][viz_key] = viz_frame
                sub_notebook.add(viz_frame, text=viz_name)
                
                # Create matplotlib figure and canvas
                from matplotlib.figure import Figure
                from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
                
                fig = Figure(figsize=(10, 6), dpi=100)
                canvas = FigureCanvasTkAgg(fig, viz_frame)
                canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
                
                # Store figure and canvas
                self.viz_figures[platform_key][viz_key] = fig
                self.viz_canvases[platform_key][viz_key] = canvas
        
        # For backward compatibility, create shortcuts to main figures
        self.setup_legacy_references()

    def setup_legacy_references(self):
        """Creates legacy references for backward compatibility."""
        # Default to Instagram for legacy code compatibility
        self.corr_fig = self.viz_figures['instagram']['correlations']
        self.corr_canvas = self.viz_canvases['instagram']['correlations']
        self.trend_fig = self.viz_figures['instagram']['trends']
        self.trend_canvas = self.viz_canvases['instagram']['trends']
        self.perf_fig = self.viz_figures['instagram']['performance']
        self.perf_canvas = self.viz_canvases['instagram']['performance']
        self.dashboard_fig = self.viz_figures['instagram']['dashboard']
        self.dashboard_canvas = self.viz_canvases['instagram']['dashboard']
        
        # Also create frame references for compatibility
        self.corr_frame = self.viz_frames['instagram']['correlations']
        self.trend_frame = self.viz_frames['instagram']['trends']
        self.perf_frame = self.viz_frames['instagram']['performance'] 
        self.dashboard_frame = self.viz_frames['instagram']['dashboard']

    def setup_summary_area(self):
        """Sets up the summary area with overall statistics."""
        summary_container = ttk.Frame(self.summary_frame)
        summary_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        self.summary_title = ttk.Label(
            summary_container,
            text="Marketing Analytics Summary",
            style='Title.TLabel'
        )
        self.summary_title.pack(pady=10)

        # Statistics frame
        stats_frame = ttk.LabelFrame(summary_container, text="Analysis Statistics")
        stats_frame.pack(fill=tk.X, pady=10)

        self.stats_content = ttk.Frame(stats_frame)
        self.stats_content.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Log frame
        log_frame = ttk.LabelFrame(summary_container, text="Operation Log")
        log_frame.pack(fill=tk.BOTH, expand=True, pady=10)

        self.log_text = scrolledtext.ScrolledText(log_frame, height=15, wrap=tk.WORD, state=tk.DISABLED)
        self.log_text.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
    
    
    def show_welcome_message(self):
        """Mostra un messaggio di benvenuto nell'area visualizzazioni per tutte le piattaforme."""
        platforms = ['instagram', 'linkedin', 'google_analytics', 'cross_platform']
        viz_types = ['correlations', 'trends', 'performance', 'dashboard']
        
        messages = {
            'correlations': ('📊 Correlation Analysis\n\n🔄 Loading platform data...\n\nCorrelation plots will appear automatically!', 'lightblue'),
            'trends': ('📈 Trend Analysis\n\n🚀 Charts will be generated automatically\nwith available data!', 'lightgreen'),
            'performance': ('🎯 Performance Metrics\n\n✨ Automatic visualization of available\ndata in progress...', 'lightyellow'),
            'dashboard': ('🖥️ Complete Dashboard\n\nInteractive dashboard will appear here!', 'lightcoral')
        }
        
        for platform in platforms:
            for viz_type in viz_types:
                if platform in self.viz_figures and viz_type in self.viz_figures[platform]:
                    fig = self.viz_figures[platform][viz_type]
                    canvas = self.viz_canvases[platform][viz_type]
                    
                    # Clear and add welcome message
                    fig.clear()
                    ax = fig.add_subplot(111)
                    
                    message_text, color = messages[viz_type]
                    platform_name = platform.replace('_', ' ').title()
                    full_message = f"{message_text}\n\nPlatform: {platform_name}"
                    
                    ax.text(0.5, 0.5, full_message, 
                            ha='center', va='center', fontsize=12, 
                            bbox=dict(boxstyle="round,pad=0.3", facecolor=color, alpha=0.7))
                    ax.set_xlim(0, 1)
                    ax.set_ylim(0, 1)
                    ax.axis('off')
                    canvas.draw()

    def configure_styles(self):
        """Configures ttk styles for the application."""
        style = ttk.Style()
        theme = THEMES[self.current_theme]

        style.configure('TButton', font=('Segoe UI', 10), background=theme['accent'], foreground=theme['text'])
        style.configure('TLabel', font=('Segoe UI', 9))
        style.configure('Title.TLabel', font=('Segoe UI', 12, 'bold'))
        style.configure('Treeview', font=('Segoe UI', 10))
        style.configure('Treeview.Heading', font=('Segoe UI', 10, 'bold'))

        # Notebook tab styles
        style.configure('TNotebook.Tab',
            font=('Segoe UI', 10, 'bold'),
            background=theme['bg'],
            foreground=theme['fg'],
            padding=(12, 6)
        )
        style.map('TNotebook.Tab',
            background=[
                ('selected', theme['accent']),
                ('active', theme['fg'])
            ],
            foreground=[
                ('selected', theme['text']),
                ('active', '#192536')
            ]
        )

        style.map('TButton',
            background=[
                ('active', theme['fg']),
                ('disabled', '#ffffff')
            ],
            foreground=[
                ('active', '#192536'),
                ('disabled', '#c5c5c5')
            ]
        )
        style.map('Treeview.Heading',
            background=[('active', theme['fg'])],
            foreground=[('active', '#192536')]
        )

    def apply_theme(self):
        """Applies the current theme to all UI elements."""
        theme = THEMES[self.current_theme]

        style = ttk.Style()
        style.theme_use('default')

        style.configure('.', background=theme['bg'], foreground=theme['fg'])
        style.configure('TButton', background=theme['accent'])
        style.configure('TLabel', background=theme['bg'], foreground=theme['fg'])
        style.configure('TFrame', background=theme['bg'])
        style.configure('TLabelframe', background=theme['bg'])
        style.configure('TLabelframe.Label', background=theme['bg'], foreground=theme['fg'])
        style.configure('TNotebook', background=theme['bg'])
        style.configure('TNotebook.Tab', background=theme['bg'], foreground=theme['fg'])
        style.configure('Treeview', background=theme['bg'], fieldbackground=theme['bg'], foreground=theme['fg'])
        style.configure('Treeview.Heading', background=theme['accent'], foreground=theme['fg'])

        self.root.configure(bg=theme['bg'])

    

    

    

    

    

    

    
    def update_visualization_displays(self):
        """Updates visualization displays with current data."""
        try:
            # Regenerate visualizations with current data
            self.log_message("Updating visualizations...")
            
            # Simply regenerate visualizations with current controller data
            self.generate_visualizations()
            
        except Exception as e:
            self.log_message(f"Error updating visualization displays: {str(e)}", "ERROR")
    
    
    
    def open_files(self):
        """Opens CSV files for different platforms."""
        file_dialog = tk.Toplevel(self.root)
        file_dialog.title("Select CSV Files")
        file_dialog.geometry("500x300")
        file_dialog.transient(self.root)
        file_dialog.grab_set()

        # File selection frame
        selection_frame = ttk.LabelFrame(file_dialog, text="Select Files", padding="10")
        selection_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # Instagram file
        ttk.Label(selection_frame, text="Instagram CSV:").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.ig_path_var = tk.StringVar()
        ig_entry = ttk.Entry(selection_frame, textvariable=self.ig_path_var, width=40)
        ig_entry.grid(row=0, column=1, padx=5, pady=5)
        ttk.Button(selection_frame, text="Browse", 
                  command=lambda: self.browse_file('instagram')).grid(row=0, column=2, padx=5)

        # LinkedIn file
        ttk.Label(selection_frame, text="LinkedIn CSV:").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.li_path_var = tk.StringVar()
        li_entry = ttk.Entry(selection_frame, textvariable=self.li_path_var, width=40)
        li_entry.grid(row=1, column=1, padx=5, pady=5)
        ttk.Button(selection_frame, text="Browse", 
                  command=lambda: self.browse_file('linkedin')).grid(row=1, column=2, padx=5)

        # Google Analytics file
        ttk.Label(selection_frame, text="Google Analytics CSV:").grid(row=2, column=0, sticky=tk.W, pady=5)
        self.ga_path_var = tk.StringVar()
        ga_entry = ttk.Entry(selection_frame, textvariable=self.ga_path_var, width=40)
        ga_entry.grid(row=2, column=1, padx=5, pady=5)
        ttk.Button(selection_frame, text="Browse", 
                  command=lambda: self.browse_file('google_analytics')).grid(row=2, column=2, padx=5)

        # Button frame
        button_frame = ttk.Frame(file_dialog)
        button_frame.pack(fill=tk.X, padx=10, pady=10)

        ttk.Button(button_frame, text="Load Files", 
                  command=lambda: self.load_selected_files(file_dialog)).pack(side=tk.RIGHT, padx=5)
        ttk.Button(button_frame, text="Cancel", 
                  command=file_dialog.destroy).pack(side=tk.RIGHT)

    def browse_file(self, platform: str):
        """Opens file dialog for CSV selection."""
        filename = filedialog.askopenfilename(
            title=f"Select {platform.title()} CSV File",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if filename:
            if platform == 'instagram':
                self.ig_path_var.set(filename)
            elif platform == 'linkedin':
                self.li_path_var.set(filename)
            elif platform == 'google_analytics':
                self.ga_path_var.set(filename)
            
            self.log_message(f"{platform.title()} file selected: {os.path.basename(filename)}")

    def load_selected_files(self, dialog):
        """Loads the selected files and updates the preview."""
        files_loaded = 0
        
        # Load Instagram
        if self.ig_path_var.get():
            self.current_files['instagram'] = self.ig_path_var.get()
            files_loaded += 1
            
        # Load LinkedIn  
        if self.li_path_var.get():
            self.current_files['linkedin'] = self.li_path_var.get()
            files_loaded += 1
            
        # Load Google Analytics
        if self.ga_path_var.get():
            self.current_files['google_analytics'] = self.ga_path_var.get()
            files_loaded += 1

        if files_loaded > 0:
            self.btn_analyze.config(state=tk.NORMAL)
            self.status_label.config(text=f"Loaded {files_loaded} file(s)")
            self.update_preview()
            self.update_status()
            self.check_data_availability()  # Check data availability after loading files
            self.log_message(f"Successfully loaded {files_loaded} CSV file(s)")
        else:
            messagebox.showwarning("No Files", "Please select at least one CSV file.")
            
        dialog.destroy()

    def update_preview(self):
        """Updates the data preview area with platform-organized data."""
        try:
            # Get current data from controller
            current_data = self.controller.get_all_data()
            
            # Update each platform tab separately
            self.update_platform_preview('instagram', current_data.get('instagram'))
            self.update_platform_preview('linkedin', current_data.get('linkedin'))
            self.update_platform_preview('google_analytics', current_data.get('google_analytics'))
            
            # Update all platforms combined view
            self.update_all_platforms_preview()
            
            # Update main preview label
            available_platforms = []
            for platform, data in current_data.items():
                if data is not None:
                    platform_name = platform.replace('_', ' ').title()
                    available_platforms.append(platform_name)
            if hasattr(self.controller, 'linkedin_data') and self.controller.linkedin_data is not None:
                available_platforms.append('LinkedIn')
            if hasattr(self.controller, 'ga_data') and self.controller.ga_data is not None:
                available_platforms.append('Google Analytics')
            
            if available_platforms:
                self.preview_label.config(text=f"Data Preview: {', '.join(available_platforms)} loaded")
            else:
                self.preview_label.config(text="Data Preview: No data loaded")
                        
        except Exception as e:
            self.log_message(f"Error updating preview: {str(e)}", "ERROR")

    def update_platform_preview(self, platform_key, data):
        """Updates preview for a specific platform."""
        try:
            if platform_key not in self.platform_data_trees or platform_key not in self.platform_status_texts:
                return
                
            tree = self.platform_data_trees[platform_key]
            status_text = self.platform_status_texts[platform_key]
            
            # Clear existing data
            for item in tree.get_children():
                tree.delete(item)
            
            platform_name = platform_key.replace('_', ' ').title()
            
            if data is None or (hasattr(data, 'empty') and data.empty):
                # No data available
                tree["columns"] = ("Status",)
                tree["show"] = "headings"
                tree.heading("Status", text="Status")
                tree.column("Status", width=400, minwidth=300)
                tree.insert("", "end", values=(f"📭 No {platform_name} data available",))
                
                # Update status
                status_text.config(state=tk.NORMAL)
                status_text.delete(1.0, tk.END)
                status_text.insert(1.0, f"❌ {platform_name}: No data loaded")
                status_text.config(state=tk.DISABLED)
                return
            
            # Special handling for Google Analytics - show custom metrics
            if platform_key == 'google_analytics':
                self._update_google_analytics_preview(tree, status_text, data, platform_name)
                return
            
            # Standard handling for other platforms
            # Data is available - set up columns
            columns = list(data.columns)
            tree["columns"] = columns
            tree["show"] = "headings"
            
            # Configure column headers and widths
            for col in columns:
                tree.heading(col, text=col)
                tree.column(col, width=120, minwidth=80)
            
            # Sort data by date (most recent first) if Date column exists
            display_data = data.copy()
            if 'Date' in display_data.columns:
                # Convert Date column to datetime for proper sorting
                display_data['Date'] = pd.to_datetime(display_data['Date'], errors='coerce')
                # Sort by date descending (most recent first)
                display_data = display_data.sort_values('Date', ascending=False)
                # Convert back to string for display in Italian format (DD/MM/YYYY)
                display_data['Date'] = display_data['Date'].dt.strftime('%d/%m/%Y')
            
            # Insert ALL data rows (no limit)
            for _, row in display_data.iterrows():
                values = []
                for col in columns:
                    value = str(row[col])[:80] if pd.notna(row[col]) else ""
                    values.append(value)
                
                tree.insert("", "end", values=values)
            
            # Update status
            total_rows = len(data)
            total_cols = len(data.columns)
            
            status_message = f"✅ {platform_name}: {total_rows} rows, {total_cols} columns (all rows shown)"
            
            status_text.config(state=tk.NORMAL)
            status_text.delete(1.0, tk.END)
            status_text.insert(1.0, status_message)
            status_text.config(state=tk.DISABLED)
            
            self.log_message(f"Updated {platform_name} preview: {total_rows} rows displayed (sorted by date)")
            
        except Exception as e:
            self.log_message(f"Error updating {platform_key} preview: {str(e)}", "ERROR")

    def _update_google_analytics_preview(self, tree, status_text, data, platform_name):
        """Updates Google Analytics preview with custom metrics by day."""
        try:
            # Debug: Show available columns
            available_columns = list(data.columns) if data is not None else []
            self.log_message(f"Google Analytics columns available: {available_columns}")
            
            # Set up custom columns for GA metrics by day
            columns = ["Date", "Utenti Totali", "Utenti Organic Search", "Utenti Organic Social", "Utenti Referral", "Utenti Direct"]
            tree["columns"] = columns
            tree["show"] = "headings"
            
            # Configure column headers and widths
            tree.heading("Date", text="📅 Data")
            tree.heading("Utenti Totali", text="📊 Totali")
            tree.heading("Utenti Organic Search", text="🔍 Organic Search")
            tree.heading("Utenti Organic Social", text="📱 Organic Social")
            tree.heading("Utenti Referral", text="🔗 Referral")
            tree.heading("Utenti Direct", text="➡️ Direct")
            
            # Set column widths
            tree.column("Date", width=100, minwidth=80)
            tree.column("Utenti Totali", width=100, minwidth=80)
            tree.column("Utenti Organic Search", width=130, minwidth=100)
            tree.column("Utenti Organic Social", width=130, minwidth=100)
            tree.column("Utenti Referral", width=100, minwidth=80)
            tree.column("Utenti Direct", width=100, minwidth=80)
            
            # Check for required columns with flexible naming
            date_col = None
            users_col = None
            source_medium_col = None
            
            # Find date column
            for col in available_columns:
                if any(keyword in col.lower() for keyword in ['date', 'data', 'day']):
                    date_col = col
                    break
            
            # Find users column
            for col in available_columns:
                if any(keyword in col.lower() for keyword in ['users', 'utenti', 'user']):
                    users_col = col
                    break
            
            # Find source/medium column (optional)
            for col in available_columns:
                if any(keyword in col.lower() for keyword in ['source', 'medium', 'sorgente', 'fonte', 'source_medium']):
                    source_medium_col = col
                    break
            
            # Process data by date if basic required columns are found
            if date_col and users_col:
                self.log_message(f"Using columns: Date={date_col}, Users={users_col}, Source_Medium={source_medium_col or 'Not available'}")
                
                # Remove unwanted columns from processing
                excluded_cols = [col for col in available_columns if any(excl in col.lower() for excl in ['session_duration', 'conversions', 'sessions', 'bounce_rate', 'page_views'])]
                if excluded_cols:
                    self.log_message(f"Colonne escluse come richiesto: {excluded_cols}")
                
                if source_medium_col:
                    # Group by date and source_medium, then sum users
                    daily_data = data.groupby([date_col, source_medium_col])[users_col].sum().reset_index()
                    
                    # Get unique dates and sort them
                    unique_dates = sorted(daily_data[date_col].unique())
                    
                    # Process each date
                    for date in unique_dates:
                        date_data = daily_data[daily_data[date_col] == date]
                        
                        # Calculate metrics for this date
                        total_users = date_data[users_col].sum()
                        organic_search_users = 0
                        organic_social_users = 0
                        referral_users = 0
                        direct_users = 0
                        
                        # Categorize users by source/medium for this date
                        for _, row in date_data.iterrows():
                            source_medium_lower = str(row[source_medium_col]).lower()
                            users = row[users_col]
                            
                            if any(keyword in source_medium_lower for keyword in ['google / organic', 'bing / organic', 'yahoo / organic', 'organic']):
                                organic_search_users += users
                            elif any(keyword in source_medium_lower for keyword in ['facebook / organic', 'twitter / organic', 'linkedin / organic', 'instagram / organic', 'social']):
                                organic_social_users += users
                            elif any(keyword in source_medium_lower for keyword in ['referral']):
                                referral_users += users
                            elif any(keyword in source_medium_lower for keyword in ['direct', '(direct)']):
                                direct_users += users
                        
                        # Format date for display
                        try:
                            if isinstance(date, str):
                                formatted_date = pd.to_datetime(date).strftime('%d/%m/%Y')
                            else:
                                formatted_date = date.strftime('%d/%m/%Y')
                        except:
                            formatted_date = str(date)
                        
                        # Insert row with metrics for this date
                        tree.insert("", "end", values=(
                            formatted_date,
                            f"{total_users:,}",
                            f"{organic_search_users:,}",
                            f"{organic_social_users:,}",
                            f"{referral_users:,}",
                            f"{direct_users:,}"
                        ))
                else:
                    # No source/medium data - show all users as "direct"
                    self.log_message("Nessuna colonna Source/Medium trovata - tutti gli utenti verranno categorizzati come 'Direct'")
                    
                    # Group by date only
                    daily_data = data.groupby([date_col])[users_col].sum().reset_index()
                    daily_data = daily_data.sort_values(date_col)
                    
                    # Process each date
                    for _, row in daily_data.iterrows():
                        date = row[date_col]
                        total_users = row[users_col]
                        
                        # Format date for display
                        try:
                            if isinstance(date, str):
                                formatted_date = pd.to_datetime(date).strftime('%d/%m/%Y')
                            else:
                                formatted_date = date.strftime('%d/%m/%Y')
                        except:
                            formatted_date = str(date)
                        
                        # Insert row with all users as direct (since no source/medium info)
                        tree.insert("", "end", values=(
                            formatted_date,
                            f"{total_users:,}",
                            "0",  # Organic Search
                            "0",  # Organic Social
                            "0",  # Referral
                            f"{total_users:,}"  # Direct (all users)
                        ))
                
                # Update status
                total_rows = len(daily_data[date_col].unique()) if source_medium_col else len(daily_data)
                total_users_sum = data[users_col].sum()
                status_message = f"✅ {platform_name}: {total_rows} giorni, {total_users_sum:,} utenti totali"
                if not source_medium_col:
                    status_message += " (tutti categorizzati come Direct - Source/Medium non disponibile)"
                    
            else:
                # Missing required columns - show what's available
                missing_info = []
                if not date_col:
                    missing_info.append("Date column")
                if not users_col:
                    missing_info.append("Users column")
                
                tree.insert("", "end", values=(
                    "❌ Colonne mancanti",
                    f"Mancanti: {', '.join(missing_info)}",
                    "N/A", "N/A", "N/A", "N/A"
                ))
                status_message = f"❌ {platform_name}: Colonne richieste mancanti - Disponibili: {', '.join(available_columns)}"
            
            status_text.config(state=tk.NORMAL)
            status_text.delete(1.0, tk.END)
            status_text.insert(1.0, status_message)
            status_text.config(state=tk.DISABLED)
            
            self.log_message(f"Updated {platform_name} preview: Daily metrics displayed")
            
        except Exception as e:
            self.log_message(f"Error updating Google Analytics preview: {str(e)}", "ERROR")
            # Fallback to showing error message
            tree["columns"] = ("Error",)
            tree["show"] = "headings"
            tree.heading("Error", text="Error")
            tree.column("Error", width=400, minwidth=300)
            tree.insert("", "end", values=(f"❌ Error calculating daily metrics: {str(e)}",))

    def update_all_platforms_preview(self):
        """Updates the combined view of all platforms."""
        try:
            if 'all_platforms' not in self.platform_data_trees:
                return
                
            tree = self.platform_data_trees['all_platforms']
            status_text = self.platform_status_texts['all_platforms']
            
            # Clear existing data
            for item in tree.get_children():
                tree.delete(item)
            
            # Collect all available data
            all_data = []
            platform_summary = []
            
            # Get current data from controller
            current_data = self.controller.get_all_data()
            
            platforms = {
                'instagram': ('Instagram', current_data.get('instagram')),
                'linkedin': ('LinkedIn', current_data.get('linkedin')),
                'google_analytics': ('Google Analytics', current_data.get('google_analytics'))
            }
            
            # Collect data and create summary
            for platform_key, (platform_name, data) in platforms.items():
                if data is not None and not (hasattr(data, 'empty') and data.empty):
                    all_data.append((platform_name, data))
                    platform_summary.append(f"✅ {platform_name}: {len(data)} rows")
                else:
                    platform_summary.append(f"❌ {platform_name}: No data")
            
            if not all_data:
                # No data from any platform
                tree["columns"] = ("Status",)
                tree["show"] = "headings"
                tree.heading("Status", text="Status")
                tree.column("Status", width=400, minwidth=300)
                tree.insert("", "end", values=("📭 No data available from any platform",))
            else:
                # Set up columns: Platform + unique columns from all data
                all_columns = set(['Platform'])
                for _, data in all_data:
                    all_columns.update(data.columns)
                
                columns = ['Platform'] + sorted([col for col in all_columns if col != 'Platform'])
                tree["columns"] = columns
                tree["show"] = "headings"
                
                for col in columns:
                    tree.heading(col, text=col)
                    tree.column(col, width=120 if col != 'Platform' else 140, minwidth=80)
                
                # Insert ALL data from each platform (no row limit) sorted by date
                total_rows_inserted = 0
                
                for platform_name, data in all_data:
                    # Sort data by date (most recent first) if Date column exists
                    display_data = data.copy()
                    if 'Date' in display_data.columns:
                        # Convert Date column to datetime for proper sorting
                        display_data['Date'] = pd.to_datetime(display_data['Date'], errors='coerce')
                        # Sort by date descending (most recent first)
                        display_data = display_data.sort_values('Date', ascending=False)
                        # Convert back to string for display in Italian format (DD/MM/YYYY)
                        display_data['Date'] = display_data['Date'].dt.strftime('%d/%m/%Y')
                    
                    # Insert ALL rows from this platform
                    for _, row in display_data.iterrows():
                        values = [platform_name]
                        for col in columns[1:]:  # Skip 'Platform' column
                            if col in data.columns:
                                value = str(row[col])[:80] if pd.notna(row[col]) else ""
                            else:
                                value = ""
                            values.append(value)
                        
                        tree.insert("", "end", values=values)
                        total_rows_inserted += 1
            
            # Update status
            status_message = "\n".join(platform_summary)
            if all_data and total_rows_inserted > 0:
                status_message += f"\n\n📊 Combined view: {total_rows_inserted} rows displayed (all rows, sorted by date)"
            
            status_text.config(state=tk.NORMAL)
            status_text.delete(1.0, tk.END)
            status_text.insert(1.0, status_message)
            status_text.config(state=tk.DISABLED)
            
        except Exception as e:
            self.log_message(f"Error updating all platforms preview: {str(e)}", "ERROR")

    def clear_preview(self):
        """Clears the data preview display."""
        try:
            # Clear all platform trees
            for tree in self.platform_data_trees.values():
                for item in tree.get_children():
                    tree.delete(item)
            
            # Reset status texts
            for status_text in self.platform_status_texts.values():
                status_text.config(state=tk.NORMAL)
                status_text.delete(1.0, tk.END)
                status_text.insert(1.0, "📭 No data loaded")
                status_text.config(state=tk.DISABLED)
            
            # Reset main label
            self.preview_label.config(text="Data Preview: No data loaded")
            
        except Exception as e:
            self.log_message(f"Error clearing preview: {str(e)}", "ERROR")
                        
        except Exception as e:
            self.log_message(f"Error updating preview: {str(e)}", "ERROR")

    def update_status(self):
        """Updates the status display."""
        try:
            # Get data status (loaded/not loaded)
            status = self.controller.get_data_status()
            
            # Get API configuration status  
            api_status = self.controller.get_api_config_status()
            
            status_lines = []
            
            # Show data loading status
            status_lines.append("📊 DATA STATUS:")
            for platform, loaded in status.items():
                if platform not in ['Joined', 'Analysis_Complete']:  # Skip internal status
                    icon = "✅" if loaded else "❌"
                    platform_name = platform.replace('_', ' ').title()
                    status_lines.append(f"   {icon} {platform_name}: {'LOADED' if loaded else 'NOT LOADED'}")
            
            # Show API configuration status
            status_lines.append("\n🔧 API CONFIGURATION:")
            for api_name, configured in api_status.items():
                icon = "✅" if configured else "❌"
                api_display = api_name.replace('_', ' ').title()
                status_lines.append(f"   {icon} {api_display}: {'CONFIGURED' if configured else 'NOT CONFIGURED'}")
            
            # Update file status in preview
            if hasattr(self, 'file_status_text'):
                status_text = "\n".join(status_lines)
                self.file_status_text.config(state=tk.NORMAL)
                self.file_status_text.delete(1.0, tk.END)
                self.file_status_text.insert(1.0, status_text)
                self.file_status_text.config(state=tk.DISABLED)
                
        except Exception as e:
            self.log_message(f"Error updating status: {str(e)}", "ERROR")
    
    def check_data_availability(self):
        """Checks for available data and updates button states accordingly."""
        try:
            # Check data in controller
            has_data_in_controller = False
            if hasattr(self.controller, 'instagram_data') and self.controller.instagram_data is not None:
                has_data_in_controller = True
            elif hasattr(self.controller, 'linkedin_data') and self.controller.linkedin_data is not None:
                has_data_in_controller = True
            elif hasattr(self.controller, 'ga_data') and self.controller.ga_data is not None:
                has_data_in_controller = True
            
            # Check for available data files
            has_available_data = False
            if not has_data_in_controller:
                # Check auto_import directory
                auto_import_dir = os.path.join("data", "output", "auto_import")
                if os.path.exists(auto_import_dir):
                    csv_files = [f for f in os.listdir(auto_import_dir) if f.endswith('.csv')]
                    has_available_data = len(csv_files) > 0
                
                # Check input directory
                if not has_available_data:
                    input_dir = os.path.join("data", "input")
                    if os.path.exists(input_dir):
                        csv_files = [f for f in os.listdir(input_dir) if f.endswith('.csv')]
                        has_available_data = len(csv_files) > 0
            
            # Enable analyze button if we have data in controller or available data
            if has_data_in_controller or has_available_data:
                self.btn_analyze.config(state=tk.NORMAL)
                if has_data_in_controller:
                    self.log_message("📊 Data loaded in controller - Analysis available")
                else:
                    self.log_message("📂 Data files detected - Analysis available")
            else:
                self.btn_analyze.config(state=tk.DISABLED)
                self.log_message("⚠️ No data available for analysis")
                
        except Exception as e:
            self.log_message(f"Error checking data availability: {str(e)}", "ERROR")

    def clear_results(self):
        """Clears all analysis results."""
        self.results = {}
        
        # Clear results tree
        if hasattr(self, 'results_tree'):
            for item in self.results_tree.get_children():
                self.results_tree.delete(item)
        
        # Clear visualizations
        if hasattr(self, 'corr_fig'):
            self.clear_all_plots()
            self.show_welcome_message()
        
        self.btn_export.config(state=tk.DISABLED)
        self.status_label.config(text="Results cleared")
        self.log_message("Analysis results cleared")

    def log_message(self, message: str, level: str = "INFO"):
        """Adds a message to the log."""
        timestamp = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        formatted_message = f"[{timestamp}] {level}: {message}\n"
        
        self.log_text.config(state=tk.NORMAL)
        self.log_text.insert(tk.END, formatted_message)
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        
        # Update interface
        self.root.update_idletasks()

    def clear_log(self):
        """Clears the log."""
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)

    def start_progress(self):
        """Starts the progress indicator."""
        self.progress.start()
        self.analysis_running = True

    def stop_progress(self):
        """Stops the progress indicator."""
        self.progress.stop()
        self.analysis_running = False

    def run_in_thread(self, target_func, *args, **kwargs):
        """Executes a function in a separate thread."""
        if self.analysis_running:
            messagebox.showwarning("Warning", "An operation is already in progress")
            return
        
        def worker():
            try:
                self.start_progress()
                result = target_func(*args, **kwargs)
                self.message_queue.put(('success', result))
            except Exception as e:
                self.message_queue.put(('error', str(e)))
            finally:
                self.stop_progress()
        
        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

    def process_queue(self):
        """Processes messages from worker threads."""
        try:
            while True:
                msg_type, msg_data = self.message_queue.get_nowait()
                
                if msg_type == 'error':
                    messagebox.showerror("Error", f"Operation failed:\n{msg_data}")
                    self.log_message(f"ERROR: {msg_data}", "ERROR")
                elif msg_type == 'success':
                    if msg_data:
                        self.log_message("Operation completed successfully")
                    self.update_status()
                
        except queue.Empty:
            pass
        
        # Reschedule polling
        self.root.after(100, self.process_queue)

    def on_close(self):
        """Handles application close event."""
        if self.analysis_running:
            if messagebox.askokcancel("Quit", "Analysis is running. Do you want to quit?"):
                self.root.destroy()
        else:
            self.root.destroy()

    def run(self):
        """Starts the GUI main loop."""
        self.root.mainloop()

    def run_analysis(self):
        """Runs complete analysis and generates integrated visualizations with available data."""
        if self.analysis_running:
            messagebox.showwarning("Analysis Running", "Analysis is already in progress!")
            return

        def analysis_worker():
            self.log_message(f"🔍 Starting analysis with available data...")
            
            try:
                # Get current data from controller
                current_data = self.controller.get_all_data()
                
                # Check what data is available
                has_data = False
                loaded_platforms = []
                
                for platform, data in current_data.items():
                    if data is not None and not data.empty:
                        platform_name = platform.replace('_', ' ').title()
                        loaded_platforms.append(platform_name)
                        has_data = True
                if hasattr(self.controller, 'linkedin_data') and self.controller.linkedin_data is not None:
                    loaded_platforms.append('LinkedIn')
                    has_data = True
                if hasattr(self.controller, 'ga_data') and self.controller.ga_data is not None:
                    loaded_platforms.append('Google Analytics')
                    has_data = True
                
                # If no data in controller, try to load available data
                if not has_data:
                    self.log_message("📁 No data loaded in controller, checking for available data...")
                    available_data = self.load_available_data()
                    if available_data:
                        # Refresh platform list after loading
                        loaded_platforms = []
                        if hasattr(self.controller, 'instagram_data') and self.controller.instagram_data is not None:
                            loaded_platforms.append('Instagram')
                        if hasattr(self.controller, 'linkedin_data') and self.controller.linkedin_data is not None:
                            loaded_platforms.append('LinkedIn')
                        if hasattr(self.controller, 'ga_data') and self.controller.ga_data is not None:
                            loaded_platforms.append('Google Analytics')
                        has_data = len(loaded_platforms) > 0
                
                if not has_data:
                    self.log_message("❌ No data available for analysis")
                    messagebox.showwarning("No Data", "No data available for analysis. Please load some data first.")
                    return None
                
                self.log_message(f"📊 Found data for: {', '.join(loaded_platforms)}")
                
                # Try to perform join if multiple platforms have data
                join_successful = False
                if len(loaded_platforms) > 1:
                    self.log_message(f"� Attempting data join for {len(loaded_platforms)} platforms...")
                    try:
                        if hasattr(self.controller, 'join_all_data'):
                            join_successful = self.controller.join_all_data(period=self.join_period)
                            if join_successful:
                                self.log_message("✅ Data join successful! Cross-platform analysis available.")
                            else:
                                self.log_message("⚠️ Data join failed, proceeding with individual platform analysis")
                    except Exception as e:
                        self.log_message(f"⚠️ Join error: {str(e)}, proceeding with individual platform analysis")
                else:
                    self.log_message(f"📱 Single platform analysis ({loaded_platforms[0]})")
                
                # Run analysis using controller
                results = None
                try:
                    if hasattr(self.controller, 'run_complete_analysis'):
                        results = self.controller.run_complete_analysis()
                        self.results = results
                        self.log_message("✅ Analysis completed successfully")
                    else:
                        self.log_message("⚠️ Analysis method not available in controller")
                        results = {"status": "completed", "message": "Basic analysis done", "platforms": loaded_platforms}
                        self.results = results
                except Exception as analysis_error:
                    self.log_message(f"⚠️ Analysis error: {str(analysis_error)}, proceeding with visualizations")
                    results = {"status": "partial", "message": "Analysis partially completed", "platforms": loaded_platforms}
                    self.results = results
                
                # Generate visualizations (this is the most important part)
                self.log_message("🎨 Generating visualizations with available data...")
                viz_count = 0
                
                try:
                    self.clear_all_plots()
                    
                    # Try each visualization type
                    try:
                        self.generate_correlation_plots()
                        viz_count += 1
                        self.log_message("✅ Correlation plots generated")
                    except Exception as e:
                        self.log_message(f"⚠️ Correlation plots: {str(e)}")
                    
                    try:
                        self.generate_trend_plots()
                        viz_count += 1
                        self.log_message("✅ Trend plots generated")
                    except Exception as e:
                        self.log_message(f"⚠️ Trend plots: {str(e)}")
                    
                    try:
                        self.generate_performance_plots()
                        viz_count += 1
                        self.log_message("✅ Performance plots generated")
                    except Exception as e:
                        self.log_message(f"⚠️ Performance plots: {str(e)}")
                    
                    try:
                        self.generate_dashboard_plots()
                        viz_count += 1
                        self.log_message("✅ Dashboard plots generated")
                    except Exception as e:
                        self.log_message(f"⚠️ Dashboard plots: {str(e)}")
                    
                    if viz_count > 0:
                        if join_successful:
                            self.log_message(f"🎉 Analysis completed with joined data! {viz_count} visualization types generated.")
                        else:
                            self.log_message(f"🎉 Analysis completed with available data! {viz_count} visualization types generated.")
                        
                        # Enable export button
                        self.btn_export.config(state=tk.NORMAL)
                        
                        # Update results display
                        self.update_results_display(results)
                        
                        # Switch to visualizations tab
                        self.notebook.select(2)  # Visualizations tab
                    else:
                        self.log_message("⚠️ No visualizations could be generated")
                        messagebox.showwarning("Visualization Error", "No visualizations could be generated with the available data.")
                    
                except Exception as viz_error:
                    self.log_message(f"❌ Visualization error: {str(viz_error)}", "ERROR")
                    messagebox.showerror("Error", f"Error generating visualizations: {str(viz_error)}")
                
                return results
                
            except Exception as e:
                self.log_message(f"❌ Analysis failed: {str(e)}", "ERROR")
                messagebox.showerror("Analysis Error", f"Analysis failed: {str(e)}")
                return None
        
        self.run_in_thread(analysis_worker)

    def update_results_display(self, results):
        """Updates the results display table with flexible data handling."""
        try:
            # Clear existing results
            for item in self.results_tree.get_children():
                self.results_tree.delete(item)
            
            # Check what data sources we have
            data_sources = []
            if hasattr(self.controller, 'instagram_data') and self.controller.instagram_data is not None:
                data_sources.append("Instagram")
            if hasattr(self.controller, 'linkedin_data') and self.controller.linkedin_data is not None:
                data_sources.append("LinkedIn")
            if hasattr(self.controller, 'ga_data') and self.controller.ga_data is not None:
                data_sources.append("Google Analytics")
            
            joined_data = self.controller.get_joined_data() if hasattr(self.controller, 'get_joined_data') else None
            has_joined_data = joined_data is not None and not (hasattr(joined_data, 'empty') and joined_data.empty)
            
            # Add data availability info
            if has_joined_data:
                self.results_tree.insert("", "end", 
                    values=("Data Type", "Cross-platform Analysis", f"{len(joined_data)} rows", "✓ Available", ""))
            else:
                analysis_type = f"Individual Platform ({'|'.join(data_sources)})" if data_sources else "No Data"
                self.results_tree.insert("", "end", 
                    values=("Data Type", analysis_type, "", "✓ Available" if data_sources else "✗ Missing", ""))
            
            # Add platform-specific info
            for source in data_sources:
                if source == "Instagram" and hasattr(self.controller, 'instagram_data'):
                    data = self.controller.instagram_data
                    self.results_tree.insert("", "end", 
                        values=(f"{source} Data", f"{len(data)} rows", f"{len(data.columns)} columns", "✓ Loaded", ""))
                elif source == "LinkedIn" and hasattr(self.controller, 'linkedin_data'):
                    data = self.controller.linkedin_data
                    self.results_tree.insert("", "end", 
                        values=(f"{source} Data", f"{len(data)} rows", f"{len(data.columns)} columns", "✓ Loaded", ""))
                elif source == "Google Analytics" and hasattr(self.controller, 'ga_data'):
                    data = self.controller.ga_data
                    self.results_tree.insert("", "end", 
                        values=(f"{source} Data", f"{len(data)} rows", f"{len(data.columns)} columns", "✓ Loaded", ""))
            
            # Process analysis results if available
            if isinstance(results, dict):
                # Add separator
                self.results_tree.insert("", "end", values=("", "", "", "", ""))
                self.results_tree.insert("", "end", values=("Analysis Results", "--- ANALYSIS RESULTS ---", "", "", ""))
                
                for key, value in results.items():
                    if isinstance(value, dict):
                        # Handle nested results (like correlation matrices)
                        for subkey, subvalue in value.items():
                            if isinstance(subvalue, (int, float)):
                                correlation_strength = ""
                                if abs(subvalue) > 0.7:
                                    correlation_strength = "Strong"
                                elif abs(subvalue) > 0.3:
                                    correlation_strength = "Moderate"
                                else:
                                    correlation_strength = "Weak"
                                
                                self.results_tree.insert("", "end", 
                                    values=(f"{key}", f"{subkey}", f"{subvalue:.3f}", correlation_strength, ""))
                            else:
                                self.results_tree.insert("", "end", 
                                    values=(f"{key}", f"{subkey}", str(subvalue), "", ""))
                    elif isinstance(value, (int, float)):
                        self.results_tree.insert("", "end", 
                            values=(key, f"{value:.3f}", "", "", ""))
                    else:
                        self.results_tree.insert("", "end", 
                            values=(key, str(value), "", "", ""))
            else:
                # Simple results
                self.results_tree.insert("", "end", 
                    values=("Analysis Status", "Completed Successfully", "", "✓", ""))
            
            # Add summary information
            self.results_tree.insert("", "end", values=("", "", "", "", ""))
            platforms_analyzed = " + ".join(data_sources) if data_sources else "None"
            self.results_tree.insert("", "end", 
                values=("Summary", f"Platforms: {platforms_analyzed}", f"Visualizations: Generated", "✓ Complete", ""))
                    
        except Exception as e:
            self.log_message(f"Error updating results display: {str(e)}", "ERROR")
            # Fallback display
            self.results_tree.insert("", "end", 
                values=("Error", f"Display Error: {str(e)}", "", "⚠️", ""))

    def generate_visualizations(self):
        """Generates visualizations manually."""
        def viz_worker():
            self.log_message("🎨 Generating visualizations...")
            
            try:
                self.clear_all_plots()
                self.generate_correlation_plots()
                self.generate_trend_plots()
                self.generate_performance_plots()
                self.generate_dashboard_plots()
                
                self.log_message("✅ Visualizations generated successfully!")
                
                # Switch to visualizations tab
                self.notebook.select(2)  # Visualizations tab
                
                return True
                
            except Exception as e:
                self.log_message(f"❌ Visualization generation failed: {str(e)}", "ERROR")
                return False
        
        self.run_in_thread(viz_worker)

    def clear_all_plots(self):
        """Clears all plot canvases safely for all platforms."""
        try:
            # Clear plots for all platforms and visualization types
            if hasattr(self, 'viz_figures'):
                for platform in self.viz_figures:
                    for viz_type in self.viz_figures[platform]:
                        if hasattr(self.viz_figures[platform][viz_type], 'clear'):
                            self.viz_figures[platform][viz_type].clear()
                        
                        # Redraw canvas
                        if platform in self.viz_canvases and viz_type in self.viz_canvases[platform]:
                            if hasattr(self.viz_canvases[platform][viz_type], 'draw'):
                                self.viz_canvases[platform][viz_type].draw()
            
            # Legacy compatibility - clear old references if they exist
            legacy_figs = ['corr_fig', 'trend_fig', 'perf_fig', 'dashboard_fig']
            legacy_canvases = ['corr_canvas', 'trend_canvas', 'perf_canvas', 'dashboard_canvas']
            
            for fig_name in legacy_figs:
                if hasattr(self, fig_name):
                    fig = getattr(self, fig_name)
                    if hasattr(fig, 'clear'):
                        fig.clear()
            
            for canvas_name in legacy_canvases:
                if hasattr(self, canvas_name):
                    canvas = getattr(self, canvas_name)
                    if hasattr(canvas, 'draw'):
                        canvas.draw()
                
        except Exception as e:
            # Log the error but don't crash
            if hasattr(self, 'log_message'):
                self.log_message(f"Warning: Error clearing plots: {str(e)}", "WARNING")
            else:
                print(f"Warning: Error clearing plots: {str(e)}")

    def show_no_data_message(self, fig, canvas, tab_name):
        """Shows a no data message in the specified figure."""
        fig.clear()
        ax = fig.add_subplot(111)
        ax.text(0.5, 0.5, f'📊 {tab_name}\n\nNo data available.\nPlease load and analyze data first!', 
                ha='center', va='center', fontsize=14, 
                bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgray", alpha=0.7))
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis('off')
        canvas.draw()

    def show_error_message(self, fig, canvas, error_msg):
        """Shows an error message in the specified figure."""
        fig.clear()
        ax = fig.add_subplot(111)
        ax.text(0.5, 0.5, f'❌ Error\n\n{error_msg}', 
                ha='center', va='center', fontsize=12, 
                bbox=dict(boxstyle="round,pad=0.3", facecolor="lightcoral", alpha=0.7))
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.axis('off')
        canvas.draw()

    def generate_correlation_plots(self):
        """Generates correlation plots for all available platforms."""
        try:
            # Generate for each platform
            self.generate_platform_correlations('instagram', self.controller.instagram_data if hasattr(self.controller, 'instagram_data') else None)
            self.generate_platform_correlations('linkedin', self.controller.linkedin_data if hasattr(self.controller, 'linkedin_data') else None)
            self.generate_platform_correlations('google_analytics', self.controller.ga_data if hasattr(self.controller, 'ga_data') else None)
            
            # Generate cross-platform if joined data exists
            joined_data = self.controller.get_joined_data() if hasattr(self.controller, 'get_joined_data') else None
            if joined_data is not None and not (hasattr(joined_data, 'empty') and joined_data.empty):
                self.generate_platform_correlations('cross_platform', joined_data)
            else:
                self.show_no_data_for_platform('cross_platform', 'correlations', "Cross-Platform Correlations\n\nJoin multiple platforms to see\ncross-platform correlations")
                
        except Exception as e:
            self.log_message(f"Error generating correlation plots: {str(e)}", "ERROR")

    def generate_platform_correlations(self, platform, data):
        """Generates correlation plot for a specific platform."""
        try:
            if platform not in self.viz_figures or 'correlations' not in self.viz_figures[platform]:
                return
                
            fig = self.viz_figures[platform]['correlations']
            canvas = self.viz_canvases[platform]['correlations']
            
            if data is None or (hasattr(data, 'empty') and data.empty):
                self.show_no_data_for_platform(platform, 'correlations', f"{platform.replace('_', ' ').title()} Correlations\n\nNo data available for this platform")
                return
            
            fig.clear()
            ax = fig.add_subplot(111)
            
            # Get numeric columns
            if hasattr(data, 'select_dtypes'):
                numeric_cols = data.select_dtypes(include=['float64', 'int64']).columns
                
                if len(numeric_cols) >= 2:
                    # Calculate correlation matrix
                    corr_matrix = data[numeric_cols].corr()
                    
                    # Create heatmap
                    import numpy as np
                    im = ax.imshow(corr_matrix, cmap='coolwarm', aspect='auto', vmin=-1, vmax=1)
                    
                    # Set ticks and labels
                    ax.set_xticks(range(len(numeric_cols)))
                    ax.set_yticks(range(len(numeric_cols)))
                    ax.set_xticklabels(numeric_cols, rotation=45, ha='right')
                    ax.set_yticklabels(numeric_cols)
                    
                    # Add correlation values as text
                    for i in range(len(numeric_cols)):
                        for j in range(len(numeric_cols)):
                            value = corr_matrix.iloc[i, j]
                            ax.text(j, i, f'{value:.2f}', ha='center', va='center', 
                                   color='white' if abs(value) > 0.5 else 'black')
                    
                    # Add colorbar
                    cbar = fig.colorbar(im, ax=ax)
                    cbar.set_label('Correlation Coefficient')
                    
                    platform_name = platform.replace('_', ' ').title()
                    ax.set_title(f'{platform_name} - Correlation Matrix')
                    
                else:
                    ax.text(0.5, 0.5, f'{platform.replace("_", " ").title()}\n\nInsufficient numeric data\nfor correlation analysis', 
                           ha='center', va='center', fontsize=12,
                           bbox=dict(boxstyle="round,pad=0.3", facecolor="lightyellow", alpha=0.7))
                    ax.set_xlim(0, 1)
                    ax.set_ylim(0, 1)
                    ax.axis('off')
            
            fig.tight_layout()
            canvas.draw()
            
        except Exception as e:
            self.show_error_for_platform(platform, 'correlations', f"Correlation error: {str(e)}")

    def show_no_data_for_platform(self, platform, viz_type, message):
        """Shows no data message for specific platform and visualization type."""
        if platform in self.viz_figures and viz_type in self.viz_figures[platform]:
            fig = self.viz_figures[platform][viz_type]
            canvas = self.viz_canvases[platform][viz_type]
            
            fig.clear()
            ax = fig.add_subplot(111)
            ax.text(0.5, 0.5, message, ha='center', va='center', fontsize=12,
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightgray", alpha=0.7))
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')
            canvas.draw()

    def show_error_for_platform(self, platform, viz_type, error_msg):
        """Shows error message for specific platform and visualization type."""
        if platform in self.viz_figures and viz_type in self.viz_figures[platform]:
            fig = self.viz_figures[platform][viz_type]
            canvas = self.viz_canvases[platform][viz_type]
            
            fig.clear()
            ax = fig.add_subplot(111)
            ax.text(0.5, 0.5, f'❌ Error\n\n{error_msg}', ha='center', va='center', fontsize=12,
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightcoral", alpha=0.7))
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')
            canvas.draw()

    def generate_trend_plots(self):
        """Generates trend plots for all available platforms."""
        try:
            # Generate for each platform
            self.generate_platform_trends('instagram', self.controller.instagram_data if hasattr(self.controller, 'instagram_data') else None)
            self.generate_platform_trends('linkedin', self.controller.linkedin_data if hasattr(self.controller, 'linkedin_data') else None)
            self.generate_platform_trends('google_analytics', self.controller.ga_data if hasattr(self.controller, 'ga_data') else None)
            
            # Generate cross-platform if joined data exists
            joined_data = self.controller.get_joined_data() if hasattr(self.controller, 'get_joined_data') else None
            if joined_data is not None and not (hasattr(joined_data, 'empty') and joined_data.empty):
                self.generate_platform_trends('cross_platform', joined_data)
            else:
                self.show_no_data_for_platform('cross_platform', 'trends', "Cross-Platform Trends\n\nJoin multiple platforms to see\ncross-platform trend analysis")
                
        except Exception as e:
            self.log_message(f"Error generating trend plots: {str(e)}", "ERROR")

    def generate_platform_trends(self, platform, data):
        """Generates trend plot for a specific platform."""
        try:
            if platform not in self.viz_figures or 'trends' not in self.viz_figures[platform]:
                return
                
            fig = self.viz_figures[platform]['trends']
            canvas = self.viz_canvases[platform]['trends']
            
            if data is None or (hasattr(data, 'empty') and data.empty):
                self.show_no_data_for_platform(platform, 'trends', f"{platform.replace('_', ' ').title()} Trends\n\nNo data available for this platform")
                return
            
            fig.clear()
            ax = fig.add_subplot(111)
            
            # Check if we have time-series data
            if hasattr(data, 'columns'):
                date_col = next((col for col in data.columns if col.lower() in ['date', 'time', 'timestamp']), None)
                numeric_cols = data.select_dtypes(include=['float64', 'int64']).columns
                
                if date_col and len(numeric_cols) > 0:
                    # Sort by date
                    data_sorted = data.sort_values(date_col)
                    
                    # Plot up to 4 most important metrics
                    for i, col in enumerate(numeric_cols[:4]):
                        ax.plot(data_sorted[date_col], data_sorted[col], 
                               marker='o', label=col, alpha=0.8)
                    
                    platform_name = platform.replace('_', ' ').title()
                    ax.set_title(f'{platform_name} - Trend Analysis')
                    ax.set_xlabel('Time')
                    ax.set_ylabel('Value')
                    ax.legend()
                    ax.grid(True, alpha=0.3)
                    
                    # Rotate x-axis labels for better readability
                    import matplotlib.pyplot as plt
                    plt.setp(ax.xaxis.get_majorticklabels(), rotation=45)
                    
                elif len(numeric_cols) > 0:
                    # No date column, plot index-based trends
                    for i, col in enumerate(numeric_cols[:4]):
                        ax.plot(data[col], marker='o', label=col, alpha=0.8)
                    
                    platform_name = platform.replace('_', ' ').title()
                    ax.set_title(f'{platform_name} - Metric Progression')
                    ax.set_xlabel('Index')
                    ax.set_ylabel('Value')
                    ax.legend()
                    ax.grid(True, alpha=0.3)
                    
                else:
                    ax.text(0.5, 0.5, f'{platform.replace("_", " ").title()}\n\nNo numeric data available\nfor trend analysis', 
                           ha='center', va='center', fontsize=12,
                           bbox=dict(boxstyle="round,pad=0.3", facecolor="lightyellow", alpha=0.7))
                    ax.set_xlim(0, 1)
                    ax.set_ylim(0, 1)
                    ax.axis('off')
            
            fig.tight_layout()
            canvas.draw()
            
        except Exception as e:
            self.show_error_for_platform(platform, 'trends', f"Trend error: {str(e)}")

    def generate_performance_plots(self):
        """Generates performance analysis plots with available data."""
        try:
            # Try to get joined data first
            joined_data = self.controller.get_joined_data() if hasattr(self.controller, 'get_joined_data') else None
            
            # If no joined data, try to get individual platform data
            data_to_use = None
            data_source = ""
            
            if joined_data is not None and not (hasattr(joined_data, 'empty') and joined_data.empty):
                data_to_use = joined_data
                data_source = "Cross-platform"
            else:
                # Try individual platforms
                if hasattr(self.controller, 'instagram_data') and self.controller.instagram_data is not None:
                    data_to_use = self.controller.instagram_data
                    data_source = "Instagram"
                elif hasattr(self.controller, 'linkedin_data') and self.controller.linkedin_data is not None:
                    data_to_use = self.controller.linkedin_data
                    data_source = "LinkedIn"
                elif hasattr(self.controller, 'ga_data') and self.controller.ga_data is not None:
                    data_to_use = self.controller.ga_data
                    data_source = "Google Analytics"
            
            if data_to_use is None or (hasattr(data_to_use, 'empty') and data_to_use.empty):
                self.show_no_data_message(self.perf_fig, self.perf_canvas, "Performance")
                return
            
            self.perf_fig.clear()
            
            # Create subplots for different performance metrics
            ax1 = self.perf_fig.add_subplot(221)  # 2x2 grid
            ax2 = self.perf_fig.add_subplot(222)
            ax3 = self.perf_fig.add_subplot(223)
            ax4 = self.perf_fig.add_subplot(224)
            
            if hasattr(data_to_use, 'select_dtypes'):
                numeric_cols = data_to_use.select_dtypes(include=['float64', 'int64']).columns
                
                if len(numeric_cols) >= 1:
                    # Bar chart of average performance
                    means = data_to_use[numeric_cols].mean()
                    ax1.bar(range(len(means)), means.values)
                    ax1.set_title(f'{data_source} - Average Metrics')
                    ax1.set_xticks(range(len(means)))
                    ax1.set_xticklabels(means.index, rotation=45)
                    
                    # Performance distribution
                    if len(numeric_cols) >= 1:
                        main_metric = numeric_cols[0]
                        ax2.hist(data_to_use[main_metric].dropna(), bins=20, alpha=0.7)
                        ax2.set_title(f'{main_metric} Distribution')
                        ax2.set_xlabel(main_metric)
                        ax2.set_ylabel('Frequency')
                    
                    # Performance over time (if date available)
                    date_col = next((col for col in data_to_use.columns if col.lower() in ['date', 'time']), None)
                    if date_col and len(numeric_cols) >= 1:
                        data_sorted = data_to_use.sort_values(date_col)
                        ax3.plot(data_sorted[date_col], data_sorted[numeric_cols[0]], marker='o')
                        ax3.set_title('Performance Over Time')
                        ax3.tick_params(axis='x', rotation=45)
                    else:
                        ax3.text(0.5, 0.5, 'No time data\navailable', ha='center', va='center')
                        ax3.set_xlim(0, 1)
                        ax3.set_ylim(0, 1)
                        ax3.axis('off')
                    
                    # Comparative performance
                    if len(numeric_cols) >= 2:
                        ax4.scatter(data_to_use[numeric_cols[0]], data_to_use[numeric_cols[1]], alpha=0.6)
                        ax4.set_xlabel(numeric_cols[0])
                        ax4.set_ylabel(numeric_cols[1])
                        ax4.set_title('Performance Comparison')
                else:
                    ax1.text(0.5, 0.5, 'No numeric data\nfor performance analysis', 
                           ha='center', va='center', fontsize=12)
                    ax1.set_xlim(0, 1)
                    ax1.set_ylim(0, 1)
                    ax1.axis('off')
            
            self.perf_fig.tight_layout()
            self.perf_canvas.draw()
            
        except Exception as e:
            self.show_error_message(self.perf_fig, self.perf_canvas, f"Performance error: {str(e)}")

    def generate_dashboard_plots(self):
        """Generates comprehensive dashboard plots with available data."""
        try:
            # Try to get joined data first
            joined_data = self.controller.get_joined_data() if hasattr(self.controller, 'get_joined_data') else None
            
            # If no joined data, try to get individual platform data
            data_to_use = None
            data_source = ""
            
            if joined_data is not None and not (hasattr(joined_data, 'empty') and joined_data.empty):
                data_to_use = joined_data
                data_source = "Cross-platform Dashboard"
            else:
                # Try individual platforms
                if hasattr(self.controller, 'instagram_data') and self.controller.instagram_data is not None:
                    data_to_use = self.controller.instagram_data
                    data_source = "Instagram Dashboard"
                elif hasattr(self.controller, 'linkedin_data') and self.controller.linkedin_data is not None:
                    data_to_use = self.controller.linkedin_data
                    data_source = "LinkedIn Dashboard"
                elif hasattr(self.controller, 'ga_data') and self.controller.ga_data is not None:
                    data_to_use = self.controller.ga_data
                    data_source = "Google Analytics Dashboard"
            
            if data_to_use is None or (hasattr(data_to_use, 'empty') and data_to_use.empty):
                self.show_no_data_message(self.dashboard_fig, self.dashboard_canvas, "Dashboard")
                return
            
            self.dashboard_fig.clear()
            
            # Create dashboard layout
            ax1 = self.dashboard_fig.add_subplot(221)  # Top left
            ax2 = self.dashboard_fig.add_subplot(222)  # Top right
            ax3 = self.dashboard_fig.add_subplot(212)  # Bottom (spanning full width)
            
            if hasattr(data_to_use, 'select_dtypes'):
                numeric_cols = data_to_use.select_dtypes(include=['float64', 'int64']).columns
                
                if len(numeric_cols) >= 1:
                    # Key metrics summary (pie chart)
                    if len(numeric_cols) >= 3:
                        values = [data_to_use[col].sum() for col in numeric_cols[:3]]
                        labels = numeric_cols[:3]
                        ax1.pie(values, labels=labels, autopct='%1.1f%%', startangle=90)
                        ax1.set_title(f'{data_source} - Metrics Distribution')
                    
                    # Performance gauge (bar chart)
                    means = data_to_use[numeric_cols].mean()
                    ax2.barh(range(len(means)), means.values)
                    ax2.set_yticks(range(len(means)))
                    ax2.set_yticklabels(means.index)
                    ax2.set_title('Average Performance')
                    
                    # Comprehensive trend analysis
                    date_col = next((col for col in data_to_use.columns if col.lower() in ['date', 'time']), None)
                    if date_col:
                        data_sorted = data_to_use.sort_values(date_col)
                        for i, col in enumerate(numeric_cols[:4]):
                            ax3.plot(data_sorted[date_col], data_sorted[col], 
                                   label=col, marker='o', alpha=0.8)
                        ax3.set_title(data_source)
                        ax3.legend()
                        ax3.grid(True, alpha=0.3)
                        ax3.tick_params(axis='x', rotation=45)
                    else:
                        # Alternative visualization without time data
                        for i, col in enumerate(numeric_cols[:4]):
                            ax3.plot(data_to_use[col], label=col, marker='o', alpha=0.8)
                        ax3.set_title(f'{data_source} - Metrics Overview')
                        ax3.legend()
                        ax3.grid(True, alpha=0.3)
                else:
                    ax1.text(0.5, 0.5, 'No data available\nfor dashboard', 
                           ha='center', va='center', fontsize=12)
                    ax1.set_xlim(0, 1)
                    ax1.set_ylim(0, 1)
                    ax1.axis('off')
            
            self.dashboard_fig.tight_layout()
            self.dashboard_canvas.draw()
            
        except Exception as e:
            self.show_error_message(self.dashboard_fig, self.dashboard_canvas, f"Dashboard error: {str(e)}")

    def refresh_api_data(self):
        """Refreshes data from API sources."""
        def refresh_worker():
            self.log_message("🔄 Refreshing API data...")
            try:
                if hasattr(self.api_manager, 'refresh_all_data'):
                    success = self.api_manager.refresh_all_data()
                    if success:
                        self.log_message("✅ API data refreshed successfully")
                        return True
                    else:
                        raise ValueError("Failed to refresh API data")
                else:
                    self.log_message("⚠️ API refresh not available")
                    return False
            except Exception as e:
                raise ValueError(f"API refresh failed: {str(e)}")
        
        self.run_in_thread(refresh_worker)

    def generate_sample_data(self):
        """Sample data generation is disabled - only real data is shown."""
        messagebox.showinfo(
            "Sample Data Disabled", 
            "Sample data generation is disabled.\n\n"
            "This application now shows only real data from:\n"
            "• Configured APIs (Google Analytics, Instagram, LinkedIn)\n"
            "• Imported CSV/Excel files\n\n"
            "Configure your APIs in Settings or load real data files to see analytics."
        )
        self.log_message("Sample data generation disabled - showing real data only")

    def export_results(self):
        """Exports analysis results to file."""
        if not self.results:
            messagebox.showinfo("No Results", "No analysis results to export.")
            return

        filename = filedialog.asksaveasfilename(
            title="Export Analysis Results",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("Excel Files", "*.xlsx"), ("JSON Files", "*.json")]
        )

        if not filename:
            return

        try:
            if hasattr(self.controller, 'export_results'):
                success = self.controller.export_results(filename)
                if success:
                    messagebox.showinfo("Export Complete", f"Results exported to:\n{filename}")
                    self.log_message(f"Results exported to {filename}")
                else:
                    messagebox.showerror("Export Failed", "Failed to export results.")
            else:
                messagebox.showinfo("Export", "Export functionality not available in controller.")
                
        except Exception as e:
            messagebox.showerror("Export Error", f"Error exporting results:\n{str(e)}")
            self.log_message(f"Export error: {str(e)}", "ERROR")

    def start_auto_data_import(self):
        """Starts automatic data import from APIs and displays available data."""
        def import_and_display_worker():
            try:
                self.log_message("🚀 Starting automatic data import and display...")
                
                # Import fresh data from APIs if available
                if hasattr(self.api_manager, 'auto_import_data'):
                    self.log_message("📥 Importing data from APIs...")
                    success = self.api_manager.auto_import_data()
                    if success:
                        self.log_message("✅ API data import completed")
                    else:
                        self.log_message("⚠️ API import failed, will check for existing data")
                else:
                    self.log_message("ℹ️ API import not available, checking for existing data")
                
                # Try to load any available data (from API import or existing files)
                self.log_message("🔍 Loading available data...")
                available_data = self.load_available_data()
                
                if available_data:
                    self.log_message(f"📊 Found data for: {', '.join(available_data.keys())}")
                    
                    # Update current files state
                    for platform, data in available_data.items():
                        if data is not None:
                            self.current_files[platform] = f"auto_imported_{platform}.csv"
                    
                    # Automatically run analysis and show visualizations
                    self.log_message("🎨 Generating automatic visualizations...")
                    if len(available_data) > 1:
                        self.log_message(f"🔗 Multiple platforms detected - will attempt automatic data join")
                    else:
                        platform_name = list(available_data.keys())[0]
                        self.log_message(f"📱 Single platform ({platform_name}) - showing individual analysis")
                    
                    self.run_automatic_analysis()
                    
                    # Enable relevant buttons
                    self.btn_analyze.config(state=tk.NORMAL)
                    self.btn_export.config(state=tk.NORMAL)
                    
                    # Check data availability for future reference
                    self.root.after(100, self.check_data_availability)
                    
                    self.log_message("✅ Automatic data display completed!")
                    return True
                else:
                    self.log_message("ℹ️ No data available to display")
                    self.show_welcome_message()
                    return False
                    
            except Exception as e:
                self.log_message(f"❌ Auto import/display error: {str(e)}", "ERROR")
                self.show_welcome_message()
                return False
        
        # Run in thread to avoid blocking UI
        thread = threading.Thread(target=import_and_display_worker, daemon=True)
        thread.start()
    
    def load_available_data(self):
        """Loads any available data from API imports or existing files."""
        available_data = {}
        
        try:
            # Check for auto-imported data first
            auto_import_dir = os.path.join("data", "output", "auto_import")
            if os.path.exists(auto_import_dir):
                # Look for the most recent auto-imported files
                for platform in ['instagram', 'linkedin', 'google_analytics']:
                    csv_files = [f for f in os.listdir(auto_import_dir) 
                               if f.startswith(f'{platform}_data_') and f.endswith('.csv')]
                    
                    if csv_files:
                        # Get the most recent file
                        latest_file = max(csv_files, key=lambda x: os.path.getctime(
                            os.path.join(auto_import_dir, x)))
                        file_path = os.path.join(auto_import_dir, latest_file)
                        
                        # Load the data using controller
                        try:
                            if hasattr(self.controller, 'load_data_file'):
                                data = self.controller.load_data_file(file_path)
                                if data is not None and not data.empty:
                                    available_data[platform] = data
                                    self.log_message(f"📊 Loaded {platform} data: {len(data)} rows")
                        except Exception as e:
                            self.log_message(f"⚠️ Error loading {platform} data: {str(e)}")
            
            # If no auto-imported data, check for existing data in data/input
            if not available_data:
                input_dir = os.path.join("data", "input")
                if os.path.exists(input_dir):
                    for platform in ['instagram', 'linkedin', 'google_analytics']:
                        csv_files = [f for f in os.listdir(input_dir) 
                                   if platform in f.lower() and f.endswith('.csv')]
                        
                        if csv_files:
                            # Get the most recent file
                            latest_file = max(csv_files, key=lambda x: os.path.getctime(
                                os.path.join(input_dir, x)))
                            file_path = os.path.join(input_dir, latest_file)
                            
                            try:
                                if hasattr(self.controller, 'load_data_file'):
                                    data = self.controller.load_data_file(file_path)
                                    if data is not None and not data.empty:
                                        available_data[platform] = data
                                        self.log_message(f"📂 Loaded existing {platform} data: {len(data)} rows")
                            except Exception as e:
                                self.log_message(f"⚠️ Error loading existing {platform} data: {str(e)}")
            
            # Do NOT generate simulated data automatically
            # Only try to load real data from API or files
            if not available_data:
                self.log_message("📭 No real data available - Only real API data or files will be shown")
                self.log_message("💡 To load real data: use 'File → Refresh API Data' or load CSV files")
                self.log_message("💡 Real API data requires proper API configuration in config/config.yaml")
            
            # Load data into controller if any REAL data was found
            if available_data:
                self.log_message("📥 Loading REAL data into controller...")
                if hasattr(self.controller, 'load_data_from_dataframes'):
                    load_results = self.controller.load_data_from_dataframes(available_data)
                    loaded_platforms = [platform for platform, success in load_results.items() if success]
                    if loaded_platforms:
                        self.log_message(f"✅ REAL data loaded for: {', '.join(loaded_platforms)}")
                        
                        # Update the preview and status displays
                        self.update_preview()
                        self.update_status()
                        
                    else:
                        self.log_message("⚠️ No data could be loaded into controller")
            
            return available_data
            
        except Exception as e:
            self.log_message(f"❌ Error loading available data: {str(e)}", "ERROR")
            return {}
    
    def run_automatic_analysis(self):
        """Runs analysis automatically with available data and displays visualizations."""
        try:
            self.log_message("🔄 Running automatic analysis...")
            
            # Check how many platforms have data loaded
            loaded_platforms = []
            if hasattr(self.controller, 'instagram_data') and self.controller.instagram_data is not None:
                loaded_platforms.append('Instagram')
            if hasattr(self.controller, 'linkedin_data') and self.controller.linkedin_data is not None:
                loaded_platforms.append('LinkedIn')
            if hasattr(self.controller, 'ga_data') and self.controller.ga_data is not None:
                loaded_platforms.append('Google Analytics')
            
            self.log_message(f"📊 Platforms with data: {', '.join(loaded_platforms) if loaded_platforms else 'None'}")
            
            # Try to perform automatic join if multiple platforms have data
            join_successful = False
            if len(loaded_platforms) > 1:
                self.log_message(f"🔗 Attempting automatic join of {len(loaded_platforms)} platforms...")
                try:
                    if hasattr(self.controller, 'join_all_data'):
                        join_successful = self.controller.join_all_data(period=self.join_period)
                        if join_successful:
                            self.log_message(f"✅ Data join successful! Combined data available.")
                        else:
                            self.log_message("⚠️ Data join failed, will show individual platform data")
                except Exception as e:
                    self.log_message(f"⚠️ Join error: {str(e)}, will show individual platform data")
            elif len(loaded_platforms) == 1:
                self.log_message(f"📱 Single platform data ({loaded_platforms[0]}) - showing individual analysis")
            else:
                self.log_message("⚠️ No platform data available")
            
            # Clear previous visualizations
            self.clear_all_plots()
            
            # Generate visualizations with available data
            viz_generated = False
            
            # Generate correlation plots (works with joined or individual data)
            try:
                self.generate_correlation_plots()
                viz_generated = True
                self.log_message("✅ Correlation plots generated")
            except Exception as e:
                self.log_message(f"⚠️ Correlation plots: {str(e)}")
            
            # Generate trend plots (works with any data)
            try:
                self.generate_trend_plots()
                viz_generated = True
                self.log_message("✅ Trend plots generated")
            except Exception as e:
                self.log_message(f"⚠️ Trend plots: {str(e)}")
            
            # Generate performance plots (works with individual or joined data)
            try:
                self.generate_performance_plots()
                viz_generated = True
                self.log_message("✅ Performance plots generated")
            except Exception as e:
                self.log_message(f"⚠️ Performance plots: {str(e)}")
            
            # Generate dashboard plots (comprehensive overview)
            try:
                self.generate_dashboard_plots()
                viz_generated = True
                self.log_message("✅ Dashboard plots generated")
            except Exception as e:
                self.log_message(f"⚠️ Dashboard plots: {str(e)}")
            
            if viz_generated:
                # Create summary results for display
                summary_results = {
                    "platforms_analyzed": loaded_platforms,
                    "join_successful": join_successful,
                    "visualizations_generated": viz_generated,
                    "analysis_type": "Cross-platform" if join_successful else "Individual Platform"
                }
                
                # Update results display
                self.update_results_display(summary_results)
                
                if join_successful:
                    self.log_message("🎉 Automatic analysis with joined data completed!")
                else:
                    self.log_message("🎉 Automatic analysis with available individual data completed!")
                # Switch to visualizations tab automatically
                self.root.after(500, lambda: self.notebook.select(2))
            else:
                self.log_message("⚠️ No visualizations could be generated")
                
        except Exception as e:
            self.log_message(f"❌ Automatic analysis error: {str(e)}", "ERROR")

    def show_csv_formats(self):
        """Shows information about expected CSV formats."""
        info_text = """Expected CSV Formats:

Instagram CSV:
- date: Date column (YYYY-MM-DD)
- impressions: Number of impressions
- reach: Number of reach
- engagement: Engagement count
- followers: Follower count

LinkedIn CSV:
- date: Date column (YYYY-MM-DD)
- impressions: Post impressions
- clicks: Link clicks
- likes: Post likes
- shares: Post shares

Google Analytics CSV:
- date: Date column (YYYY-MM-DD)
- sessions: Website sessions
- users: Unique users
- pageviews: Page views
- bounce_rate: Bounce rate percentage"""
        messagebox.showinfo("CSV Formats", info_text)

    def _auto_load_ga4_data(self):
        """Auto-carica i dati GA4 se configurato nel config.yaml."""
        try:
            from ..config import get_config
            config = get_config()
            
            if not config.get('api.google_analytics.enabled'):
                self.log_message("ℹ️ GA4 API disabled in config")
                return
            
            # Verifica se la configurazione GA4 è disponibile
            credentials_path = config.get('api.google_analytics.credentials_path')
            property_id = config.get('api.google_analytics.property_id')
            
            if not credentials_path or not property_id:
                self.log_message("⚠️ GA4 API configuration incomplete in config.yaml")
                return
            
            if not os.path.exists(credentials_path):
                self.log_message(f"⚠️ GA4 credentials file not found: {credentials_path}")
                return
            
            # Configura automaticamente GA4 API
            if hasattr(self.controller, 'ga_handler') and self.controller.ga_handler:
                success = self.controller.ga_handler.setup_ga4_api()
                
                if success:
                    self.log_message("✅ GA4 API configured automatically from config.yaml")
                    
                    # Auto-carica dati degli ultimi 30 giorni
                    end_date = datetime.now()
                    start_date = end_date - timedelta(days=30)
                    
                    self.log_message(f"📊 Loading GA4 data: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
                    
                    data = self.controller.ga_handler.load_from_ga4_api(
                        start_date.strftime('%Y-%m-%d'),
                        end_date.strftime('%Y-%m-%d'),
                        str(property_id)
                    )
                    
                    if data is not None and not data.empty:
                        self.current_files['google_analytics'] = f"GA4_API_Auto_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}"
                        self.btn_analyze.config(state=tk.NORMAL)
                        
                        # Aggiorna la preview
                        self.update_preview()
                        self.update_status()
                        self.check_data_availability()
                        
                        self.log_message(f"✅ GA4 API auto-loaded: {len(data)} rows from last 30 days")
                    else:
                        self.log_message("⚠️ No GA4 data received for auto-load")
                else:
                    self.log_message("❌ GA4 API auto-configuration failed")
            else:
                self.log_message("❌ GA4 handler not available")
                
        except Exception as e:
            self.log_message(f"❌ Error auto-loading GA4 data: {e}", "ERROR")
        ga4_frame.pack(fill=tk.X, pady=(0, 20))
        
        # Credentials file selection
        cred_frame = ttk.Frame(ga4_frame)
        cred_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(cred_frame, text="Credentials File:").pack(anchor=tk.W)
        
        cred_input_frame = ttk.Frame(cred_frame)
        cred_input_frame.pack(fill=tk.X, pady=(5, 0))
        
        self.ga4_credentials_var = tk.StringVar()
        self.ga4_credentials_entry = ttk.Entry(cred_input_frame, textvariable=self.ga4_credentials_var, width=60)
        self.ga4_credentials_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        ttk.Button(cred_input_frame, text="Browse", 
                  command=self.browse_ga4_credentials).pack(side=tk.RIGHT, padx=(5, 0))
        
        # Property ID
        prop_frame = ttk.Frame(ga4_frame)
        prop_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Label(prop_frame, text="Property ID (properties/123456789):").pack(anchor=tk.W)
        
        self.ga4_property_var = tk.StringVar()
        self.ga4_property_entry = ttk.Entry(prop_frame, textvariable=self.ga4_property_var, width=60)
        self.ga4_property_entry.pack(fill=tk.X, pady=(5, 0))
        
        # Buttons
        button_frame = ttk.Frame(ga4_frame)
        button_frame.pack(fill=tk.X, padx=10, pady=10)
        
        ttk.Button(button_frame, text="🔧 Configure GA4", 
                  command=self.configure_ga4_api).pack(side=tk.LEFT, padx=(0, 5))
        
        ttk.Button(button_frame, text="🧪 Test Connection", 
                  command=self.test_ga4_connection).pack(side=tk.LEFT, padx=5)
        
        ttk.Button(button_frame, text="📊 Load from API", 
                  command=self.load_from_ga4_api).pack(side=tk.LEFT, padx=5)
        
        # Status
        self.ga4_status_label = ttk.Label(ga4_frame, text="❌ GA4 API not configured", 
                                         foreground="red")
        self.ga4_status_label.pack(padx=10, pady=(0, 10))
        
        # Date range for API loading
        date_frame = ttk.LabelFrame(main_container, text="Date Range for API Data")
        date_frame.pack(fill=tk.X, pady=(0, 20))
        
        date_input_frame = ttk.Frame(date_frame)
        date_input_frame.pack(fill=tk.X, padx=10, pady=10)
        
        # Start date
        ttk.Label(date_input_frame, text="Start Date (YYYY-MM-DD):").grid(row=0, column=0, sticky=tk.W, pady=5)
        self.api_start_date_var = tk.StringVar(value=(datetime.now() - timedelta(days=30)).strftime('%Y-%m-%d'))
        ttk.Entry(date_input_frame, textvariable=self.api_start_date_var, width=15).grid(row=0, column=1, padx=5, pady=5)
        
        # End date
        ttk.Label(date_input_frame, text="End Date (YYYY-MM-DD):").grid(row=1, column=0, sticky=tk.W, pady=5)
        self.api_end_date_var = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
        ttk.Entry(date_input_frame, textvariable=self.api_end_date_var, width=15).grid(row=1, column=1, padx=5, pady=5)
        
        # Instructions
        instructions_frame = ttk.LabelFrame(main_container, text="📚 Setup Instructions")
        instructions_frame.pack(fill=tk.BOTH, expand=True)
        
        instructions_text = tk.Text(instructions_frame, height=15, wrap=tk.WORD, 
                                   font=('Segoe UI', 9))
        instructions_text.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        instructions_content = """🚀 Google Analytics 4 API Setup Guide:

1. 📋 Prerequisites:
   • Google Analytics 4 property configured
   • Google Cloud Console project with GA4 API enabled
   • Service account credentials (JSON file)

2. 🔑 Create Service Account:
   • Go to Google Cloud Console (console.cloud.google.com)
   • Select your project or create a new one
   • Navigate to "APIs & Services" → "Credentials"
   • Click "Create Credentials" → "Service Account"
   • Download the JSON key file

3. 🔗 Enable Analytics API:
   • In Google Cloud Console, go to "APIs & Services" → "Library"
   • Search for "Google Analytics Data API"
   • Click "Enable"

4. 👥 Grant Access:
   • In Google Analytics, go to Admin
   • Select your property
   • Go to "Property Access Management"
   • Add the service account email with "Viewer" role

5. 📊 Configure in App:
   • Upload the JSON credentials file
   • Enter your GA4 Property ID (found in GA4 → Admin → Property Settings)
   • Test the connection
   • Load data using the API

💡 Property ID Format: properties/123456789 (where 123456789 is your GA4 property ID)

🔍 Where to find Property ID:
   • Google Analytics → Admin → Property Settings → Property Details
   • Look for "Property ID" field"""
        
        instructions_text.insert(1.0, instructions_content)
        instructions_text.config(state=tk.DISABLED)
        
        # Add scrollbar
        scrollbar = ttk.Scrollbar(instructions_frame, orient=tk.VERTICAL, command=instructions_text.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        instructions_text.config(yscrollcommand=scrollbar.set)

    def browse_ga4_credentials(self):
        """Apre il dialog per selezionare il file delle credenziali GA4."""
        from tkinter import filedialog
        
        file_path = filedialog.askopenfilename(
            title="Select GA4 Credentials JSON File",
            filetypes=[("JSON files", "*.json"), ("All files", "*.*")]
        )
        
        if file_path:
            self.ga4_credentials_var.set(file_path)
            self.log_message(f"GA4 credentials file selected: {file_path}")

    def configure_ga4_api(self):
        """Configura l'API GA4 con le credenziali fornite."""
        credentials_path = self.ga4_credentials_var.get()
        property_id = self.ga4_property_var.get()
        
        if not credentials_path:
            messagebox.showerror("Error", "Please select a credentials file first.")
            return
        
        if not property_id:
            messagebox.showerror("Error", "Please enter a Property ID.")
            return
        
        if not property_id.startswith("properties/"):
            messagebox.showerror("Error", "Property ID must be in format: properties/123456789")
            return
        
        try:
            self.log_message("🔧 Configuring GA4 API...")
            
            # Configura l'API nel controller
            success = self.controller.ga_handler.setup_ga4_api(credentials_path, property_id)
            
            if success:
                self.ga4_status_label.config(text="✅ GA4 API configured successfully", 
                                           foreground="green")
                self.log_message("✅ GA4 API configured successfully")
                messagebox.showinfo("Success", "GA4 API configured successfully!")
            else:
                self.ga4_status_label.config(text="❌ GA4 API configuration failed", 
                                           foreground="red")
                self.log_message("❌ GA4 API configuration failed")
                messagebox.showerror("Error", "Failed to configure GA4 API. Check credentials and property ID.")
        
        except Exception as e:
            self.ga4_status_label.config(text="❌ GA4 API configuration error", 
                                       foreground="red")
            self.log_message(f"❌ GA4 API configuration error: {e}", "ERROR")
            messagebox.showerror("Error", f"Configuration error: {str(e)}")

    def test_ga4_connection(self):
        """Testa la connessione all'API GA4."""
        property_id = self.ga4_property_var.get()
        
        if not property_id:
            messagebox.showerror("Error", "Please enter a Property ID first.")
            return
        
        try:
            self.log_message("🧪 Testing GA4 connection...")
            
            success = self.controller.ga_handler.test_ga4_connection(property_id)
            
            if success:
                self.log_message("✅ GA4 connection test successful")
                messagebox.showinfo("Success", "GA4 connection test successful!")
            else:
                self.log_message("❌ GA4 connection test failed")
                messagebox.showerror("Error", "GA4 connection test failed. Check your configuration.")
        
        except Exception as e:
            self.log_message(f"❌ GA4 connection test error: {e}", "ERROR")
            messagebox.showerror("Error", f"Connection test error: {str(e)}")

    def load_from_ga4_api(self):
        """Carica i dati direttamente dall'API GA4."""
        property_id = self.ga4_property_var.get()
        start_date = self.api_start_date_var.get()
        end_date = self.api_end_date_var.get()
        
        if not property_id:
            messagebox.showerror("Error", "Please enter a Property ID first.")
            return
        
        if not start_date or not end_date:
            messagebox.showerror("Error", "Please enter both start and end dates.")
            return
        
        try:
            # Valida formato date
            datetime.strptime(start_date, '%Y-%m-%d')
            datetime.strptime(end_date, '%Y-%m-%d')
        except ValueError:
            messagebox.showerror("Error", "Please enter dates in YYYY-MM-DD format.")
            return
        
        try:
            self.log_message(f"📊 Loading data from GA4 API ({start_date} to {end_date})...")
            self.progress.start()
            
            # Carica i dati dall'API
            data = self.controller.ga_handler.load_from_ga4_api(start_date, end_date, property_id)
            
            if data is not None and not data.empty:
                self.current_files['google_analytics'] = f"GA4_API_{start_date}_{end_date}"
                self.btn_analyze.config(state=tk.NORMAL)
                
                # Aggiorna la preview
                self.update_preview()
                self.update_status()
                self.check_data_availability()
                
                self.log_message(f"✅ GA4 API data loaded successfully: {len(data)} rows")
                messagebox.showinfo("Success", f"GA4 data loaded successfully!\n{len(data)} rows imported.")
            else:
                self.log_message("❌ No data received from GA4 API")
                messagebox.showwarning("Warning", "No data received from GA4 API for the specified date range.")
        
        except Exception as e:
            self.log_message(f"❌ Error loading GA4 API data: {e}", "ERROR")
            messagebox.showerror("Error", f"Failed to load GA4 data: {str(e)}")
        
        finally:
            self.progress.stop()

    def show_about(self):
        """Shows about dialog."""
        about_text = """Marketing Analytics Pro
Version 2.0

A modern marketing analytics application for analyzing and correlating 
social media metrics across Instagram, LinkedIn, and Google Analytics.

Features:
• Multi-platform data analysis
• Correlation analysis
• Trend visualization
• Performance metrics
• Interactive dashboards
• Data export capabilities

© 2024 Marketing Analytics Team"""
        messagebox.showinfo("About Marketing Analytics Pro", about_text)


def main():
    """Funzione principale per avviare la GUI."""
    try:
        app = MarketingAnalyticsGUI()
        app.run()
    except Exception as e:
        messagebox.showerror("Errore Critico", f"Errore nell'avvio dell'applicazione:\\n{e}")


if __name__ == "__main__":
    main()
