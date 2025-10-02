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
import numpy as np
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
        # DISABILITATO: Auto-loading non richiesto dall'utente
        # self.root.after(1000, self.start_auto_data_import)

    def create_enhanced_scroll_handler(self, canvas_container):
        """Creates an enhanced scroll handler with better trackpad/mousepad support and scroll limits."""
        def _enhanced_scroll_handler(event):
            try:
                # Get current scroll position and limits
                current_top = canvas_container.canvasy(0)
                scroll_top, scroll_bottom = canvas_container.yview()
                
                # Determine scroll direction and amount
                delta = 0
                
                # Method 1: Standard Windows mouse wheel with improved trackpad detection
                if hasattr(event, 'delta') and event.delta != 0:
                    # Normalize delta for different devices
                    if abs(event.delta) < 120:
                        # Likely trackpad - use raw delta for smoother scrolling
                        delta = -1 if event.delta > 0 else 1
                    else:
                        # Standard mouse wheel
                        delta = int(-1 * (event.delta / 120))
                
                # Method 2: Linux/X11 button events
                elif hasattr(event, 'num'):
                    if event.num == 4:  # Scroll up
                        delta = -1
                    elif event.num == 5:  # Scroll down
                        delta = 1
                
                # Method 3: Alternative Windows trackpad events
                elif hasattr(event, 'state'):
                    # Detect different scroll states
                    if event.state & 0x1:  # Shift key modifier (sometimes used by trackpads)
                        delta = -1
                    else:
                        delta = 1
                
                # Apply scroll limits (like GA)
                if delta != 0:
                    # Check if we're at the limits
                    if delta < 0 and scroll_top <= 0.0:
                        # At top limit, don't scroll up further
                        return "break"
                    elif delta > 0 and scroll_bottom >= 1.0:
                        # At bottom limit, don't scroll down further
                        return "break"
                    else:
                        # Safe to scroll
                        canvas_container.yview_scroll(delta, "units")
                        return "break"  # Prevent further event propagation
                
            except Exception:
                try:
                    # Final fallback with basic limit checking
                    scroll_top, scroll_bottom = canvas_container.yview()
                    if scroll_top > 0.0 or scroll_bottom < 1.0:
                        canvas_container.yview_scroll(-1, "units")
                    return "break"
                except:
                    pass
        
        return _enhanced_scroll_handler
        
    def update_blog_scroll_region(self):
        """Updates the scroll region for Blog section after content changes."""
        try:
            if hasattr(self, '_blog_canvas_container') and self._blog_canvas_container:
                # Update scroll region
                self._blog_canvas_container.update_idletasks()
                self._blog_canvas_container.configure(scrollregion=self._blog_canvas_container.bbox("all"))
                
                # Update scrollbar
                if hasattr(self, '_blog_scrollbar') and self._blog_scrollbar:
                    self._blog_scrollbar.set(*self._blog_canvas_container.yview())
                
                # Reset to top position for consistent behavior
                self._blog_canvas_container.yview_moveto(0.0)
                
                self.log_message("✅ Blog scroll region updated")
        except Exception as e:
            self.log_message(f"⚠️ Could not update Blog scroll region: {e}")
        
    def add_tooltip_to_plot(self, ax, line, dates, values, metric_name):
        """Adds interactive tooltip functionality to a plot line."""
        try:
            import matplotlib.pyplot as plt
            from matplotlib.patches import Rectangle
            
            # Store tooltip data
            tooltip_data = list(zip(dates, values))
            
            # Create annotation for tooltip
            annot = ax.annotate('', xy=(0,0), xytext=(20,20), textcoords="offset points",
                               bbox=dict(boxstyle="round", fc="white", alpha=0.9, edgecolor='gray'),
                               arrowprops=dict(arrowstyle="->", connectionstyle="arc3,rad=0"))
            annot.set_visible(False)
            
            def on_hover(event):
                if event.inaxes == ax:
                    # Get the line data
                    line_data = line[0] if isinstance(line, list) else line
                    contains, attrd = line_data.contains(event)
                    
                    if contains:
                        # Find closest point
                        try:
                            ind = attrd['ind'][0]
                            date_str = dates.iloc[ind].strftime('%d/%m/%Y') if hasattr(dates.iloc[ind], 'strftime') else str(dates.iloc[ind])
                            value = values.iloc[ind]
                            
                            # Update annotation
                            if metric_name == 'Engagement_Rate':
                                tooltip_text = f"{metric_name}\nData: {date_str}\nValore: {value:.2f}"
                            else:
                                tooltip_text = f"{metric_name}\nData: {date_str}\nValore: {value:,.0f}"
                            
                            annot.xy = (dates.iloc[ind], value)
                            annot.set_text(tooltip_text)
                            annot.set_visible(True)
                            ax.figure.canvas.draw_idle()
                        except (IndexError, AttributeError):
                            pass
                    else:
                        if annot.get_visible():
                            annot.set_visible(False)
                            ax.figure.canvas.draw_idle()
                else:
                    if annot.get_visible():
                        annot.set_visible(False)
                        ax.figure.canvas.draw_idle()
            
            # Connect hover event
            ax.figure.canvas.mpl_connect('motion_notify_event', on_hover)
            
        except Exception as e:
            # Tooltip functionality is optional - continue without it if it fails
            self.log_message(f"⚠️ Could not add tooltip to {metric_name}: {e}")
            pass
        
    def bind_enhanced_scroll(self, widgets, scroll_handler):
        """Binds enhanced scroll events to multiple widgets for maximum compatibility."""
        for widget in widgets:
            try:
                # Primary Windows events
                widget.bind("<MouseWheel>", scroll_handler)
                
                # Linux/X11 events  
                widget.bind("<Button-4>", scroll_handler)
                widget.bind("<Button-5>", scroll_handler)
                
                # Additional Windows trackpad events
                widget.bind("<Shift-MouseWheel>", scroll_handler)
                widget.bind("<Control-MouseWheel>", scroll_handler) 
                
                # Focus events to ensure scroll capture
                widget.bind("<Enter>", lambda e: widget.focus_set())
                widget.bind("<Button-1>", lambda e: widget.focus_set())
                
                # Additional scroll sensitivity events for better trackpad support
                try:
                    widget.bind("<Alt-MouseWheel>", scroll_handler)
                    widget.bind("<Double-Button-1>", lambda e: widget.focus_set())
                except:
                    pass
                
            except Exception as e:
                # Some events might not be supported on all platforms
                self.log_message(f"⚠️ Could not bind scroll event to {widget}: {e}")
                pass
        
        # Notifica l'utente che l'auto-loading è disabilitato
        self.root.after(500, lambda: self.log_message("ℹ️ Auto-loading disabilitato. Usa File → Open Files per caricare dati manualmente."))
        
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

        self.btn_ga4_load = ttk.Button(file_frame, text="Load GA4 Data", command=self.manual_load_ga4_data)
        self.btn_ga4_load.pack(side=tk.LEFT, padx=5, pady=5)

        self.btn_blog_load = ttk.Button(file_frame, text="Load Blog Data", command=self.load_blog_data)
        self.btn_blog_load.pack(side=tk.LEFT, padx=5, pady=5)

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
        # DISABILITATO: Auto-loading non richiesto dall'utente
        # self._auto_load_ga4_data()

        self.apply_theme()
    
    def create_menu(self):
        """Creates the application menu bar."""
        menubar = tk.Menu(self.root)
        self.root.config(menu=menubar)

        file_menu = tk.Menu(menubar, tearoff=0)
        menubar.add_cascade(label="File", menu=file_menu)
        file_menu.add_command(label="Open CSV Files...", command=self.open_files)
        file_menu.add_command(label="Load GA4 Data (Manual)", command=self.manual_load_ga4_data)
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
        
        # Google Analytics detail view components
        self.ga_detail_frame = None
        self.ga_detail_tree = None
        
        # Define platforms
        platforms = {
            'instagram': '📱 Instagram',
            'linkedin': '💼 LinkedIn', 
            'google_analytics': '📊 Google Analytics',
            'blog': '📝 Blog',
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

        # For Google Analytics, create a container with main data and detail view
        if platform_key == 'google_analytics':
            # Main container with vertical split
            main_container = ttk.Frame(parent_frame)
            main_container.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            
            # Top frame for main data (70% height)
            top_frame = ttk.LabelFrame(main_container, text="Google Analytics Data Summary")
            top_frame.pack(fill=tk.BOTH, expand=True, padx=0, pady=(0, 5))
            
            # Setup main data tree in top frame
            self.setup_data_tree_in_frame(top_frame, platform_key)
            
        else:
            # Standard data frame for other platforms
            data_frame = ttk.LabelFrame(parent_frame, text=f"{platform_key.replace('_', ' ').title()} Data Sample")
            data_frame.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
            self.setup_data_tree_in_frame(data_frame, platform_key)
        
        # Initialize with welcome message
        self.show_platform_welcome_message(platform_key)

    def setup_data_tree_in_frame(self, parent_frame, platform_key):
        """Sets up a data tree within a specific frame."""
        # Data tree
        data_tree = ttk.Treeview(parent_frame, height=15)
        scrollbar_y = ttk.Scrollbar(parent_frame, orient=tk.VERTICAL, command=data_tree.yview)
        
        data_tree.configure(yscrollcommand=scrollbar_y.set)
        
        # Pack components
        data_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar_y.pack(side=tk.RIGHT, fill=tk.Y)
        
        self.platform_data_trees[platform_key] = data_tree
        
        # Add double-click binding for Google Analytics
        if platform_key == 'google_analytics':
            data_tree.bind('<Double-1>', self.on_ga_row_double_click)

    def on_ga_row_double_click(self, event):
        """Handles double-click on Google Analytics data row."""
        self.log_message("🖱️ Double-click detected on GA row")
        
        tree = event.widget
        selection = tree.selection()
        
        self.log_message(f"🔍 Selection: {selection}")
        
        if not selection:
            self.log_message("⚠️ No row selected")
            return
            
        # Get selected item
        item = selection[0]
        values = tree.item(item, 'values')
        
        self.log_message(f"🔍 Selected item values: {values}")
        
        if not values or len(values) == 0:
            self.log_message("⚠️ No values in selected row")
            return
            
        # Extract date from first column
        selected_date = values[0]
        self.log_message(f"🔍 Showing source details for date: {selected_date}")
        
        # Show detail view
        self.show_ga_detail_view(selected_date)

    def show_ga_detail_view(self, selected_date):
        """Shows the detailed source breakdown for the selected date in a popup window."""
        # Get detailed data for this date
        detail_data = self.get_ga_source_details(selected_date)
        
        self.log_message(f"🔍 Detail data received: {detail_data}")
        
        if detail_data:
            # Create popup window
            popup = tk.Toplevel(self.root)
            popup.title(f"Source Details for {selected_date}")
            popup.geometry("600x400")
            popup.resizable(True, True)
            
            # Center the popup on screen
            popup.transient(self.root)
            popup.grab_set()  # Make it modal
            
            # Main frame
            main_frame = ttk.Frame(popup)
            main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
            
            # Title label
            title_label = ttk.Label(main_frame, text=f"Traffic Sources for {selected_date}", 
                                   font=("Arial", 12, "bold"))
            title_label.pack(pady=(0, 10))
            
            # Create treeview for detailed data
            tree_frame = ttk.Frame(main_frame)
            tree_frame.pack(fill=tk.BOTH, expand=True)
            
            # Configure treeview
            popup_tree = ttk.Treeview(tree_frame)
            popup_tree["columns"] = ("Platform", "Users", "Percentage")
            popup_tree["show"] = "headings"
            
            # Configure column headers and widths
            popup_tree.heading("Platform", text="Platform / Source")
            popup_tree.heading("Users", text="Users")
            popup_tree.heading("Percentage", text="Percentage")
            
            popup_tree.column("Platform", width=300, anchor="w")
            popup_tree.column("Users", width=100, anchor="center")
            popup_tree.column("Percentage", width=100, anchor="center")
            
            # Add scrollbar (vertical only)
            v_scrollbar = ttk.Scrollbar(tree_frame, orient=tk.VERTICAL, command=popup_tree.yview)
            popup_tree.configure(yscrollcommand=v_scrollbar.set)
            
            # Pack treeview and scrollbar
            popup_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
            v_scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
            
            # Calculate total users for percentage calculation
            total_users = sum(item['users'] for item in detail_data)
            
            # Populate data
            for item in detail_data:
                users = item['users']
                percentage = (users / total_users * 100) if total_users > 0 else 0
                
                # Use platform name if available, otherwise use source/medium
                display_name = item.get('platform_name', item['source_medium'])
                source_medium = item['source_medium']
                
                popup_tree.insert("", "end", values=(
                    f"{display_name} ({source_medium})" if 'platform_name' in item else source_medium,
                    f"{users:,}",
                    f"{percentage:.1f}%"
                ))
                self.log_message(f"✅ Added popup row: {display_name} - {users} users ({percentage:.1f}%)")
            
            # Summary label
            summary_text = f"Total Users: {total_users:,} | Sources: {len(detail_data)}"
            summary_label = ttk.Label(main_frame, text=summary_text, font=("Arial", 10, "italic"))
            summary_label.pack(pady=(10, 0))
            
            # Button frame
            button_frame = ttk.Frame(main_frame)
            button_frame.pack(fill=tk.X, pady=(10, 0))
            
            # Close button
            close_button = ttk.Button(button_frame, text="Close", command=popup.destroy)
            close_button.pack(side=tk.RIGHT)
            
            # Export button (optional)
            def export_details():
                try:
                    import csv
                    from tkinter import filedialog
                    
                    filename = filedialog.asksaveasfilename(
                        defaultextension=".csv",
                        filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                        title="Export Source Details"
                    )
                    
                    if filename:
                        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
                            writer = csv.writer(csvfile)
                            writer.writerow(["Date", "Platform", "Source/Medium", "Users", "Percentage"])
                            for item in detail_data:
                                users = item['users']
                                percentage = (users / total_users * 100) if total_users > 0 else 0
                                platform_name = item.get('platform_name', 'Unknown')
                                source_medium = item['source_medium']
                                writer.writerow([selected_date, platform_name, source_medium, users, f"{percentage:.1f}%"])
                        
                        self.log_message(f"✅ Exported source details to: {filename}")
                        
                except Exception as e:
                    self.log_message(f"❌ Export error: {e}")
            
            export_button = ttk.Button(button_frame, text="Export CSV", command=export_details)
            export_button.pack(side=tk.RIGHT, padx=(0, 10))
            
            # Center popup on parent window
            popup.update_idletasks()
            x = (popup.winfo_screenwidth() // 2) - (popup.winfo_width() // 2)
            y = (popup.winfo_screenheight() // 2) - (popup.winfo_height() // 2)
            popup.geometry(f"+{x}+{y}")
            
            # Focus on popup
            popup.focus_set()
            
            self.log_message(f"✅ Opened popup window with {len(detail_data)} source details")
            
        else:
            # Show simple message dialog if no data
            from tkinter import messagebox
            messagebox.showinfo("No Data", f"No detailed source data available for {selected_date}")
            self.log_message("⚠️ No data to display - showed info dialog")

    def hide_ga_detail_view(self):
        """Hides the detailed source breakdown view.""" 
        # Note: This method is no longer needed with popup implementation
        # but kept for backward compatibility
        self.log_message("ℹ️ Detail view method called (now using popup)")

    def get_ga_source_details(self, selected_date):
        """Gets detailed source/medium breakdown for a specific date."""
        try:
            self.log_message(f"🔍 Looking for source details for date: {selected_date}")
            
            # Get GA4 data from controller
            ga_data = getattr(self.controller, 'ga_data', None)
            
            self.log_message(f"🔍 Controller ga_data available: {ga_data is not None}")
            
            if ga_data is None or ga_data.empty:
                self.log_message("⚠️ No GA4 data available for source details")
                return []
            
            self.log_message(f"🔍 GA data shape: {ga_data.shape}")
            self.log_message(f"🔍 GA data columns: {list(ga_data.columns)}")
            self.log_message(f"🔍 First few dates in data: {ga_data['Date'].head(3).tolist() if 'Date' in ga_data.columns else 'No Date column'}")
            
            # Convert selected_date to match data format
            try:
                # Parse the selected date (DD/MM/YYYY format)
                selected_date_obj = pd.to_datetime(selected_date, format='%d/%m/%Y')
                self.log_message(f"🔍 Parsed selected date: {selected_date_obj}")
                
                # Filter data for the selected date
                # Check if we have Source/Medium column
                if 'Source/Medium' in ga_data.columns:
                    self.log_message("✅ Found Source/Medium column - using detailed breakdown")
                    
                    # Filter by date
                    if 'Date' in ga_data.columns:
                        # Convert Date column to datetime for comparison
                        ga_data['Date_dt'] = pd.to_datetime(ga_data['Date'], format='%d/%m/%Y')
                        filtered_data = ga_data[ga_data['Date_dt'].dt.date == selected_date_obj.date()]
                        
                        self.log_message(f"🔍 Filtered data shape: {filtered_data.shape}")
                        
                        if not filtered_data.empty:
                            # Group by Source/Medium and sum users
                            source_summary = filtered_data.groupby('Source/Medium')['Users'].sum().reset_index()
                            source_summary = source_summary.sort_values('Users', ascending=False)
                            
                            self.log_message(f"🔍 Source summary shape: {source_summary.shape}")
                            self.log_message(f"🔍 Source summary data: {source_summary.head(3).to_dict('records') if not source_summary.empty else 'Empty'}")
                            
                            # Convert to detail format with specific platform information
                            detail_data = []
                            for _, row in source_summary.iterrows():
                                source_medium = row['Source/Medium']
                                users = int(row['Users'])
                                
                                # Extract platform/website name from source/medium
                                platform_name = self.extract_platform_name(source_medium)
                                
                                detail_data.append({
                                    'source_medium': source_medium,
                                    'platform_name': platform_name,
                                    'users': users
                                })
                            
                            self.log_message(f"✅ Returning {len(detail_data)} detailed source details")
                            return detail_data
                        else:
                            self.log_message(f"⚠️ No data found for date {selected_date}")
                        
                else:
                    # No Source/Medium data available in current view - try to get it from raw GA4 data
                    self.log_message("⚠️ No Source/Medium data in current view - checking raw GA4 data")
                    
                    # Try to get detailed data from the controller's raw GA4 data
                    raw_detail_data = self.get_raw_ga4_details_for_date(selected_date_obj)
                    if raw_detail_data:
                        self.log_message(f"✅ Found {len(raw_detail_data)} detailed sources from raw data")
                        return raw_detail_data
                    
                    # Fallback: create synthetic breakdown from aggregated data
                    self.log_message("🔄 Creating synthetic breakdown from aggregated data")
                    
                    # Get the aggregated data for this date from the main tree
                    tree = self.platform_data_trees.get('google_analytics')
                    if tree:
                        self.log_message("🔍 Searching main tree for aggregated data")
                        
                        for item in tree.get_children():
                            values = tree.item(item, 'values')
                            self.log_message(f"🔍 Checking tree row: {values}")
                            
                            if values and values[0] == selected_date:
                                self.log_message(f"✅ Found matching tree row for {selected_date}")
                                
                                # Extract user counts from the main view
                                total_users = int(values[1].replace(',', '')) if len(values) > 1 else 0
                                organic_search = int(values[2].replace(',', '')) if len(values) > 2 else 0
                                organic_social = int(values[3].replace(',', '')) if len(values) > 3 else 0
                                referral = int(values[4].replace(',', '')) if len(values) > 4 else 0
                                direct = int(values[5].replace(',', '')) if len(values) > 5 else 0
                                
                                self.log_message(f"🔍 Extracted values - Total: {total_users}, Search: {organic_search}, Social: {organic_social}, Referral: {referral}, Direct: {direct}")
                                
                                detail_data = []
                                if organic_search > 0:
                                    detail_data.append({
                                        'source_medium': 'Organic Search', 
                                        'platform_name': 'Search Engines',
                                        'users': organic_search
                                    })
                                if organic_social > 0:
                                    detail_data.append({
                                        'source_medium': 'Organic Social', 
                                        'platform_name': 'Social Media',
                                        'users': organic_social
                                    })
                                if referral > 0:
                                    detail_data.append({
                                        'source_medium': 'Referral', 
                                        'platform_name': 'Referral Sites',
                                        'users': referral
                                    })
                                if direct > 0:
                                    detail_data.append({
                                        'source_medium': 'Direct', 
                                        'platform_name': 'Direct Traffic',
                                        'users': direct
                                    })
                                
                                self.log_message(f"✅ Generated {len(detail_data)} aggregated source details")
                                return sorted(detail_data, key=lambda x: x['users'], reverse=True)
                        
                        self.log_message(f"⚠️ No matching tree row found for date {selected_date}")
                    else:
                        self.log_message("❌ No Google Analytics tree found")
                                
            except Exception as e:
                self.log_message(f"❌ Error parsing selected date: {e}")
                
        except Exception as e:
            self.log_message(f"❌ Error getting source details: {e}")
            import traceback
            self.log_message(f"🔍 Traceback: {traceback.format_exc()}")
            
        self.log_message("⚠️ Returning empty detail data")
        return []

    def extract_platform_name(self, source_medium, source=None, medium=None):
        """Extracts a user-friendly platform name from source/medium data."""
        # Use individual source/medium if provided, otherwise parse combined string
        if source and medium:
            source_str = str(source).lower()
            medium_str = str(medium).lower()
            combined = f"{source_str} / {medium_str}"
        else:
            source_str = str(source_medium).lower() if source_medium else ""
            medium_str = ""
            combined = source_str
        
        # Map common platforms and sources to user-friendly names
        platform_mappings = {
            # Social Media Platforms
            'facebook.com': 'Facebook',
            'facebook': 'Facebook',
            'fb.com': 'Facebook',
            'instagram.com': 'Instagram',
            'instagram': 'Instagram',
            'twitter.com': 'Twitter/X',
            'x.com': 'Twitter/X',
            'twitter': 'Twitter/X',
            'linkedin.com': 'LinkedIn',
            'linkedin': 'LinkedIn',
            'youtube.com': 'YouTube',
            'youtube': 'YouTube',
            'tiktok.com': 'TikTok',
            'tiktok': 'TikTok',
            'pinterest.com': 'Pinterest',
            'pinterest': 'Pinterest',
            'snapchat.com': 'Snapchat',
            'snapchat': 'Snapchat',
            
            # Search Engines
            'google.com': 'Google',
            'google': 'Google',
            'bing.com': 'Bing',
            'bing': 'Bing',
            'yahoo.com': 'Yahoo',
            'yahoo': 'Yahoo',
            'duckduckgo.com': 'DuckDuckGo',
            'duckduckgo': 'DuckDuckGo',
            
            # Other Common Referrers
            'reddit.com': 'Reddit',
            'reddit': 'Reddit',
            'medium.com': 'Medium',
            'medium': 'Medium',
            'wikipedia.org': 'Wikipedia',
            'wikipedia': 'Wikipedia',
            'github.com': 'GitHub',
            'github': 'GitHub',
            
            # Generic Categories
            'direct': 'Direct Traffic',
            '(direct)': 'Direct Traffic',
            'organic search': 'Organic Search',
            'organic social': 'Social Media',
            'referral': 'Referral Traffic',
            'email': 'Email Marketing',
            'cpc': 'Paid Search',
            'display': 'Display Advertising'
        }
        
        # Check source first for exact matches
        if source:
            for key, friendly_name in platform_mappings.items():
                if key in source_str:
                    return friendly_name
        
        # Check combined string for exact matches
        for key, friendly_name in platform_mappings.items():
            if key in combined:
                return friendly_name
        
        # If no exact match, try to extract domain name from source
        if source and '.' in source_str:
            # Clean up common domain suffixes
            if source_str.endswith('.com'):
                return source_str.replace('.com', '').title()
            elif source_str.endswith('.org'):
                return source_str.replace('.org', '').title()
            elif source_str.endswith('.net'):
                return source_str.replace('.net', '').title()
            else:
                return source_str.title()
        
        # If source/medium format, try to extract from first part
        if '/' in combined:
            parts = combined.split('/')
            if len(parts) >= 2:
                source_part = parts[0].strip()
                # Clean up common domain suffixes
                if source_part.endswith('.com'):
                    return source_part.replace('.com', '').title()
                elif source_part.endswith('.org'):
                    return source_part.replace('.org', '').title()
                elif source_part.endswith('.net'):
                    return source_part.replace('.net', '').title()
                else:
                    return source_part.title()
        
        # Fallback: return the original source/medium or source
        return source if source else source_medium

    def get_raw_ga4_details_for_date(self, selected_date_obj):
        """Attempts to get detailed Source/Medium data for a specific date from GA4 API with platform extraction."""
        try:
            # Format target date for matching
            target_date = selected_date_obj.strftime('%d/%m/%Y')
            self.log_message(f"🔍 Attempting to get detailed data for date: {target_date}")
            
            # Try to get data from GA handler's source/medium data
            if hasattr(self.controller, 'ga_handler') and self.controller.ga_handler:
                source_medium_data = self.controller.ga_handler.get_source_medium_for_date(target_date)
                
                if source_medium_data is not None and not source_medium_data.empty:
                    self.log_message(f"✅ Found {len(source_medium_data)} detailed source/medium records for {target_date}")
                    
                    # Convert to detail format with platform extraction
                    detail_data = []
                    for _, row in source_medium_data.iterrows():
                        source = str(row.get('Source', ''))
                        medium = str(row.get('Medium', ''))
                        users = int(row.get('Users', 0))
                        channel = str(row.get('Channel', ''))
                        
                        # Create source/medium combination
                        if source and medium:
                            source_medium = f"{source} / {medium}"
                        elif source:
                            source_medium = source
                        else:
                            source_medium = channel or 'Unknown'
                        
                        # Extract platform name
                        platform_name = self.extract_platform_name(source_medium, source, medium)
                        
                        detail_data.append({
                            'source_medium': source_medium,
                            'platform_name': platform_name,
                            'users': users,
                            'source': source,
                            'medium': medium,
                            'channel': channel
                        })
                    
                    # Sort by users descending
                    detail_data.sort(key=lambda x: x['users'], reverse=True)
                    
                    self.log_message(f"✅ Extracted {len(detail_data)} detailed sources with platform names")
                    return detail_data
                else:
                    self.log_message(f"⚠️ No source/medium data found for {target_date}")
            
            # Fallback to old method if new data not available
            self.log_message("🔄 Falling back to raw data method...")
            
            # Try to access the GA4 API client from the controller
            if hasattr(self.controller, 'ga_client') and self.controller.ga_client:
                self.log_message("🔍 Attempting to get detailed data from GA4 API client")
                
                # Get the raw data from the controller
                raw_ga_data = getattr(self.controller, 'raw_ga_data', None)
                if raw_ga_data is not None and not raw_ga_data.empty:
                    self.log_message(f"🔍 Found raw GA data with shape: {raw_ga_data.shape}")
                    
                    # Filter by date
                    if 'Date' in raw_ga_data.columns:
                        # Convert dates for comparison
                        raw_ga_data['Date_dt'] = pd.to_datetime(raw_ga_data['Date'])
                        filtered_data = raw_ga_data[raw_ga_data['Date_dt'].dt.date == selected_date_obj.date()]
                        
                        if not filtered_data.empty and 'Source_Medium' in filtered_data.columns:
                            self.log_message(f"🔍 Found {len(filtered_data)} raw records for date")
                            
                            # Group by Source/Medium and sum users
                            source_summary = filtered_data.groupby('Source_Medium')['Users'].sum().reset_index()
                            source_summary = source_summary.sort_values('Users', ascending=False)
                            
                            # Convert to detail format with platform extraction
                            detail_data = []
                            for _, row in source_summary.iterrows():
                                source_medium = row['Source_Medium']
                                users = int(row['Users'])
                                platform_name = self.extract_platform_name(source_medium)
                                
                                detail_data.append({
                                    'source_medium': source_medium,
                                    'platform_name': platform_name,
                                    'users': users
                                })
                            
                            self.log_message(f"✅ Extracted {len(detail_data)} detailed sources from raw data")
                            return detail_data
                        else:
                            self.log_message("⚠️ No matching raw data found for the selected date")
                    else:
                        self.log_message("⚠️ No Date column in raw data")
                else:
                    self.log_message("⚠️ No raw GA data available")
            else:
                self.log_message("⚠️ No GA4 API client available")
                
        except Exception as e:
            self.log_message(f"❌ Error getting raw GA4 details: {e}")
            
        return None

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
            'blog': '📝 Blog',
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
            
            # Bind tab selection event to generate visualizations
            sub_notebook.bind("<<NotebookTabChanged>>", lambda event, platform=platform_key: self.on_viz_tab_changed(event, platform))
            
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
                
                # Special handling for Google Analytics correlations - make it scrollable
                if platform_key == 'google_analytics' and viz_key == 'correlations':
                    # Create scrollable canvas container
                    canvas_container = tk.Canvas(viz_frame, highlightthickness=0)
                    scrollbar_v = ttk.Scrollbar(viz_frame, orient=tk.VERTICAL, command=canvas_container.yview)
                    scrollable_frame = ttk.Frame(canvas_container)
                    
                    scrollable_frame.bind(
                        "<Configure>",
                        lambda e: canvas_container.configure(scrollregion=canvas_container.bbox("all"))
                    )
                    
                    canvas_container.create_window((0, 0), window=scrollable_frame, anchor="nw")
                    canvas_container.configure(yscrollcommand=scrollbar_v.set)
                    
                    canvas_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
                    scrollbar_v.pack(side=tk.RIGHT, fill=tk.Y)
                    
                    # Create figure with larger height for 4x1 correlations + 4 pie charts layout
                    fig = Figure(figsize=(12, 32), dpi=100)
                    canvas = FigureCanvasTkAgg(fig, scrollable_frame)
                    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
                    
                    # Enhanced mousewheel support for trackpad/mousepad compatibility
                    scroll_handler = self.create_enhanced_scroll_handler(canvas_container)
                    
                    # Store reference to the scroll function for this specific GA correlations tab
                    self._ga_correlations_scroll_handler = scroll_handler
                    self._ga_correlations_canvas_container = canvas_container
                    
                    # Enhanced binding for trackpad support - multiple event types
                    widgets_to_bind = [canvas_container, viz_frame, scrollable_frame, canvas.get_tk_widget()]
                    self.bind_enhanced_scroll(widgets_to_bind, scroll_handler)
                    
                    # Set up focus tracking for global scroll activation
                    def on_enter(event):
                        self.activate_global_scroll('correlations')
                    def on_leave(event):
                        pass  # Keep global scroll active
                        
                    viz_frame.bind('<Enter>', on_enter)
                    viz_frame.bind('<FocusIn>', on_enter)
                
                # Special handling for Google Analytics trends - make it scrollable
                elif platform_key == 'google_analytics' and viz_key == 'trends':
                    # Create scrollable canvas container
                    canvas_container = tk.Canvas(viz_frame, highlightthickness=0)
                    scrollbar_v = ttk.Scrollbar(viz_frame, orient=tk.VERTICAL, command=canvas_container.yview)
                    scrollable_frame = ttk.Frame(canvas_container)
                    
                    scrollable_frame.bind(
                        "<Configure>",
                        lambda e: canvas_container.configure(scrollregion=canvas_container.bbox("all"))
                    )
                    
                    canvas_container.create_window((0, 0), window=scrollable_frame, anchor="nw")
                    canvas_container.configure(yscrollcommand=scrollbar_v.set)
                    
                    canvas_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
                    scrollbar_v.pack(side=tk.RIGHT, fill=tk.Y)
                    
                    # Create figure with adequate height for trend charts
                    fig = Figure(figsize=(12, 15), dpi=100)
                    canvas = FigureCanvasTkAgg(fig, scrollable_frame)
                    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
                    
                    # Enhanced scroll events for trackpad/mousepad compatibility
                    scroll_handler = self.create_enhanced_scroll_handler(canvas_container)
                    
                    # Store reference to the scroll function for this specific GA trends tab
                    self._ga_trends_scroll_handler = scroll_handler
                    self._ga_trends_canvas_container = canvas_container
                    
                    # Enhanced binding for trackpad support - multiple event types
                    widgets_to_bind = [canvas_container, viz_frame, scrollable_frame, canvas.get_tk_widget()]
                    self.bind_enhanced_scroll(widgets_to_bind, scroll_handler)
                    
                    # Set up focus tracking for global scroll activation
                    def on_enter_trends(event):
                        self.activate_global_scroll('trends')
                    def on_leave_trends(event):
                        pass  # Keep global scroll active
                        
                    viz_frame.bind('<Enter>', on_enter_trends)
                    viz_frame.bind('<FocusIn>', on_enter_trends)
                    
                # Special handling for all other Google Analytics sections - make them scrollable too
                elif platform_key == 'google_analytics':
                    # Create scrollable canvas container for all GA visualizations
                    canvas_container = tk.Canvas(viz_frame, highlightthickness=0)
                    scrollbar_v = ttk.Scrollbar(viz_frame, orient=tk.VERTICAL, command=canvas_container.yview)
                    scrollable_frame = ttk.Frame(canvas_container)
                    
                    scrollable_frame.bind(
                        "<Configure>",
                        lambda e: canvas_container.configure(scrollregion=canvas_container.bbox("all"))
                    )
                    
                    canvas_container.create_window((0, 0), window=scrollable_frame, anchor="nw")
                    canvas_container.configure(yscrollcommand=scrollbar_v.set)
                    
                    canvas_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
                    scrollbar_v.pack(side=tk.RIGHT, fill=tk.Y)
                    
                    # Create figure with appropriate size for GA visualizations
                    fig = Figure(figsize=(12, 12), dpi=100)
                    canvas = FigureCanvasTkAgg(fig, scrollable_frame)
                    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
                    
                    # Enhanced scroll events for trackpad/mousepad compatibility
                    scroll_handler = self.create_enhanced_scroll_handler(canvas_container)
                    
                    # Enhanced binding for trackpad support - multiple event types
                    widgets_to_bind = [canvas_container, viz_frame, scrollable_frame, canvas.get_tk_widget()]
                    self.bind_enhanced_scroll(widgets_to_bind, scroll_handler)
                
                # Special handling for Blog visualizations - optimized scrolling
                elif platform_key == 'blog':
                    # Create scrollable canvas container for Blog with enhanced scroll management
                    canvas_container = tk.Canvas(viz_frame, highlightthickness=0, bg='white')
                    scrollbar_v = ttk.Scrollbar(viz_frame, orient=tk.VERTICAL, command=canvas_container.yview)
                    scrollable_frame = ttk.Frame(canvas_container)
                    
                    # Enhanced configure event for better scroll region management
                    def update_scroll_region(event=None):
                        # Update scroll region when content changes
                        canvas_container.configure(scrollregion=canvas_container.bbox("all"))
                        # Force scrollbar update
                        canvas_container.update_idletasks()
                    
                    scrollable_frame.bind("<Configure>", update_scroll_region)
                    
                    # Create window and configure scrolling
                    window_id = canvas_container.create_window((0, 0), window=scrollable_frame, anchor="nw")
                    canvas_container.configure(yscrollcommand=scrollbar_v.set)
                    
                    # Pack with proper layout
                    canvas_container.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=5, pady=5)
                    scrollbar_v.pack(side=tk.RIGHT, fill=tk.Y)
                    
                    # Create larger figure for better readability
                    fig = Figure(figsize=(12, 24), dpi=100, facecolor='white')
                    canvas = FigureCanvasTkAgg(fig, scrollable_frame)
                    canvas_widget = canvas.get_tk_widget()
                    canvas_widget.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
                    
                    # Enhanced scroll handler specifically for Blog with better limits
                    def blog_scroll_handler(event):
                        try:
                            # Get current scroll position
                            scroll_top, scroll_bottom = canvas_container.yview()
                            
                            # Determine scroll direction
                            delta = 0
                            if hasattr(event, 'delta') and event.delta != 0:
                                if abs(event.delta) < 120:
                                    delta = -1 if event.delta > 0 else 1
                                else:
                                    delta = int(-1 * (event.delta / 120))
                            elif hasattr(event, 'num'):
                                delta = -1 if event.num == 4 else (1 if event.num == 5 else 0)
                            
                            # Apply strict scroll limits
                            if delta != 0:
                                if delta < 0 and scroll_top <= 0.001:  # Top limit with small tolerance
                                    return "break"
                                elif delta > 0 and scroll_bottom >= 0.999:  # Bottom limit with small tolerance
                                    return "break"
                                else:
                                    # Scroll with smaller increments for smoother experience
                                    canvas_container.yview_scroll(delta, "units")
                                    # Force scrollbar update
                                    scrollbar_v.set(*canvas_container.yview())
                                    return "break"
                        except Exception as e:
                            self.log_message(f"⚠️ Blog scroll error: {e}")
                            pass
                        return "break"
                    
                    # Store references for Blog
                    self._blog_scroll_handler = blog_scroll_handler
                    self._blog_canvas_container = canvas_container
                    self._blog_scrollbar = scrollbar_v
                    
                    # Bind enhanced scroll events to all relevant widgets
                    widgets_to_bind = [canvas_container, viz_frame, scrollable_frame, canvas_widget]
                    self.bind_enhanced_scroll(widgets_to_bind, blog_scroll_handler)
                    
                    # Additional setup for scroll region updates after content is added
                    def delayed_scroll_update():
                        try:
                            update_scroll_region()
                            # Ensure scroll starts at top
                            canvas_container.yview_moveto(0.0)
                        except Exception as e:
                            pass
                    
                    # Schedule scroll region update after figure is populated
                    self.root.after(500, delayed_scroll_update)
                    
                    # Set up focus tracking for global scroll activation
                    def on_enter_blog(event):
                        self.activate_global_scroll('blog')
                    def on_leave_blog(event):
                        pass  # Keep global scroll active
                        
                    viz_frame.bind('<Enter>', on_enter_blog)
                    viz_frame.bind('<FocusIn>', on_enter_blog)
                    
                else:
                    # Standard canvas for other visualizations
                    fig = Figure(figsize=(10, 6), dpi=100)
                    canvas = FigureCanvasTkAgg(fig, viz_frame)
                    canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
                
                # Store figure and canvas
                self.viz_figures[platform_key][viz_key] = fig
                self.viz_canvases[platform_key][viz_key] = canvas
        
        # For backward compatibility, create shortcuts to main figures
        self.setup_legacy_references()

    def on_viz_tab_changed(self, event, platform_key):
        """Handle visualization tab change events to generate appropriate charts."""
        try:
            # First, clear any global scroll bindings
            self.clear_global_scroll_bindings()
            
            # Get the selected tab
            notebook = event.widget
            selected_tab_index = notebook.index(notebook.select())
            
            # Map tab index to visualization type
            viz_types = ['correlations', 'trends', 'performance', 'dashboard']
            if selected_tab_index < len(viz_types):
                viz_type = viz_types[selected_tab_index]
                
                self.log_message(f"🎨 Generating {viz_type} for {platform_key}")
                
                # Enable global scrolling for Google Analytics scrollable sections
                if platform_key == 'google_analytics':
                    if viz_type == 'correlations':
                        # Schedule activation after a short delay to ensure handlers are ready
                        self.root.after(200, lambda: self.activate_global_scroll('correlations'))
                    elif viz_type == 'trends':
                        # Schedule activation after a short delay to ensure handlers are ready
                        self.root.after(200, lambda: self.activate_global_scroll('trends'))
                
                # Enable global scrolling for Blog sections (all tabs are scrollable now)
                elif platform_key == 'blog':
                    # Schedule activation after a short delay to ensure handlers are ready
                    self.root.after(200, lambda: self.activate_global_scroll('blog'))
                
                # Generate the appropriate visualization
                if viz_type == 'correlations':
                    if platform_key == 'google_analytics':
                        # Get the data for Google Analytics
                        data = self.controller.ga_data if hasattr(self.controller, 'ga_data') else None
                        self.generate_platform_correlations(platform_key, data)
                    elif platform_key == 'instagram':
                        data = self.controller.instagram_data if hasattr(self.controller, 'instagram_data') else None
                        self.generate_platform_correlations(platform_key, data)
                    elif platform_key == 'linkedin':
                        data = self.controller.linkedin_data if hasattr(self.controller, 'linkedin_data') else None
                        self.generate_platform_correlations(platform_key, data)
                    elif platform_key == 'blog':
                        data = self.controller.blog_data if hasattr(self.controller, 'blog_data') else None
                        # Get the specific figure and canvas for Blog correlations
                        fig = self.viz_figures['blog']['correlations']
                        canvas = self.viz_canvases['blog']['correlations']
                        fig.clear()
                        self.generate_blog_correlations(fig, data)
                        canvas.draw()
                    elif platform_key == 'cross_platform':
                        joined_data = self.controller.get_joined_data() if hasattr(self.controller, 'get_joined_data') else None
                        self.generate_platform_correlations(platform_key, joined_data)
                        
                elif viz_type == 'trends':
                    # Special handling for Blog trends
                    if platform_key == 'blog':
                        data = self.controller.blog_data if hasattr(self.controller, 'blog_data') else None
                        # Get the specific figure and canvas for Blog trends
                        fig = self.viz_figures['blog']['trends']
                        canvas = self.viz_canvases['blog']['trends']
                        fig.clear()
                        self.generate_blog_trends(fig, data)
                        canvas.draw()
                    else:
                        self.generate_platform_trends(platform_key, self.get_platform_data(platform_key))
                elif viz_type == 'performance':
                    self.generate_platform_performance(platform_key, self.get_platform_data(platform_key))
                    # Update scroll region for Blog performance section
                    if platform_key == 'blog':
                        self.update_blog_scroll_region()
                elif viz_type == 'dashboard':
                    self.generate_platform_dashboard(platform_key, self.get_platform_data(platform_key))
                    # Update scroll region for Blog dashboard section
                    if platform_key == 'blog':
                        self.update_blog_scroll_region()
                    
        except Exception as e:
            self.log_message(f"❌ Error generating visualization for {platform_key}: {e}")

    def clear_global_scroll_bindings(self):
        """Clear all global scroll bindings to prevent conflicts."""
        try:
            # Unbind all global mousewheel events with multiple strategies
            self.root.unbind_all("<MouseWheel>")
            self.root.unbind("<MouseWheel>")
            
            # Also unbind from main notebook if it exists
            if hasattr(self, 'notebook'):
                try:
                    self.notebook.unbind("<MouseWheel>")
                except:
                    pass
                    
            self.log_message("🖱️ Cleared global scroll bindings (multi-unbind)")
        except Exception as e:
            self.log_message(f"⚠️ Error clearing scroll bindings: {e}")

    def activate_global_scroll(self, viz_type):
        """Activate global scroll for specific visualization type."""
        try:
            # Clear existing bindings first
            self.clear_global_scroll_bindings()
            
            # Activate appropriate scroll handler
            if viz_type == 'correlations' and hasattr(self, '_ga_correlations_scroll_handler'):
                # Use multiple binding strategies for maximum compatibility
                self.root.bind_all("<MouseWheel>", self._ga_correlations_scroll_handler)
                self.root.bind("<MouseWheel>", self._ga_correlations_scroll_handler)
                
                # Also bind to the main notebook if it exists
                if hasattr(self, 'notebook'):
                    self.notebook.bind("<MouseWheel>", self._ga_correlations_scroll_handler)
                
                # Force focus to enable scroll
                self.root.focus_force()
                self.log_message("🖱️ Activated global scroll for GA correlations (multi-bind)")
                
            elif viz_type == 'trends' and hasattr(self, '_ga_trends_scroll_handler'):
                # Use multiple binding strategies for maximum compatibility
                self.root.bind_all("<MouseWheel>", self._ga_trends_scroll_handler)
                self.root.bind("<MouseWheel>", self._ga_trends_scroll_handler)
                
                # Also bind to the main notebook if it exists
                if hasattr(self, 'notebook'):
                    self.notebook.bind("<MouseWheel>", self._ga_trends_scroll_handler)
                
                # Force focus to enable scroll
                self.root.focus_force()
                self.log_message("🖱️ Activated global scroll for GA trends (multi-bind)")
                
            elif viz_type == 'blog' and hasattr(self, '_blog_scroll_handler'):
                # Use multiple binding strategies for Blog scroll compatibility
                self.root.bind_all("<MouseWheel>", self._blog_scroll_handler)
                self.root.bind("<MouseWheel>", self._blog_scroll_handler)
                
                # Also bind to the main notebook if it exists
                if hasattr(self, 'notebook'):
                    self.notebook.bind("<MouseWheel>", self._blog_scroll_handler)
                
                # Force focus to enable scroll
                self.root.focus_force()
                self.log_message("🖱️ Activated global scroll for Blog (multi-bind)")
        except Exception as e:
            self.log_message(f"⚠️ Error activating global scroll: {e}")

    def get_platform_data(self, platform_key):
        """Get data for a specific platform."""
        if platform_key == 'google_analytics':
            return self.controller.ga_data if hasattr(self.controller, 'ga_data') else None
        elif platform_key == 'instagram':
            return self.controller.instagram_data if hasattr(self.controller, 'instagram_data') else None
        elif platform_key == 'linkedin':
            return self.controller.linkedin_data if hasattr(self.controller, 'linkedin_data') else None
        elif platform_key == 'blog':
            return self.controller.blog_data if hasattr(self.controller, 'blog_data') else None
        elif platform_key == 'cross_platform':
            return self.controller.get_joined_data() if hasattr(self.controller, 'get_joined_data') else None
        return None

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
        platforms = ['instagram', 'linkedin', 'google_analytics', 'blog', 'cross_platform']
        viz_types = ['correlations', 'trends', 'performance', 'dashboard']
        
        messages = {
            'correlations': ('📊 Correlation Analysis\n\n🔄 To get started:\n1. Click "Load GA4 Data" for live data\n2. Or use "Open CSV Files" for manual files\n\nCorrelation plots will appear automatically!', 'lightblue'),
            'trends': ('📈 Trend Analysis\n\n🚀 Auto-loading disabled as requested!\n\nUse the buttons above to load your data:\n• Load GA4 Data (recommended)\n• Open CSV Files (manual)', 'lightgreen'),
            'performance': ('🎯 Performance Metrics\n\n✨ Ready to analyze your data!\n\nClick "Load GA4 Data" to get started\nwith your configured GA4 property.', 'lightyellow'),
            'dashboard': ('🖥️ Complete Dashboard\n\n🚫 Auto-loading disabled\n\n✅ Use "Load GA4 Data" button\nfor your GA4 property data', 'lightcoral')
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
            if self.controller.load_instagram_data(self.ig_path_var.get()):
                self.current_files['instagram'] = self.ig_path_var.get()
                files_loaded += 1
                self.log_message(f"✅ Instagram CSV loaded: {self.ig_path_var.get()}")
            else:
                self.log_message(f"❌ Failed to load Instagram CSV: {self.ig_path_var.get()}", "ERROR")
            
        # Load LinkedIn  
        if self.li_path_var.get():
            if self.controller.load_linkedin_data(self.li_path_var.get()):
                self.current_files['linkedin'] = self.li_path_var.get()
                files_loaded += 1
                self.log_message(f"✅ LinkedIn CSV loaded: {self.li_path_var.get()}")
            else:
                self.log_message(f"❌ Failed to load LinkedIn CSV: {self.li_path_var.get()}", "ERROR")
            
        # Load Google Analytics
        if self.ga_path_var.get():
            if self.controller.load_ga_data(self.ga_path_var.get()):
                self.current_files['google_analytics'] = self.ga_path_var.get()
                files_loaded += 1
                self.log_message(f"✅ Google Analytics CSV loaded: {self.ga_path_var.get()}")
            else:
                self.log_message(f"❌ Failed to load Google Analytics CSV: {self.ga_path_var.get()}", "ERROR")

        if files_loaded > 0:
            self.btn_analyze.config(state=tk.NORMAL)
            self.status_label.config(text=f"Loaded {files_loaded} file(s)")
            self.update_preview()
            self.update_status()
            self.check_data_availability()  # Check data availability after loading files
            self.log_message(f"✅ Successfully loaded {files_loaded} CSV file(s) - Data Preview updated!")
        else:
            messagebox.showwarning("No Files", "Please select at least one CSV file.")
            
        dialog.destroy()

    def update_preview(self):
        """Updates the data preview area with platform-organized data."""
        try:
            # Get current data from controller
            current_data = self.controller.get_all_data()
            
            # Debug logging
            for platform, data in current_data.items():
                if data is not None:
                    self.log_message(f"🔍 Preview update: {platform} has {len(data)} rows")
                else:
                    self.log_message(f"🔍 Preview update: {platform} has no data")
            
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
                    available_platforms.append(f"{platform_name} ({len(data)} rows)")
            
            if available_platforms:
                self.preview_label.config(text=f"Data Preview: {', '.join(available_platforms)} loaded")
                self.log_message(f"✅ Data Preview updated: {', '.join(available_platforms)}")
            else:
                self.preview_label.config(text="Data Preview: No data loaded")
                self.log_message("⚠️ Data Preview: No data available")
                        
        except Exception as e:
            self.log_message(f"❌ Error updating preview: {str(e)}", "ERROR")
            import traceback
            self.log_message(f"🔍 Traceback: {traceback.format_exc()}", "ERROR")

    def update_platform_preview(self, platform_key, data):
        """Updates preview for a specific platform."""
        try:
            self.log_message(f"🔍 DEBUG: update_platform_preview called with platform_key='{platform_key}'")
            self.log_message(f"🔍 DEBUG: Data type: {type(data)}, shape: {data.shape if hasattr(data, 'shape') else 'N/A'}")
            
            if platform_key not in self.platform_data_trees or platform_key not in self.platform_status_texts:
                self.log_message(f"🔍 DEBUG: platform_key '{platform_key}' not found in trees or status texts")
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
        """Updates Google Analytics preview with custom metrics by day from API or CSV."""
        try:
            # Auto-check if GA4 API data is available
            api_data_available = (hasattr(self.controller.ga_handler, 'ga4_client') and 
                                self.controller.ga_handler.ga4_client is not None)
            
            self.log_message(f"🔍 GA4 API available: {api_data_available}")
            
            # Always try to load fresh API data for preview with source/medium breakdown
            if api_data_available:
                self.log_message("🔄 Loading fresh GA4 API data for preview with source breakdown...")
                try:
                    from ..config import get_config
                    config = get_config()
                    property_id = str(config.get('api.google_analytics.property_id'))
                    
                    # Load complete historical data for preview (all available data)
                    end_date = datetime.now()
                    start_date = datetime(2020, 1, 1)  # Complete historical data
                    
                    # Debug: log exact date range being requested
                    start_str = start_date.strftime('%Y-%m-%d')
                    end_str = end_date.strftime('%Y-%m-%d')
                    self.log_message(f"🔍 Requesting GA4 data range: {start_str} to {end_str}")
                    self.log_message(f"🔍 Today's date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                    
                    api_data = self.controller.ga_handler.load_from_ga4_api(
                        start_str,
                        end_str,
                        property_id
                    )
                    
                    if api_data is not None and not api_data.empty:
                        # Use fresh API data instead of existing data for source breakdown
                        data = api_data
                        self.log_message(f"✅ Fresh GA4 API data loaded for preview: {len(data)} rows")
                        status_text.config(text=f"✅ Google Analytics API: {len(data)} righe (dati completi con source)")
                    else:
                        self.log_message("⚠️ No API data returned, using existing data")
                except Exception as e:
                    self.log_message(f"❌ Error loading API data for preview: {e}")
                    
            if data is None or data.empty:
                # No API and no data - show informative message about source data
                self.log_message("⚠️ No GA4 API and no data available for source breakdown")
                tree["columns"] = ["Message"]
                tree["show"] = "headings"
                tree.heading("Message", text="📊 Google Analytics")
                
                if not api_data_available:
                    tree.insert("", "end", values=("GA4 API non configurata - Source breakdown non disponibile"))
                    status_text.config(text="⚠️ Google Analytics: GA4 API necessaria per source breakdown")
                else:
                    tree.insert("", "", values=("Nessun dato disponibile dall'API GA4"))
                    status_text.config(text="⚠️ Google Analytics: Nessun dato API disponibile")
                return
            
            # Debug: log the incoming data structure for date analysis
            self.log_message(f"🔍 GA Preview data analysis:")
            self.log_message(f"  - Data type: {type(data)}")
            self.log_message(f"  - Data shape: {data.shape if hasattr(data, 'shape') else 'No shape'}")
            self.log_message(f"  - Columns: {list(data.columns) if hasattr(data, 'columns') else 'No columns'}")
            if hasattr(data, 'head') and len(data) > 0:
                self.log_message(f"  - First 10 rows with DETAILED date analysis:")
                for idx, row in data.head(10).iterrows():
                    date_val = row.get('Date', 'N/A')
                    self.log_message(f"    Row {idx}: Date='{date_val}' (type: {type(date_val)})")
                    if hasattr(date_val, 'strftime'):
                        self.log_message(f"      -> As timestamp: {date_val.strftime('%Y-%m-%d %H:%M:%S')}")
                    
                # Also check unique dates in the dataset
                if 'Date' in data.columns:
                    unique_dates = data['Date'].unique()[:5]  # First 5 unique dates
                    self.log_message(f"  - First 5 unique dates in dataset:")
                    for i, d in enumerate(unique_dates):
                        self.log_message(f"    Date {i}: '{d}' (type: {type(d)})")
            
            # Clear previous data in tree
            tree.delete(*tree.get_children())
            
            # Debug: Show available columns
            available_columns = list(data.columns) if data is not None else []
            self.log_message(f"🔍 DEBUG: update_google_analytics_preview called")
            self.log_message(f"🔍 DEBUG: Data shape: {data.shape if data is not None else 'None'}")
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
                col_lower = col.lower()
                if any(keyword in col_lower for keyword in ['source_medium', 'source', 'medium', 'sorgente', 'fonte']) or col == 'Source_Medium':
                    source_medium_col = col
                    break
            
            # Check if data already has transformed channel columns (from GA4 API)
            has_transformed_channels = all(col in available_columns for col in ['Organic_Search', 'Organic_Social', 'Direct', 'Referral'])
            
            # Process data by date if basic required columns are found
            if date_col and users_col:
                self.log_message(f"Using columns: Date={date_col}, Users={users_col}, Source_Medium={source_medium_col or 'Not available'}")
                self.log_message(f"🔍 Has transformed channels: {has_transformed_channels}")
                
                # Remove unwanted columns from processing
                excluded_cols = [col for col in available_columns if any(excl in col.lower() for excl in ['session_duration', 'conversions', 'sessions', 'bounce_rate', 'page_views'])]
                if excluded_cols:
                    self.log_message(f"Colonne escluse come richieste: {excluded_cols}")
                
                if has_transformed_channels:
                    # USE TRANSFORMED CHANNELS DIRECTLY (GA4 API data)
                    self.log_message("✅ Using pre-transformed GA4 channel data")
                    
                    # Group by date only since channels are already in separate columns
                    daily_data = data.groupby([date_col]).agg({
                        'Organic_Search': 'sum',
                        'Organic_Social': 'sum', 
                        'Direct': 'sum',
                        'Referral': 'sum'
                    }).reset_index()
                    
                    # Calculate totals
                    daily_data['Total_Users'] = (
                        daily_data['Organic_Search'] + 
                        daily_data['Organic_Social'] + 
                        daily_data['Direct'] + 
                        daily_data['Referral']
                    )
                    
                    # Process each row directly
                    for _, row in daily_data.iterrows():
                        date = row[date_col]
                        total_users = int(row['Total_Users'])
                        organic_search_users = int(row['Organic_Search'])
                        organic_social_users = int(row['Organic_Social'])
                        direct_users = int(row['Direct'])
                        referral_users = int(row['Referral'])
                        
                        # Debug logging for social data
                        if organic_social_users > 0:
                            self.log_message(f"🔍 Found Organic Social data: {organic_social_users} users on {date}")
                        
                        # Format date for display
                        try:
                            if isinstance(date, str):
                                if '/' in date and len(date.split('/')) == 3:
                                    formatted_date = pd.to_datetime(date, format='%d/%m/%Y').strftime('%d/%m/%Y')
                                else:
                                    formatted_date = pd.to_datetime(date).strftime('%d/%m/%Y')
                            else:
                                formatted_date = date.strftime('%d/%m/%Y')
                        except Exception as e:
                            formatted_date = str(date)
                            self.log_message(f"❌ Date formatting error: {e}")
                        
                        # Insert row with pre-calculated metrics
                        tree.insert("", "end", values=(
                            formatted_date,
                            f"{total_users:,}",
                            f"{organic_search_users:,}",
                            f"{organic_social_users:,}",
                            f"{referral_users:,}",
                            f"{direct_users:,}"
                        ))
                        
                elif source_medium_col:
                    # FALLBACK: USE SOURCE/MEDIUM PARSING (legacy CSV data)
                    self.log_message("🔄 Using Source/Medium parsing for channel breakdown")
                    
                    # Group by date and source_medium, then sum users
                    daily_data = data.groupby([date_col, source_medium_col])[users_col].sum().reset_index()
                    
                    # Debug: Show unique source/medium values found
                    unique_sources = daily_data[source_medium_col].unique()
                    self.log_message(f"📊 Source/Medium values found: {list(unique_sources)}")
                    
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
                            
                            # DEBUG: Log each source/medium value being processed
                            self.log_message(f"🔍 Processing: '{source_medium_lower}' with {users} users")
                            
                            # Updated logic to match GA4 channel names and traditional source/medium patterns
                            # IMPORTANT: Check organic social FIRST to prevent 'organic' keyword from catching it
                            if any(keyword in source_medium_lower for keyword in [
                                'organic social',  # GA4 channel name  
                                'facebook / organic', 'twitter / organic', 'linkedin / organic', 
                                'instagram / organic', 'social'
                            ]):
                                organic_social_users += users
                                self.log_message(f"✅ Categorized as Organic Social: {users} users")
                            elif any(keyword in source_medium_lower for keyword in [
                                'organic search',  # GA4 channel name
                                'google / organic', 'bing / organic', 'yahoo / organic'
                            ]) or (source_medium_lower == 'organic'):  # Only match 'organic' alone, not as part of other terms
                                organic_search_users += users
                                self.log_message(f"✅ Categorized as Organic Search: {users} users")
                            elif any(keyword in source_medium_lower for keyword in ['referral']):
                                referral_users += users
                                self.log_message(f"✅ Categorized as Referral: {users} users")
                            elif any(keyword in source_medium_lower for keyword in ['direct', '(direct)']):
                                direct_users += users
                                self.log_message(f"✅ Categorized as Direct: {users} users")
                            else:
                                self.log_message(f"⚠️ Uncategorized source/medium: '{source_medium_lower}' with {users} users")
                        
                        # DEBUG: Log final channel totals for this date
                        self.log_message(f"🔍 Final totals for {date}: Total={total_users}, Search={organic_search_users}, Social={organic_social_users}, Referral={referral_users}, Direct={direct_users}")
                        
                        # Format date for display
                        try:
                            # Debug: log date format before conversion
                            self.log_message(f"🔍 Raw date value: {date} (type: {type(date)})")
                            
                            if isinstance(date, str):
                                # If date is already in DD/MM/YYYY format, parse it correctly
                                if '/' in date and len(date.split('/')) == 3:
                                    # Parse DD/MM/YYYY format specifically
                                    formatted_date = pd.to_datetime(date, format='%d/%m/%Y').strftime('%d/%m/%Y')
                                else:
                                    # Fallback for other string formats
                                    formatted_date = pd.to_datetime(date).strftime('%d/%m/%Y')
                            else:
                                # For datetime objects
                                formatted_date = date.strftime('%d/%m/%Y')
                                
                            self.log_message(f"✅ Formatted date: {formatted_date}")
                        except Exception as e:
                            formatted_date = str(date)
                            self.log_message(f"❌ Date formatting error: {e}, using raw: {formatted_date}")
                        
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
                    # No source/medium data - show all users as "direct" with informative message
                    self.log_message("⚠️ Nessuna colonna Source/Medium trovata - dati aggregati senza breakdown per source")
                    self.log_message("💡 Per il breakdown per source, utilizzare dati diretti dall'API GA4")
                    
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
                                # If date is already in DD/MM/YYYY format, parse it correctly
                                if '/' in date and len(date.split('/')) == 3:
                                    # Parse DD/MM/YYYY format specifically
                                    formatted_date = pd.to_datetime(date, format='%d/%m/%Y').strftime('%d/%m/%Y')
                                else:
                                    # Fallback for other string formats
                                    formatted_date = pd.to_datetime(date).strftime('%d/%m/%Y')
                            else:
                                # For datetime objects
                                formatted_date = date.strftime('%d/%m/%Y')
                        except Exception as e:
                            formatted_date = str(date)
                            self.log_message(f"❌ Fallback date formatting error: {e}, using raw: {formatted_date}")
                        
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
                if source_medium_col:
                    status_message = f"✅ {platform_name}: {total_rows} giorni, {total_users_sum:,} utenti totali (con breakdown per source)"
                else:
                    status_message = f"⚠️ {platform_name}: {total_rows} giorni, {total_users_sum:,} utenti totali (nessun breakdown source - utilizzare API GA4)"
                    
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
                'google_analytics': ('Google Analytics', current_data.get('google_analytics')),
                'blog': ('Blog', current_data.get('blog'))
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
        # Set up protocol for window closing to clean up global bindings
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        self.root.mainloop()

    def on_closing(self):
        """Handle application closing - cleanup global bindings."""
        try:
            self.clear_global_scroll_bindings()
            self.log_message("👋 Cleaning up on application close")
        except Exception as e:
            print(f"Error during cleanup: {e}")
        finally:
            self.root.destroy()

    def load_blog_data(self):
        """Carica i dati del blog tramite GA4 API usando lo stesso periodo dei dati GA esistenti."""
        try:
            self.log_message("📝 Avvio caricamento dati blog...")
            
            # Verifica se GA4 è configurato
            if not hasattr(self.controller, 'ga_handler') or not self.controller.ga_handler:
                self.log_message("❌ Gestore GA non configurato")
                messagebox.showerror("Errore", "Gestore Google Analytics non configurato!")
                return
            
            if not hasattr(self.controller.ga_handler, 'ga4_client') or not self.controller.ga_handler.ga4_client:
                self.log_message("❌ Client GA4 non configurato")
                messagebox.showerror("Errore", "Client GA4 non configurato!\nConfigurare prima le credenziali GA4.")
                return
            
            # Verifica se ci sono dati Google Analytics per sincronizzare il periodo
            if self.controller.ga_data is None or self.controller.ga_data.empty:
                response = messagebox.askyesno(
                    "Nessun dato GA", 
                    "Non ci sono dati Google Analytics caricati.\n\n"
                    "Vuoi caricare i dati blog degli ultimi 30 giorni?\n\n"
                    "Raccomandazione: carica prima i dati Google Analytics "
                    "per sincronizzare automaticamente i periodi."
                )
                if not response:
                    self.log_message("⏸️ Caricamento dati blog annullato dall'utente")
                    return
                    
                self.log_message("📅 Caricamento dati blog con periodo default (ultimi 30 giorni)")
            else:
                # Mostra il periodo che verrà utilizzato dai dati GA esistenti
                ga_period_start = self.controller.ga_data['Date'].min()
                ga_period_end = self.controller.ga_data['Date'].max()
                
                self.log_message(f"📅 Sincronizzazione con periodo dati GA: {ga_period_start} - {ga_period_end}")
                
                response = messagebox.showinfo(
                    "Sincronizzazione periodo", 
                    f"I dati blog verranno caricati per lo stesso periodo dei dati Google Analytics:\n\n"
                    f"📅 Periodo: {ga_period_start} - {ga_period_end}\n\n"
                    f"Questo garantisce la coerenza temporale per le analisi cross-platform."
                )
            
            # Carica dati blog (automaticamente sincronizzati con periodo GA se esistente)
            success = self.controller.load_blog_data_from_ga4()
            
            if success and self.controller.blog_data is not None:
                self.log_message(f"✅ Dati blog caricati: {len(self.controller.blog_data)} righe")
                
                # Aggiorna preview
                self.update_platform_preview('blog', self.controller.blog_data)
                
                # Aggiorna status
                self.update_status()
                
                # Verifica e mostra informazioni sulla sincronizzazione
                blog_period_start = self.controller.blog_data['Date'].min()
                blog_period_end = self.controller.blog_data['Date'].max()
                
                success_msg = (f"Dati blog caricati con successo!\n\n"
                              f"📊 Righe: {len(self.controller.blog_data)}\n"
                              f"📅 Periodo blog: {blog_period_start} - {blog_period_end}\n")
                
                if self.controller.ga_data is not None and not self.controller.ga_data.empty:
                    ga_period_start = self.controller.ga_data['Date'].min()
                    ga_period_end = self.controller.ga_data['Date'].max()
                    success_msg += f"\n✅ Sincronizzato con dati GA: {ga_period_start} - {ga_period_end}"
                else:
                    success_msg += f"\n⚠️ Nessun dato GA presente per sincronizzazione"
                
                # Mostra successo
                messagebox.showinfo("Successo", success_msg)
                
            else:
                self.log_message("❌ Caricamento dati blog fallito")
                messagebox.showerror("Errore", "Impossibile caricare i dati del blog.\nVerificare credenziali GA4 e configurazione.")
                
        except Exception as e:
            self.log_message(f"❌ Errore caricamento blog: {e}")
            messagebox.showerror("Errore", f"Errore nel caricamento dati blog:\n{str(e)}")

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
            
            # Special handling for Google Analytics with line charts
            if platform == 'google_analytics':
                # Get aggregated data from GA4 API instead of raw data
                aggregated_data = self.get_ga4_aggregated_data()
                if aggregated_data is not None:
                    self.generate_google_analytics_correlations(fig, aggregated_data)
                else:
                    self.show_no_data_for_platform(platform, 'correlations', 'Google Analytics Correlations\n\nNo aggregated GA4 data available\nPlease load GA4 data first')
            elif platform == 'blog':
                # Special handling for blog analytics
                self.generate_blog_correlations(fig, data)
            else:
                # Standard correlation matrix for other platforms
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
            
            # Force update scroll region for Google Analytics correlations
            if platform == 'google_analytics':
                # Schedule scroll region update after canvas is drawn
                canvas.get_tk_widget().after(100, lambda: self.update_scroll_region(platform, 'correlations'))
                
                # Enable global scrolling for GA correlations with delay
                canvas.get_tk_widget().after(300, lambda: self.activate_global_scroll('correlations'))
            
        except Exception as e:
            self.show_error_for_platform(platform, 'correlations', f"Correlation error: {str(e)}")

    def update_scroll_region(self, platform, viz_type):
        """Update scroll region for scrollable canvases after content is drawn."""
        try:
            # Find the visualization frame for this platform and viz type
            if platform in self.viz_frames and viz_type in self.viz_frames[platform]:
                viz_frame = self.viz_frames[platform][viz_type]
                
                # Look for canvas container in the viz_frame children
                for child in viz_frame.winfo_children():
                    if hasattr(child, 'yview_scroll') and hasattr(child, 'configure') and hasattr(child, 'bbox'):
                        # Found the scrollable canvas container
                        try:
                            child.update_idletasks()  # Ensure all pending operations complete
                            child.configure(scrollregion=child.bbox("all"))
                            self.log_message(f"📊 Updated scroll region for {platform} {viz_type}")
                            break
                        except Exception as inner_e:
                            self.log_message(f"⚠️ Error updating scroll region: {inner_e}")
                            
        except Exception as e:
            self.log_message(f"⚠️ Could not update scroll region: {e}")

    def get_ga4_aggregated_data(self):
        """Get aggregated GA4 data with correct column structure for correlations."""
        try:
            # Try to get aggregated data from GA4 API client
            if hasattr(self.controller, 'ga_handler') and self.controller.ga_handler:
                if hasattr(self.controller.ga_handler, 'ga4_client') and self.controller.ga_handler.ga4_client:
                    from ..config import get_config
                    config = get_config()
                    property_id = str(config.get('api.google_analytics.property_id'))
                    
                    # Get fresh aggregated data
                    from datetime import datetime
                    end_date = datetime.now()
                    start_date = datetime(2020, 1, 1)
                    
                    self.log_message("🔍 Getting aggregated GA4 data for correlations and trends...")
                    
                    # Get users by channel data
                    users_data = self.controller.ga_handler.ga4_client.get_users_by_channel(
                        start_date.strftime('%Y-%m-%d'),
                        end_date.strftime('%Y-%m-%d'),
                        property_id
                    )
                    
                    # Try to get sessions and pageviews data as well
                    try:
                        # Get sessions data if available
                        if hasattr(self.controller.ga_handler.ga4_client, 'get_sessions_data'):
                            sessions_data = self.controller.ga_handler.ga4_client.get_sessions_data(
                                start_date.strftime('%Y-%m-%d'),
                                end_date.strftime('%Y-%m-%d'),
                                property_id
                            )
                        else:
                            sessions_data = None
                            
                        # Get pageviews data if available  
                        if hasattr(self.controller.ga_handler.ga4_client, 'get_pageviews_data'):
                            pageviews_data = self.controller.ga_handler.ga4_client.get_pageviews_data(
                                start_date.strftime('%Y-%m-%d'),
                                end_date.strftime('%Y-%m-%d'),
                                property_id
                            )
                        else:
                            pageviews_data = None
                            
                    except Exception as e:
                        self.log_message(f"⚠️ Could not get sessions/pageviews: {e}")
                        sessions_data = None
                        pageviews_data = None
                    
                    if users_data is not None and not users_data.empty:
                        aggregated_data = users_data.copy()
                        
                        # Try to merge sessions data if available
                        if sessions_data is not None and not sessions_data.empty and 'Date' in sessions_data.columns:
                            self.log_message("🔗 Merging sessions data...")
                            aggregated_data = aggregated_data.merge(sessions_data, on='Date', how='left', suffixes=('', '_sessions'))
                            
                        # Try to merge pageviews data if available
                        if pageviews_data is not None and not pageviews_data.empty and 'Date' in pageviews_data.columns:
                            self.log_message("🔗 Merging pageviews data...")
                            aggregated_data = aggregated_data.merge(pageviews_data, on='Date', how='left', suffixes=('', '_pageviews'))
                        
                        # Add mock Sessions and Pageviews columns if not available
                        if 'Sessions' not in aggregated_data.columns:
                            # Estimate sessions as Total_Users * 1.3 (rough estimate)
                            if 'Total_Users' in aggregated_data.columns:
                                aggregated_data['Sessions'] = (aggregated_data['Total_Users'] * 1.3).round().astype(int)
                                self.log_message("📊 Added estimated Sessions column")
                                
                        if 'Pageviews' not in aggregated_data.columns and 'Page_Views' not in aggregated_data.columns:
                            # Estimate pageviews as Sessions * 2.1 (rough estimate)
                            if 'Sessions' in aggregated_data.columns:
                                aggregated_data['Pageviews'] = (aggregated_data['Sessions'] * 2.1).round().astype(int)
                                self.log_message("📊 Added estimated Pageviews column")
                        
                        self.log_message(f"✅ Got aggregated GA4 data with shape: {aggregated_data.shape}")
                        self.log_message(f"✅ Columns: {list(aggregated_data.columns)}")
                        return aggregated_data
                    else:
                        self.log_message("⚠️ No aggregated GA4 data received")
                        
            return None
            
        except Exception as e:
            self.log_message(f"❌ Error getting aggregated GA4 data: {e}")
            return None

    def generate_google_analytics_correlations(self, fig, data):
        """Generate specific correlation line charts for Google Analytics."""
        try:
            import pandas as pd
            
            self.log_message(f"🔍 GA correlations - Data shape: {data.shape if data is not None else 'None'}")
            self.log_message(f"🔍 GA correlations - Columns: {list(data.columns) if data is not None and hasattr(data, 'columns') else 'No columns'}")
            
            # Check for required columns
            required_cols = ['Date', 'Total_Users', 'Organic_Social', 'Referral', 'Organic_Search', 'Direct']
            missing_cols = [col for col in required_cols if col not in data.columns]
            
            if missing_cols:
                self.log_message(f"⚠️ Missing columns for GA correlations: {missing_cols}")
                ax = fig.add_subplot(111)
                ax.text(0.5, 0.5, f'Google Analytics Correlations\n\nMissing columns: {", ".join(missing_cols)}\n\nPlease ensure GA4 data is loaded', 
                       ha='center', va='center', fontsize=12,
                       bbox=dict(boxstyle="round,pad=0.3", facecolor="lightyellow", alpha=0.7))
                ax.set_xlim(0, 1)
                ax.set_ylim(0, 1)
                ax.axis('off')
                return
            
            # Sort data by date
            data_sorted = data.copy()
            if 'Date' in data_sorted.columns:
                # Convert Date to datetime if it's not already
                if data_sorted['Date'].dtype == 'object':
                    try:
                        data_sorted['Date'] = pd.to_datetime(data_sorted['Date'], format='%d/%m/%Y')
                    except:
                        data_sorted['Date'] = pd.to_datetime(data_sorted['Date'], infer_datetime_format=True)
                data_sorted = data_sorted.sort_values('Date')
            
            self.log_message(f"✅ GA correlations - Data sorted, {len(data_sorted)} rows")
            
            # Create subplots with quarterly pie charts at the bottom
            # Top section: 4 line charts stacked vertically (rows 1-4)
            ax1 = fig.add_subplot(6, 1, 1)  # First chart - row 1
            ax2 = fig.add_subplot(6, 1, 2)  # Second chart - row 2
            ax3 = fig.add_subplot(6, 1, 3)  # Third chart - row 3
            ax4 = fig.add_subplot(6, 1, 4)  # Fourth chart - row 4
            
            # First chart: Total Users vs Organic Social
            line1_total = ax1.plot(data_sorted['Date'], data_sorted['Total_Users'], 
                    label='Utenti Totali', color='#1f77b4', linewidth=2, marker='o', markersize=4)
            line1_organic = ax1.plot(data_sorted['Date'], data_sorted['Organic_Social'], 
                    label='Utenti Organic Social', color='#ff7f0e', linewidth=2, marker='s', markersize=4)
            
            ax1.set_title('Correlazione: Utenti Totali vs Utenti Organic Social', fontsize=10, fontweight='bold')
            ax1.set_ylabel('Numero Utenti')
            ax1.legend(loc='upper left', fontsize=8)
            ax1.grid(True, alpha=0.3)
            
            # Format x-axis dates
            ax1.tick_params(axis='x', rotation=45, labelsize=8)
            
            # Second chart: Total Users vs Referral
            line2_total = ax2.plot(data_sorted['Date'], data_sorted['Total_Users'], 
                    label='Utenti Totali', color='#1f77b4', linewidth=2, marker='o', markersize=4)
            line2_referral = ax2.plot(data_sorted['Date'], data_sorted['Referral'], 
                    label='Utenti Referral', color='#2ca02c', linewidth=2, marker='^', markersize=4)
            
            ax2.set_title('Correlazione: Utenti Totali vs Utenti Referral', fontsize=10, fontweight='bold')
            ax2.set_ylabel('Numero Utenti')
            ax2.legend(loc='upper left', fontsize=8)
            ax2.grid(True, alpha=0.3)
            
            # Format x-axis dates
            ax2.tick_params(axis='x', rotation=45, labelsize=8)
            
            # Third chart: Total Users vs Organic Search
            line3_total = ax3.plot(data_sorted['Date'], data_sorted['Total_Users'], 
                    label='Utenti Totali', color='#1f77b4', linewidth=2, marker='o', markersize=4)
            line3_search = ax3.plot(data_sorted['Date'], data_sorted['Organic_Search'], 
                    label='Utenti Organic Search', color='#d62728', linewidth=2, marker='D', markersize=4)
            
            ax3.set_title('Correlazione: Utenti Totali vs Utenti Organic Search', fontsize=10, fontweight='bold')
            ax3.set_ylabel('Numero Utenti')
            ax3.legend(loc='upper left', fontsize=8)
            ax3.grid(True, alpha=0.3)
            
            # Format x-axis dates
            ax3.tick_params(axis='x', rotation=45, labelsize=8)
            
            # Fourth chart: Total Users vs Direct
            line4_total = ax4.plot(data_sorted['Date'], data_sorted['Total_Users'], 
                    label='Utenti Totali', color='#1f77b4', linewidth=2, marker='o', markersize=4)
            line4_direct = ax4.plot(data_sorted['Date'], data_sorted['Direct'], 
                    label='Utenti Direct', color='#9467bd', linewidth=2, marker='v', markersize=4)
            
            ax4.set_title('Correlazione: Utenti Totali vs Utenti Direct', fontsize=10, fontweight='bold')
            ax4.set_ylabel('Numero Utenti')
            ax4.legend(loc='upper left', fontsize=8)
            ax4.grid(True, alpha=0.3)
            
            # Format x-axis dates
            ax4.tick_params(axis='x', rotation=45, labelsize=8)
            
            # Calculate and display correlation coefficients
            corr_organic_social = data_sorted['Total_Users'].corr(data_sorted['Organic_Social'])
            corr_referral = data_sorted['Total_Users'].corr(data_sorted['Referral'])
            corr_organic_search = data_sorted['Total_Users'].corr(data_sorted['Organic_Search'])
            corr_direct = data_sorted['Total_Users'].corr(data_sorted['Direct'])
            
            # Add correlation text to plots
            ax1.text(0.02, 0.98, f'Correlazione: {corr_organic_social:.3f}', 
                    transform=ax1.transAxes, verticalalignment='top', fontsize=8,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))
            
            ax2.text(0.02, 0.98, f'Correlazione: {corr_referral:.3f}', 
                    transform=ax2.transAxes, verticalalignment='top', fontsize=8,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))
            
            ax3.text(0.02, 0.98, f'Correlazione: {corr_organic_search:.3f}', 
                    transform=ax3.transAxes, verticalalignment='top', fontsize=8,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))
            
            ax4.text(0.02, 0.98, f'Correlazione: {corr_direct:.3f}', 
                    transform=ax4.transAxes, verticalalignment='top', fontsize=8,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))
            
            # Create quarterly pie charts showing traffic sources distribution per quarter
            # First, create quarterly data grouping
            data_sorted_copy = data_sorted.copy()
            data_sorted_copy['Date'] = pd.to_datetime(data_sorted_copy['Date'])
            data_sorted_copy['Quarter'] = data_sorted_copy['Date'].dt.to_period('Q')
            
            # Get last 4 quarters
            quarters = data_sorted_copy['Quarter'].drop_duplicates().sort_values().tail(4)
            
            if len(quarters) >= 1:
                # Calculate quarterly aggregations
                quarterly_data = []
                for quarter in quarters:
                    quarter_data = data_sorted_copy[data_sorted_copy['Quarter'] == quarter]
                    quarterly_totals = {
                        'quarter': str(quarter),
                        'organic_search': quarter_data['Organic_Search'].sum(),
                        'organic_social': quarter_data['Organic_Social'].sum(),
                        'direct': quarter_data['Direct'].sum(),
                        'referral': quarter_data['Referral'].sum()
                    }
                    quarterly_data.append(quarterly_totals)
                
                # Create 4 pie chart subplots in 2x2 grid at bottom (rows 5-6)
                pie_positions = [
                    (6, 2, 9),   # Bottom left (row 5, col 1) 
                    (6, 2, 10),  # Bottom right (row 5, col 2)
                    (6, 2, 11),  # Bottom left (row 6, col 1)
                    (6, 2, 12)   # Bottom right (row 6, col 2)
                ]
                pie_colors = ['#d62728', '#ff7f0e', '#9467bd', '#2ca02c']  # Colors matching the line charts
                
                for i, (quarter_data, pos) in enumerate(zip(quarterly_data, pie_positions)):
                    if i < len(quarterly_data):
                        ax_pie = fig.add_subplot(*pos)
                        
                        # Data for this quarter's pie chart
                        pie_data = [
                            quarter_data['organic_search'],
                            quarter_data['organic_social'], 
                            quarter_data['direct'],
                            quarter_data['referral']
                        ]
                        
                        quarter_total = sum(pie_data)
                        
                        if quarter_total > 0:
                            pie_labels = ['Organic Search', 'Organic Social', 'Direct', 'Referral']
                            
                            # Calculate percentages for labels
                            pie_percentages = [(value / quarter_total) * 100 for value in pie_data]
                            pie_labels_with_pct = [f'{label}\n{value:,}\n({pct:.1f}%)' 
                                                 for label, value, pct in zip(pie_labels, pie_data, pie_percentages)]
                            
                            # Create pie chart
                            wedges, texts, autotexts = ax_pie.pie(pie_data, labels=pie_labels_with_pct, colors=pie_colors, 
                                                                autopct='', startangle=90, textprops={'fontsize': 8})
                            
                            # Set title for this quarter
                            ax_pie.set_title(f'{quarter_data["quarter"]}\nTotale: {quarter_total:,} utenti', 
                                           fontsize=10, fontweight='bold', pad=15)
                            
                            # Ensure pie chart is circular
                            ax_pie.axis('equal')
                            
                        else:
                            ax_pie.text(0.5, 0.5, f'{quarter_data["quarter"]}\nNessun dato', 
                                      ha='center', va='center', fontsize=10,
                                      bbox=dict(boxstyle="round,pad=0.3", facecolor="lightyellow", alpha=0.7))
                            ax_pie.set_xlim(0, 1)
                            ax_pie.set_ylim(0, 1)
                            ax_pie.axis('off')
                
                # Log quarterly summary
                total_all_quarters = sum(sum([q['organic_search'], q['organic_social'], q['direct'], q['referral']]) for q in quarterly_data)
                self.log_message(f"✅ Generated 4 quarterly pie charts - Total users across quarters: {total_all_quarters:,}")
                for q in quarterly_data:
                    quarter_total = q['organic_search'] + q['organic_social'] + q['direct'] + q['referral']
                    self.log_message(f"   {q['quarter']}: {quarter_total:,} utenti")
                    
            else:
                # Fallback: show message if no quarterly data
                ax_pie = fig.add_subplot(6, 1, 5)  # Use row 5 for message
                ax_pie.text(0.5, 0.5, 'Dati insufficienti per\ni grafici trimestrali', 
                          ha='center', va='center', fontsize=12,
                          bbox=dict(boxstyle="round,pad=0.3", facecolor="lightyellow", alpha=0.7))
                ax_pie.set_xlim(0, 1)
                ax_pie.set_ylim(0, 1)
                ax_pie.axis('off')
            
            # Add interactive hover functionality to all subplots
            self.add_hover_functionality(ax1, data_sorted, ['Total_Users', 'Organic_Social'], 
                                       ['Utenti Totali', 'Utenti Organic Social'])
            self.add_hover_functionality(ax2, data_sorted, ['Total_Users', 'Referral'], 
                                       ['Utenti Totali', 'Utenti Referral'])
            self.add_hover_functionality(ax3, data_sorted, ['Total_Users', 'Organic_Search'], 
                                       ['Utenti Totali', 'Utenti Organic Search'])
            self.add_hover_functionality(ax4, data_sorted, ['Total_Users', 'Direct'], 
                                       ['Utenti Totali', 'Utenti Direct'])
            
            # Adjust layout for vertical arrangement - more space between subplots
            fig.tight_layout(pad=3.0)
            
            self.log_message(f"✅ Generated GA correlation charts with pie chart - Organic Social: {corr_organic_social:.3f}, Referral: {corr_referral:.3f}, Organic Search: {corr_organic_search:.3f}, Direct: {corr_direct:.3f}")
            
        except Exception as e:
            self.log_message(f"❌ Error generating GA correlations: {e}")
            ax = fig.add_subplot(111)
            ax.text(0.5, 0.5, f'❌ Error\n\nFailed to generate correlation charts\n{str(e)}', 
                   ha='center', va='center', fontsize=12,
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightcoral", alpha=0.7))
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')

    def generate_google_analytics_trends(self, fig, data):
        """Generate specific trend line charts for Google Analytics showing users, sessions, and pageviews daily."""
        try:
            import pandas as pd
            
            self.log_message(f"🔍 GA trends - Data shape: {data.shape if data is not None else 'None'}")
            self.log_message(f"🔍 GA trends - Columns: {list(data.columns) if data is not None and hasattr(data, 'columns') else 'No columns'}")
            
            # Check for required columns for trends
            required_cols = ['Date']
            available_metrics = []
            
            # Check what metrics are available
            if 'Total_Users' in data.columns:
                available_metrics.append(('Total_Users', 'Utenti Totali', '#1f77b4'))
            if 'Sessions' in data.columns:
                available_metrics.append(('Sessions', 'Sessioni', '#ff7f0e'))
            if 'Page_Views' in data.columns or 'Pageviews' in data.columns:
                pageview_col = 'Page_Views' if 'Page_Views' in data.columns else 'Pageviews'
                available_metrics.append((pageview_col, 'Visualizzazioni Pagina', '#2ca02c'))
            
            if len(available_metrics) == 0:
                self.log_message(f"⚠️ No suitable metrics found for GA trends")
                ax = fig.add_subplot(111)
                ax.text(0.5, 0.5, f'Google Analytics Trends\n\nNo suitable metrics found\nRequired: Users, Sessions, or Pageviews', 
                       ha='center', va='center', fontsize=12,
                       bbox=dict(boxstyle="round,pad=0.3", facecolor="lightyellow", alpha=0.7))
                ax.set_xlim(0, 1)
                ax.set_ylim(0, 1)
                ax.axis('off')
                return
            
            # Sort data by date
            data_sorted = data.copy()
            if 'Date' in data_sorted.columns:
                # Convert Date to datetime if it's not already
                if data_sorted['Date'].dtype == 'object':
                    try:
                        data_sorted['Date'] = pd.to_datetime(data_sorted['Date'], format='%d/%m/%Y')
                    except:
                        data_sorted['Date'] = pd.to_datetime(data_sorted['Date'], infer_datetime_format=True)
                data_sorted = data_sorted.sort_values('Date')
            
            self.log_message(f"✅ GA trends - Data sorted, {len(data_sorted)} rows, {len(available_metrics)} metrics")
            
            # Create subplots - one for each available metric
            num_metrics = len(available_metrics)
            
            for i, (col_name, display_name, color) in enumerate(available_metrics):
                ax = fig.add_subplot(num_metrics, 1, i+1)
                
                # Plot the metric over time
                line = ax.plot(data_sorted['Date'], data_sorted[col_name], 
                              color=color, linewidth=2, marker='o', markersize=3, 
                              label=display_name)
                
                ax.set_title(f'Trend: {display_name} per Giorno', fontsize=12, fontweight='bold')
                ax.set_ylabel(f'{display_name}')
                ax.grid(True, alpha=0.3)
                
                # Format x-axis dates
                ax.tick_params(axis='x', rotation=45, labelsize=9)
                
                # Add some statistics text
                total_value = data_sorted[col_name].sum()
                avg_value = data_sorted[col_name].mean()
                max_value = data_sorted[col_name].max()
                min_value = data_sorted[col_name].min()
                
                stats_text = f'Tot: {total_value:,.0f} | Media: {avg_value:,.0f} | Max: {max_value:,.0f} | Min: {min_value:,.0f}'
                ax.text(0.02, 0.98, stats_text, transform=ax.transAxes, 
                       verticalalignment='top', fontsize=8,
                       bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))
                
                # Add trend line if we have enough data points
                if len(data_sorted) > 1:
                    # Simple linear trend
                    x_numeric = range(len(data_sorted))
                    z = np.polyfit(x_numeric, data_sorted[col_name], 1)
                    trend_line = np.poly1d(z)
                    ax.plot(data_sorted['Date'], trend_line(x_numeric), 
                           '--', color=color, alpha=0.7, linewidth=1)
                
                # Add hover functionality for this subplot
                self.add_hover_functionality(ax, data_sorted, [col_name], [display_name])
            
            # Adjust layout for better spacing
            fig.tight_layout(pad=2.5)
            
            period_start = data_sorted['Date'].min().strftime('%d/%m/%Y') if hasattr(data_sorted['Date'].min(), 'strftime') else str(data_sorted['Date'].min())
            period_end = data_sorted['Date'].max().strftime('%d/%m/%Y') if hasattr(data_sorted['Date'].max(), 'strftime') else str(data_sorted['Date'].max())
            
            self.log_message(f"✅ Generated GA trends charts - Period: {period_start} to {period_end} | Metrics: {[m[1] for m in available_metrics]}")
            
        except Exception as e:
            self.log_message(f"❌ Error generating GA trends: {e}")
            ax = fig.add_subplot(111)
            ax.text(0.5, 0.5, f'❌ Error\n\nFailed to generate trend charts\n{str(e)}', 
                   ha='center', va='center', fontsize=12,
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightcoral", alpha=0.7))
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')

    def add_hover_functionality(self, ax, data, columns, labels):
        """Add hover functionality to show data points information directly on the point."""
        try:
            import matplotlib.pyplot as plt
            import matplotlib.dates as mdates
            import pandas as pd
            
            # Create annotation for hover text - positioned above the point with better visibility
            annot = ax.annotate('', xy=(0,0), xytext=(0,15), textcoords="offset points",
                              fontsize=10, ha='center', va='bottom',
                              bbox=dict(boxstyle="round,pad=0.5", fc="yellow", alpha=0.9, edgecolor='black'),
                              color='black', weight='bold')
            annot.set_visible(False)
            
            # Also create a simple text annotation as backup
            text_annot = ax.text(0, 0, '', fontsize=12, ha='center', va='center',
                               bbox=dict(boxstyle="round,pad=0.5", fc="lightblue", alpha=0.9),
                               visible=False, transform=ax.transData)
            
            # Store the last closest index to avoid unnecessary updates
            last_closest_idx = -1
            
            def on_hover(event):
                nonlocal last_closest_idx
                
                if event.inaxes == ax and len(data) > 0:
                    x_data = event.xdata
                    y_data = event.ydata
                    
                    if x_data is not None and y_data is not None:
                        try:
                            # Simplified approach: find closest point based on x-axis position
                            if len(data) == 0:
                                return
                            
                            # Get x-axis data (dates) as matplotlib dates - dates are already datetime objects
                            x_dates = []
                            for d in data['Date']:
                                try:
                                    # Handle pandas Timestamp objects
                                    if hasattr(d, 'to_pydatetime'):
                                        x_dates.append(mdates.date2num(d.to_pydatetime()))
                                    else:
                                        # Already datetime object
                                        x_dates.append(mdates.date2num(d))
                                except:
                                    # Fallback: use index position
                                    x_dates.append(len(x_dates))
                            
                            mouse_x_num = x_data  # x_data is already in matplotlib date format
                            
                            # Find closest date by simple distance calculation
                            distances = [abs(mouse_x_num - x_date) for x_date in x_dates]
                            closest_idx = np.argmin(distances)
                            
                            # Debug info for troubleshooting
                            self.log_message(f"🔍 Mouse X: {mouse_x_num:.2f}, Closest idx: {closest_idx}, Total points: {len(data)}")
                            
                            # Only update if we moved to a different point
                            if closest_idx != last_closest_idx and closest_idx < len(data):
                                last_closest_idx = closest_idx
                                
                                # Get data for this point
                                row = data.iloc[closest_idx]
                                
                                # Handle date formatting safely
                                try:
                                    if hasattr(row['Date'], 'strftime'):
                                        date_str = row['Date'].strftime('%d/%m/%Y')
                                    elif hasattr(row['Date'], 'to_pydatetime'):
                                        # Pandas Timestamp - convert to datetime first
                                        date_str = row['Date'].to_pydatetime().strftime('%d/%m/%Y')
                                    else:
                                        # Convert to pandas datetime using the imported pd
                                        date_obj = pd.to_datetime(row['Date'])
                                        date_str = date_obj.strftime('%d/%m/%Y')
                                except Exception:
                                    # Fallback to string representation
                                    date_str = str(row['Date'])
                                
                                # Create clean hover text without emoji
                                hover_lines = [f"Data: {date_str}"]
                                
                                for col, label in zip(columns, labels):
                                    if col in row:
                                        value = int(row[col])
                                        hover_lines.append(f"{label}: {value:,}")
                                
                                hover_text = '\n'.join(hover_lines)
                                
                                # Try primary annotation method
                                try:
                                    annot.xy = (row['Date'], row[columns[0]])
                                    annot.set_text(hover_text)
                                    annot.set_visible(True)
                                    text_annot.set_visible(False)
                                except:
                                    # Fallback to text annotation
                                    text_annot.set_position((row['Date'], row[columns[0]]))
                                    text_annot.set_text(hover_text)
                                    text_annot.set_visible(True)
                                    annot.set_visible(False)
                                
                                # Debug message to confirm hover is working with more details
                                self.log_message(f"✅ Hover active: {date_str}, Index: {closest_idx}, {hover_lines[1] if len(hover_lines) > 1 else 'No data'}")
                                
                                # Force redraw
                                ax.figure.canvas.draw_idle()
                                
                        except Exception as e:
                            # More detailed error logging for debugging
                            error_details = {
                                'error_type': type(e).__name__,
                                'error_msg': str(e),
                                'data_len': len(data),
                                'x_data': x_data,
                                'y_data': y_data
                            }
                            if len(data) > 0:
                                try:
                                    error_details['first_date_type'] = type(data['Date'].iloc[0]).__name__
                                    error_details['first_date_value'] = str(data['Date'].iloc[0])
                                except:
                                    error_details['date_access_error'] = True
                            
                            self.log_message(f"⚠️ Hover calculation error: {error_details['error_type']} - {error_details['error_msg']}")
                            self.log_message(f"🔍 Debug info: {error_details}")
                            annot.set_visible(False)
                            ax.figure.canvas.draw_idle()
                    else:
                        # Mouse outside data area
                        if annot.get_visible() or text_annot.get_visible():
                            annot.set_visible(False)
                            text_annot.set_visible(False)
                            last_closest_idx = -1
                            ax.figure.canvas.draw_idle()
                else:
                    # Mouse outside axes
                    if annot.get_visible() or text_annot.get_visible():
                        annot.set_visible(False)
                        text_annot.set_visible(False)
                        last_closest_idx = -1
                        ax.figure.canvas.draw_idle()
            
            def on_leave(event):
                nonlocal last_closest_idx
                annot.set_visible(False)
                text_annot.set_visible(False)
                last_closest_idx = -1
                ax.figure.canvas.draw_idle()
            
            # Connect event handlers
            ax.figure.canvas.mpl_connect('motion_notify_event', on_hover)
            ax.figure.canvas.mpl_connect('axes_leave_event', on_leave)
            
            # Also handle figure leave event
            ax.figure.canvas.mpl_connect('figure_leave_event', on_leave)
            
            self.log_message("✅ Hover functionality added successfully")
            
        except Exception as e:
            self.log_message(f"⚠️ Could not add hover functionality: {e}")
            # Continue without hover functionality

    def generate_blog_trends(self, fig, data):
        """Generate specific trend analysis for blog data - same style as Google Analytics."""
        try:
            import pandas as pd
            import numpy as np
            
            self.log_message(f"🔍 Blog trends - Data shape: {data.shape if data is not None else 'None'}")
            
            # Check for required blog columns
            required_cols = ['Date', 'Page_Users', 'Scroll_Events', 'Click_Events']
            if not all(col in data.columns for col in required_cols):
                missing_cols = [col for col in required_cols if col not in data.columns]
                ax = fig.add_subplot(111)
                ax.text(0.5, 0.5, f'Blog Trends\n\nMissing columns: {", ".join(missing_cols)}\n\nPlease ensure blog data is loaded', 
                       ha='center', va='center', fontsize=12,
                       bbox=dict(boxstyle="round,pad=0.3", facecolor="lightyellow", alpha=0.7))
                ax.set_xlim(0, 1)
                ax.set_ylim(0, 1)
                ax.axis('off')
                return
            
            # Sort data by date (same as GA)
            data_sorted = data.copy()
            if 'Date' in data_sorted.columns:
                if data_sorted['Date'].dtype == 'object':
                    try:
                        data_sorted['Date'] = pd.to_datetime(data_sorted['Date'], format='%d/%m/%Y')
                    except:
                        data_sorted['Date'] = pd.to_datetime(data_sorted['Date'], infer_datetime_format=True)
                data_sorted = data_sorted.sort_values('Date')
            
            self.log_message(f"✅ Blog trends - Data sorted, {len(data_sorted)} rows")
            
            # Define available metrics (same structure as GA)
            available_metrics = [
                ('Page_Users', 'Utenti Pagina Blog', '#1f77b4'),
                ('Scroll_Events', 'Eventi Scroll', '#ff7f0e'), 
                ('Click_Events', 'Eventi Click', '#2ca02c')
            ]
            
            # Create engagement rate metric
            engagement_rate = ((data_sorted['Scroll_Events'] + data_sorted['Click_Events']) / 
                              data_sorted['Page_Users'].replace(0, np.nan)).fillna(0)
            data_sorted['Engagement_Rate'] = engagement_rate
            available_metrics.append(('Engagement_Rate', 'Engagement Rate', '#d62728'))
            
            # Create subplots - one for each available metric (same layout as GA)
            num_metrics = len(available_metrics)
            
            for i, (col_name, display_name, color) in enumerate(available_metrics):
                ax = fig.add_subplot(num_metrics, 1, i+1)
                
                # Plot the metric over time (same style as GA) with interactive tooltips
                line = ax.plot(data_sorted['Date'], data_sorted[col_name], 
                              color=color, linewidth=2, marker='o', markersize=3, 
                              label=display_name)
                
                # Add interactive tooltip functionality (like GA)
                self.add_tooltip_to_plot(ax, line, data_sorted['Date'], data_sorted[col_name], display_name)
                
                ax.set_title(f'Trend: {display_name} per Giorno', fontsize=12, fontweight='bold')
                ax.set_ylabel(f'{display_name}')
                ax.grid(True, alpha=0.3)
                
                # Format x-axis dates (same as GA)
                ax.tick_params(axis='x', rotation=45, labelsize=9)
                
                # Add statistics text (same style as GA)
                if col_name == 'Engagement_Rate':
                    # Special handling for engagement rate
                    avg_value = data_sorted[col_name].mean()
                    max_value = data_sorted[col_name].max()
                    min_value = data_sorted[col_name].min()
                    stats_text = f'Media: {avg_value:.2f} | Max: {max_value:.2f} | Min: {min_value:.2f}'
                else:
                    total_value = data_sorted[col_name].sum()
                    avg_value = data_sorted[col_name].mean()
                    max_value = data_sorted[col_name].max()
                    min_value = data_sorted[col_name].min()
                    stats_text = f'Tot: {total_value:,.0f} | Media: {avg_value:,.0f} | Max: {max_value:,.0f} | Min: {min_value:,.0f}'
                
                ax.text(0.02, 0.98, stats_text, transform=ax.transAxes, 
                       verticalalignment='top', fontsize=8,
                       bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))
                
                # Add trend line if there are enough points
                if len(data_sorted) > 3:
                    try:
                        x_numeric = range(len(data_sorted))
                        z = np.polyfit(x_numeric, data_sorted[col_name], 1)
                        p = np.poly1d(z)
                        trend_line = ax.plot(data_sorted['Date'], p(x_numeric), 
                                           '--', color='red', alpha=0.7, linewidth=1)
                        
                        # Add trend direction indicator
                        trend_direction = "↗" if z[0] > 0 else "↘" if z[0] < 0 else "→"
                        ax.text(0.98, 0.02, f'Trend: {trend_direction}', transform=ax.transAxes, 
                               horizontalalignment='right', verticalalignment='bottom', fontsize=8,
                               bbox=dict(boxstyle="round,pad=0.2", facecolor="lightblue", alpha=0.7))
                    except:
                        pass
            
            # Format dates on all x-axes (same as GA)
            from matplotlib.dates import DateFormatter
            date_formatter = DateFormatter('%d/%m')
            for i in range(num_metrics):
                ax = fig.add_subplot(num_metrics, 1, i+1)
                ax.xaxis.set_major_formatter(date_formatter)
            
            # Only show x-axis labels on bottom chart (same as GA)
            for i in range(num_metrics - 1):
                ax = fig.add_subplot(num_metrics, 1, i+1)
                ax.set_xticklabels([])
            
            # Bottom chart gets xlabel
            bottom_ax = fig.add_subplot(num_metrics, 1, num_metrics)
            bottom_ax.set_xlabel('Data')
            
            # Add more spacing between charts for better readability
            fig.tight_layout(pad=3.0, h_pad=4.0)
            
            # Update scroll region for Blog section after chart generation
            self.update_blog_scroll_region()
            
            self.log_message("✅ Blog trends generated successfully (GA style)")
            
        except Exception as e:
            self.log_message(f"❌ Error in blog trends: {e}")
            ax = fig.add_subplot(111)
            ax.text(0.5, 0.5, f'❌ Errore Blog Trends\n\n{str(e)}', 
                   ha='center', va='center', fontsize=12,
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightcoral", alpha=0.7))
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')

    def generate_blog_correlations(self, fig, data):
        """Generate specific correlation analysis for blog data - same style as Google Analytics."""
        try:
            import pandas as pd
            import numpy as np
            
            self.log_message(f"🔍 Blog correlations - Data shape: {data.shape if data is not None else 'None'}")
            
            # Check for required blog columns
            required_cols = ['Date', 'Page_Users', 'Scroll_Events', 'Click_Events']
            if not all(col in data.columns for col in required_cols):
                missing_cols = [col for col in required_cols if col not in data.columns]
                ax = fig.add_subplot(111)
                ax.text(0.5, 0.5, f'Blog Analytics Correlations\n\nMissing columns: {", ".join(missing_cols)}\n\nPlease ensure blog data is loaded', 
                       ha='center', va='center', fontsize=12,
                       bbox=dict(boxstyle="round,pad=0.3", facecolor="lightyellow", alpha=0.7))
                ax.set_xlim(0, 1)
                ax.set_ylim(0, 1)
                ax.axis('off')
                return
            
            # Sort data by date
            data_sorted = data.copy()
            if 'Date' in data_sorted.columns:
                if data_sorted['Date'].dtype == 'object':
                    try:
                        data_sorted['Date'] = pd.to_datetime(data_sorted['Date'], format='%d/%m/%Y')
                    except:
                        data_sorted['Date'] = pd.to_datetime(data_sorted['Date'], infer_datetime_format=True)
                data_sorted = data_sorted.sort_values('Date')
            
            self.log_message(f"✅ Blog correlations - Data sorted, {len(data_sorted)} rows")
            
            # Create subplots - same layout as GA (4 line charts stacked vertically)
            ax1 = fig.add_subplot(4, 1, 1)  # First chart
            ax2 = fig.add_subplot(4, 1, 2)  # Second chart  
            ax3 = fig.add_subplot(4, 1, 3)  # Third chart
            ax4 = fig.add_subplot(4, 1, 4)  # Fourth chart
            
            # First chart: Page Users vs Scroll Events (same style as GA) with tooltips
            line1_users = ax1.plot(data_sorted['Date'], data_sorted['Page_Users'], 
                    label='Utenti Pagina Blog', color='#1f77b4', linewidth=2, marker='o', markersize=4)
            line1_scroll = ax1.plot(data_sorted['Date'], data_sorted['Scroll_Events'], 
                    label='Eventi Scroll', color='#ff7f0e', linewidth=2, marker='s', markersize=4)
            
            # Add tooltips to first chart
            self.add_tooltip_to_plot(ax1, line1_users, data_sorted['Date'], data_sorted['Page_Users'], 'Utenti Pagina Blog')
            self.add_tooltip_to_plot(ax1, line1_scroll, data_sorted['Date'], data_sorted['Scroll_Events'], 'Eventi Scroll')
            
            ax1.set_title('Correlazione: Utenti Pagina Blog vs Eventi Scroll', fontsize=10, fontweight='bold')
            ax1.set_ylabel('Numero')
            ax1.legend(loc='upper left', fontsize=8)
            ax1.grid(True, alpha=0.3)
            ax1.tick_params(axis='x', rotation=45, labelsize=8)
            
            # Second chart: Page Users vs Click Events with tooltips
            line2_users = ax2.plot(data_sorted['Date'], data_sorted['Page_Users'], 
                    label='Utenti Pagina Blog', color='#1f77b4', linewidth=2, marker='o', markersize=4)
            line2_click = ax2.plot(data_sorted['Date'], data_sorted['Click_Events'], 
                    label='Eventi Click', color='#2ca02c', linewidth=2, marker='^', markersize=4)
            
            # Add tooltips to second chart
            self.add_tooltip_to_plot(ax2, line2_users, data_sorted['Date'], data_sorted['Page_Users'], 'Utenti Pagina Blog')
            self.add_tooltip_to_plot(ax2, line2_click, data_sorted['Date'], data_sorted['Click_Events'], 'Eventi Click')
            
            ax2.set_title('Correlazione: Utenti Pagina Blog vs Eventi Click', fontsize=10, fontweight='bold')
            ax2.set_ylabel('Numero')
            ax2.legend(loc='upper left', fontsize=8)
            ax2.grid(True, alpha=0.3)
            ax2.tick_params(axis='x', rotation=45, labelsize=8)
            
            # Third chart: Scroll Events vs Click Events with tooltips
            line3_scroll = ax3.plot(data_sorted['Date'], data_sorted['Scroll_Events'], 
                    label='Eventi Scroll', color='#ff7f0e', linewidth=2, marker='s', markersize=4)
            line3_click = ax3.plot(data_sorted['Date'], data_sorted['Click_Events'], 
                    label='Eventi Click', color='#2ca02c', linewidth=2, marker='^', markersize=4)
            
            # Add tooltips to third chart
            self.add_tooltip_to_plot(ax3, line3_scroll, data_sorted['Date'], data_sorted['Scroll_Events'], 'Eventi Scroll')
            self.add_tooltip_to_plot(ax3, line3_click, data_sorted['Date'], data_sorted['Click_Events'], 'Eventi Click')
            
            ax3.set_title('Correlazione: Eventi Scroll vs Eventi Click', fontsize=10, fontweight='bold')
            ax3.set_ylabel('Numero Eventi')
            ax3.legend(loc='upper left', fontsize=8)
            ax3.grid(True, alpha=0.3)
            ax3.tick_params(axis='x', rotation=45, labelsize=8)
            
            # Fourth chart: Engagement Rate (combined metric) with tooltips
            # Create engagement rate as (Scroll_Events + Click_Events) / Page_Users
            engagement_rate = ((data_sorted['Scroll_Events'] + data_sorted['Click_Events']) / 
                              data_sorted['Page_Users'].replace(0, np.nan)).fillna(0)
            
            line4_users = ax4.plot(data_sorted['Date'], data_sorted['Page_Users'], 
                    label='Utenti Pagina Blog', color='#1f77b4', linewidth=2, marker='o', markersize=4)
            line4_engagement = ax4.plot(data_sorted['Date'], engagement_rate, 
                    label='Engagement Rate', color='#9467bd', linewidth=2, marker='v', markersize=4)
            
            # Add tooltips to fourth chart
            self.add_tooltip_to_plot(ax4, line4_users, data_sorted['Date'], data_sorted['Page_Users'], 'Utenti Pagina Blog')
            self.add_tooltip_to_plot(ax4, line4_engagement, data_sorted['Date'], engagement_rate, 'Engagement Rate')
            
            ax4.set_title('Correlazione: Utenti vs Engagement Rate Blog', fontsize=10, fontweight='bold')
            ax4.set_ylabel('Utenti / Rate')
            ax4.legend(loc='upper left', fontsize=8)
            ax4.grid(True, alpha=0.3)
            ax4.tick_params(axis='x', rotation=45, labelsize=8)
            
            # Calculate and display correlation coefficients (same style as GA)
            corr_users_scroll = data_sorted['Page_Users'].corr(data_sorted['Scroll_Events'])
            corr_users_click = data_sorted['Page_Users'].corr(data_sorted['Click_Events'])
            corr_scroll_click = data_sorted['Scroll_Events'].corr(data_sorted['Click_Events'])
            corr_users_engagement = data_sorted['Page_Users'].corr(engagement_rate)
            
            # Add correlation text to plots (same style as GA)
            ax1.text(0.02, 0.98, f'Correlazione: {corr_users_scroll:.3f}', 
                    transform=ax1.transAxes, verticalalignment='top', fontsize=8,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))
            
            ax2.text(0.02, 0.98, f'Correlazione: {corr_users_click:.3f}', 
                    transform=ax2.transAxes, verticalalignment='top', fontsize=8,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))
            
            ax3.text(0.02, 0.98, f'Correlazione: {corr_scroll_click:.3f}', 
                    transform=ax3.transAxes, verticalalignment='top', fontsize=8,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))
            
            ax4.text(0.02, 0.98, f'Correlazione: {corr_users_engagement:.3f}', 
                    transform=ax4.transAxes, verticalalignment='top', fontsize=8,
                    bbox=dict(boxstyle="round,pad=0.3", facecolor="white", alpha=0.8))
            
            # Format dates on all x-axes (same as GA)
            from matplotlib.dates import DateFormatter
            date_formatter = DateFormatter('%d/%m')
            for ax in [ax1, ax2, ax3, ax4]:
                ax.xaxis.set_major_formatter(date_formatter)
            
            # Only show x-axis labels on bottom chart
            for ax in [ax1, ax2, ax3]:
                ax.set_xticklabels([])
            
            ax4.set_xlabel('Data')
            
            # Add bottom pie chart section (placeholder for future quarterly data)
            ax_pie = fig.add_subplot(6, 2, (11, 12))  # Bottom section for pie chart
            
            # Simple pie chart with blog metrics totals
            sizes = [
                data_sorted['Page_Users'].sum(),
                data_sorted['Scroll_Events'].sum() / 10,  # Scale for visibility
                data_sorted['Click_Events'].sum() / 5     # Scale for visibility
            ]
            labels = ['Utenti Tot.', 'Scroll/10', 'Click/5']
            colors = ['#1f77b4', '#ff7f0e', '#2ca02c']
            
            ax_pie.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%', startangle=90)
            ax_pie.set_title('Distribuzione Metriche Blog', fontsize=9, fontweight='bold')
            
            # Add more spacing between charts for better readability
            fig.tight_layout(pad=3.0, h_pad=4.0)
            
            # Update scroll region for Blog section after chart generation
            self.update_blog_scroll_region()
            
            self.log_message("✅ Blog correlations generated successfully (GA style)")
            
        except Exception as e:
            self.log_message(f"❌ Error in blog correlations: {e}")
            ax = fig.add_subplot(111)
            ax.text(0.5, 0.5, f'❌ Errore Blog Correlations\n\n{str(e)}', 
                   ha='center', va='center', fontsize=12,
                   bbox=dict(boxstyle="round,pad=0.3", facecolor="lightcoral", alpha=0.7))
            ax.set_xlim(0, 1)
            ax.set_ylim(0, 1)
            ax.axis('off')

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
            self.generate_platform_trends('blog', self.controller.blog_data if hasattr(self.controller, 'blog_data') else None)
            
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
            
            # Special handling for Google Analytics with specific trend charts
            if platform == 'google_analytics':
                # Get aggregated data from GA4 API instead of raw data
                aggregated_data = self.get_ga4_aggregated_data()
                if aggregated_data is not None:
                    self.generate_google_analytics_trends(fig, aggregated_data)
                else:
                    self.show_no_data_for_platform(platform, 'trends', 'Google Analytics Trends\n\nNo aggregated GA4 data available\nPlease load GA4 data first')
            elif platform == 'blog':
                # Special handling for blog trends
                self.generate_blog_trends(fig, data)
            else:
                # Standard trend analysis for other platforms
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
            
            # Force update scroll region for Google Analytics trends
            if platform == 'google_analytics':
                # Schedule scroll region update after canvas is drawn
                canvas.get_tk_widget().after(100, lambda: self.update_scroll_region(platform, 'trends'))
                
                # Enable global scrolling for GA trends with delay
                canvas.get_tk_widget().after(300, lambda: self.activate_global_scroll('trends'))
            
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
        """Refreshes data from API sources, specifically GA4."""
        def refresh_worker():
            self.log_message("🔄 Refreshing GA4 API data...")
            try:
                # Force GA4 setup and data load
                if hasattr(self.controller, 'ga_handler') and self.controller.ga_handler:
                    # First try to setup GA4 API
                    success = self.controller.ga_handler.setup_ga4_api()
                    
                    if success:
                        self.log_message("✅ GA4 API re-configured successfully")
                        
                        # Load ALL historical data from GA4 property creation
                        from ..config import get_config
                        config = get_config()
                        property_id = str(config.get('api.google_analytics.property_id'))
                        
                        from datetime import datetime, timedelta
                        end_date = datetime.now()
                        # Start from 2020 to capture all possible GA4 data
                        start_date = datetime(2020, 1, 1)
                        
                        self.log_message(f"📊 Refreshing ALL GA4 data: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
                        self.log_message("🔄 Downloading complete historical dataset...")
                        
                        data = self.controller.ga_handler.load_from_ga4_api(
                            start_date.strftime('%Y-%m-%d'),
                            end_date.strftime('%Y-%m-%d'),
                            property_id
                        )
                        
                        if data is not None and not data.empty:
                            # Update current files
                            self.current_files['google_analytics'] = f"GA4_API_Complete_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}"
                            
                            # Force preview update
                            self.update_preview()
                            self.update_status()
                            self.check_data_availability()
                            
                            self.log_message(f"✅ GA4 API data refreshed: {len(data)} rows (complete historical dataset)")
                            
                            # Calculate and show total period
                            days_loaded = (end_date - start_date).days  
                            self.log_message(f"📈 Complete dataset: {days_loaded} days of historical data")
                            return True
                        else:
                            self.log_message("❌ No data received from GA4 API refresh")
                            return False
                    else:
                        self.log_message("❌ GA4 API setup failed during refresh")
                        return False
                else:
                    self.log_message("❌ GA4 handler not available for refresh")
                    return False
                    
            except Exception as e:
                self.log_message(f"❌ Error refreshing GA4 data: {e}", "ERROR")
                return False
        
        # Run in thread to avoid blocking UI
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
            
            self.log_message("🔧 Starting GA4 auto-configuration...")
            
            if not config.get('api.google_analytics.enabled'):
                self.log_message("ℹ️ GA4 API disabled in config")
                return
            
            # Verifica se la configurazione GA4 è disponibile
            credentials_path = config.get('api.google_analytics.credentials_path')
            property_id = config.get('api.google_analytics.property_id')
            
            self.log_message(f"🔍 Config check - credentials_path: {credentials_path}")
            self.log_message(f"🔍 Config check - property_id: {property_id}")
            
            if not credentials_path or not property_id:
                self.log_message("⚠️ GA4 API configuration incomplete in config.yaml")
                return
            
            if not os.path.exists(credentials_path):
                self.log_message(f"⚠️ GA4 credentials file not found: {credentials_path}")
                return
            
            self.log_message(f"✅ GA4 credentials file found: {credentials_path}")
            
            # Configura automaticamente GA4 API
            if hasattr(self.controller, 'ga_handler') and self.controller.ga_handler:
                self.log_message("🔧 Calling GA4 setup_ga4_api()...")
                success = self.controller.ga_handler.setup_ga4_api()
                
                if success:
                    self.log_message("✅ GA4 API configured automatically from config.yaml")
                    
                    # Auto-carica TUTTI i dati dalla creazione della proprietà GA4
                    end_date = datetime.now()
                    # GA4 è disponibile dal 2020, iniziamo da gennaio 2020 per catturare tutti i dati possibili
                    start_date = datetime(2020, 1, 1)
                    
                    self.log_message(f"📊 Loading ALL GA4 data: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
                    self.log_message("🔄 This may take a moment to download all historical data...")
                    
                    data = self.controller.ga_handler.load_from_ga4_api(
                        start_date.strftime('%Y-%m-%d'),
                        end_date.strftime('%Y-%m-%d'),
                        str(property_id)
                    )
                    
                    if data is not None and not data.empty:
                        # IMPORTANTE: Aggiorna i dati nel controller per il preview
                        self.controller.ga_data = data
                        
                        self.current_files['google_analytics'] = f"GA4_API_Auto_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}"
                        self.btn_analyze.config(state=tk.NORMAL)
                        
                        # Aggiorna la preview
                        self.update_preview()
                        self.update_status()
                        self.check_data_availability()
                        
                        self.log_message(f"✅ GA4 API auto-loaded: {len(data)} rows from complete history (since 2020)")
                        
                        # Calculate total days loaded  
                        days_loaded = (end_date - start_date).days
                        self.log_message(f"📈 Total period: {days_loaded} days of historical data")
                    else:
                        self.log_message("⚠️ No GA4 data received for auto-load")
                else:
                    self.log_message("❌ GA4 API auto-configuration failed")
            else:
                self.log_message("❌ GA4 handler not available")
                self.log_message(f"🔍 Debug - hasattr(self.controller, 'ga_handler'): {hasattr(self.controller, 'ga_handler') if hasattr(self, 'controller') else 'No controller'}")
                if hasattr(self, 'controller') and hasattr(self.controller, 'ga_handler'):
                    self.log_message(f"🔍 Debug - ga_handler: {self.controller.ga_handler}")
                
        except Exception as e:
            self.log_message(f"❌ Error auto-loading GA4 data: {e}", "ERROR")
            import traceback
            self.log_message(f"🔍 Traceback: {traceback.format_exc()}", "ERROR")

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

    def manual_load_ga4_data(self):
        """Carica manualmente i dati GA4 usando la configurazione del config.yaml."""
        try:
            from ..config import get_config
            import tkinter.messagebox as msgbox
            
            # Chiedi conferma all'utente
            result = msgbox.askyesno(
                "Caricamento GA4", 
                "Vuoi caricare i dati GA4 dalla tua proprietà configurata?\n\n"
                "Questo caricherà tutti i dati storici disponibili (dal 2020).\n"
                "L'operazione potrebbe richiedere alcuni minuti."
            )
            
            if not result:
                return
            
            config = get_config()
            
            self.log_message("🔧 Starting manual GA4 data loading...")
            
            if not config.get('api.google_analytics.enabled'):
                self.log_message("⚠️ GA4 API disabled in config")
                msgbox.showerror("GA4 Disabled", "GA4 API is disabled in config.yaml")
                return
            
            # Verifica configurazione GA4
            credentials_path = config.get('api.google_analytics.credentials_path')
            property_id = config.get('api.google_analytics.property_id')
            
            if not credentials_path or not property_id:
                self.log_message("⚠️ GA4 API configuration incomplete in config.yaml")
                msgbox.showerror("GA4 Config", "GA4 API configuration incomplete in config.yaml")
                return
            
            if not os.path.exists(credentials_path):
                self.log_message(f"⚠️ GA4 credentials file not found: {credentials_path}")
                msgbox.showerror("GA4 Credentials", f"GA4 credentials file not found:\n{credentials_path}")
                return
            
            # Configura GA4 API
            if hasattr(self.controller, 'ga_handler') and self.controller.ga_handler:
                self.log_message("🔧 Setting up GA4 API...")
                success = self.controller.ga_handler.setup_ga4_api()
                
                if success:
                    self.log_message("✅ GA4 API configured successfully")
                    
                    # Carica tutti i dati storici
                    end_date = datetime.now()
                    start_date = datetime(2020, 1, 1)  # Dati dal 2020
                    
                    self.log_message(f"📊 Loading GA4 data: {start_date.strftime('%Y-%m-%d')} to {end_date.strftime('%Y-%m-%d')}")
                    self.log_message("🔄 This may take a moment to download all historical data...")
                    
                    # Mostra progress
                    progress_msg = msgbox.showinfo("Loading", "Loading GA4 data...\nThis may take a few minutes.")
                    
                    data = self.controller.ga_handler.load_from_ga4_api(
                        start_date.strftime('%Y-%m-%d'),
                        end_date.strftime('%Y-%m-%d'),
                        str(property_id)
                    )
                    
                    if data is not None and not data.empty:
                        # IMPORTANTE: Aggiorna i dati nel controller per il preview
                        self.controller.ga_data = data
                        
                        self.current_files['google_analytics'] = f"GA4_Manual_{start_date.strftime('%Y%m%d')}_{end_date.strftime('%Y%m%d')}"
                        self.btn_analyze.config(state=tk.NORMAL)
                        
                        # Aggiorna interfaccia
                        self.update_preview()
                        self.update_status()
                        self.check_data_availability()
                        
                        days_loaded = (end_date - start_date).days
                        self.log_message(f"✅ GA4 data loaded manually: {len(data)} rows from {days_loaded} days")
                        
                        msgbox.showinfo("Success", f"GA4 data loaded successfully!\n\n"
                                      f"Rows: {len(data)}\n"
                                      f"Period: {days_loaded} days\n"
                                      f"Property: {property_id}")
                    else:
                        self.log_message("⚠️ No GA4 data received")
                        msgbox.showwarning("No Data", "No GA4 data received for the specified period.")
                else:
                    self.log_message("❌ GA4 API configuration failed")
                    msgbox.showerror("GA4 Error", "GA4 API configuration failed. Check your config.yaml settings.")
            else:
                self.log_message("❌ GA4 handler not available")
                msgbox.showerror("GA4 Error", "GA4 handler not available.")
                
        except Exception as e:
            self.log_message(f"❌ Error loading GA4 data manually: {e}", "ERROR")
            msgbox.showerror("GA4 Error", f"Error loading GA4 data:\n{str(e)}")


def main():
    """Funzione principale per avviare la GUI."""
    try:
        app = MarketingAnalyticsGUI()
        app.run()
    except Exception as e:
        messagebox.showerror("Errore Critico", f"Errore nell'avvio dell'applicazione:\\n{e}")


if __name__ == "__main__":
    main()
