import pandas as pd
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import os
import re
from datetime import datetime
from collections import defaultdict

try:
    from ttkbootstrap import Style
    TTKBOOTSTRAP_AVAILABLE = True
except ImportError:
    TTKBOOTSTRAP_AVAILABLE = False

class AdvancedExclusionTool:
    def __init__(self):
        self.root = tk.Tk()
        
        if TTKBOOTSTRAP_AVAILABLE:
            self.style = Style(theme='flatly')
        
        self.root.title("Basel - Extract/Exclude Tool")
        self.root.geometry("900x850")
        self.root.resizable(True, True)
        
        # Configure background
        self.root.configure(bg='#ecf0f1')
        
        # Data storage
        self.exclusion_files = []
        self.main_files = []
        self.exclusion_columns_selected = []
        self.main_columns_selected = []
        
        # Bind F11 for fullscreen
        self.root.bind('<F11>', self.toggle_fullscreen)
        self.root.bind('<Escape>', self.exit_fullscreen)
        self.is_fullscreen = False
        
        self.setup_ui()
    
    def toggle_fullscreen(self, event=None):
        """Toggle fullscreen mode"""
        self.is_fullscreen = not self.is_fullscreen
        self.root.attributes('-fullscreen', self.is_fullscreen)
        return "break"
    
    def exit_fullscreen(self, event=None):
        """Exit fullscreen mode"""
        if self.is_fullscreen:
            self.is_fullscreen = False
            self.root.attributes('-fullscreen', False)
        return "break"
    
    def setup_ui(self):
        # Create canvas for scrolling
        canvas = tk.Canvas(self.root, bg='#ecf0f1', highlightthickness=0)
        scrollbar = ttk.Scrollbar(self.root, orient="vertical", command=canvas.yview)
        
        # Scrollable frame
        scrollable_frame = tk.Frame(canvas, bg='#ecf0f1')
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="n", width=canvas.winfo_reqwidth())
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # Make canvas width bind to window width
        def on_canvas_configure(event):
            canvas.itemconfig(canvas.find_withtag("all")[0], width=event.width)
        canvas.bind('<Configure>', on_canvas_configure)
        
        # Mouse wheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        # Main container - CENTERED with max width
        main_container = tk.Frame(scrollable_frame, bg='#ecf0f1')
        main_container.pack(fill="both", expand=True, padx=12, pady=12)
        
        # Header section
        header_frame = tk.Frame(main_container, bg='#2c3e50', relief="flat")
        header_frame.pack(fill="x", pady=(0, 10))
        
        header_content = tk.Frame(header_frame, bg='#2c3e50')
        header_content.pack(pady=10, padx=15)
        
        # App icon
        app_icon = tk.Label(header_content, text="🔍", font=("Segoe UI", 24), 
                           bg='#2c3e50', fg='#ffffff')
        app_icon.pack()
        
        # Title
        title = tk.Label(header_content, 
                        text="Basel - Extract/Exclude Tool", 
                        font=("Segoe UI", 16, "bold"),
                        bg='#2c3e50', fg='#ffffff')
        title.pack(pady=(5, 0))
        
        # Subtitle
        subtitle = tk.Label(header_content, 
                           text="Remove records from main files based on exclusion lists", 
                           font=("Segoe UI", 8),
                           bg='#2c3e50', fg='#ecf0f1')
        subtitle.pack(pady=(3, 0))
        
        # Content area
        content_frame = tk.Frame(main_container, bg='#ecf0f1')
        content_frame.pack(fill="both", expand=True)
        
        # Step 1: Exclusion Files
        self.create_step_card(content_frame, 
                             "1️⃣", "Select Exclusion Lists",
                             "Choose files containing records to exclude",
                             "#e74c3c",
                             self.select_exclusion_files,
                             "excl_label")
        
        # Step 2: Main Files
        self.create_step_card(content_frame,
                             "2️⃣", "Select Main Files to Clean",
                             "Choose files to remove records from",
                             "#3498db",
                             self.select_main_files,
                             "main_label")
        
        # Step 3: Column Configuration
        self.create_step_card(content_frame,
                             "3️⃣", "Configure Comparison Columns",
                             "Select which columns to use for matching",
                             "#9b59b6",
                             self.configure_columns,
                             "column_config_label")
        
        # Step 4: Processing Options
        options_card = tk.Frame(content_frame, bg='#ffffff', relief="solid", 
                               borderwidth=1)
        options_card.pack(fill="x", pady=5)
        
        # Accent bar
        accent = tk.Frame(options_card, bg='#f39c12', height=3)
        accent.pack(fill="x")
        
        # Card content
        opt_content = tk.Frame(options_card, bg='#ffffff')
        opt_content.pack(fill="both", expand=True, padx=12, pady=8)
        
        # Icon and title row
        header_row = tk.Frame(opt_content, bg='#ffffff')
        header_row.pack(fill="x", pady=(0, 6))
        
        icon_bg = tk.Frame(header_row, bg='#f39c12', width=40, height=40)
        icon_bg.pack(side="left", padx=(0, 10))
        icon_bg.pack_propagate(False)
        
        icon_label = tk.Label(icon_bg, text="4️⃣", font=("Segoe UI", 18),
                             bg='#f39c12', fg='#ffffff')
        icon_label.place(relx=0.5, rely=0.5, anchor="center")
        
        text_frame = tk.Frame(header_row, bg='#ffffff')
        text_frame.pack(side="left", fill="both", expand=True)
        
        tk.Label(text_frame, text="Processing Options",
                font=("Segoe UI", 10, "bold"),
                bg='#ffffff', fg='#2c3e50', anchor="w").pack(fill="x")
        
        tk.Label(text_frame, text="Configure how records should be processed",
                font=("Segoe UI", 8),
                bg='#ffffff', fg='#7f8c8d', anchor="w").pack(fill="x", pady=(2, 0))
        
        # Options checkboxes
        self.extract_var = tk.BooleanVar(value=True)
        self.soft_delete_var = tk.BooleanVar(value=False)
        self.generate_summary_var = tk.BooleanVar(value=True)
        
        cb_frame = tk.Frame(opt_content, bg='#ffffff')
        cb_frame.pack(fill="x", pady=(3, 0))
        
        tk.Checkbutton(cb_frame, text="📤 Extract excluded records to separate file", 
                      variable=self.extract_var, font=("Segoe UI", 8),
                      bg='#ffffff', activebackground='#ffffff').pack(anchor='w', pady=1)
        tk.Checkbutton(cb_frame, text="🔖 Soft delete (mark instead of remove)", 
                      variable=self.soft_delete_var, font=("Segoe UI", 8),
                      bg='#ffffff', activebackground='#ffffff').pack(anchor='w', pady=1)
        tk.Checkbutton(cb_frame, text="📊 Generate summary report", 
                      variable=self.generate_summary_var, font=("Segoe UI", 8),
                      bg='#ffffff', activebackground='#ffffff').pack(anchor='w', pady=1)
        
        # Progress section
        progress_frame = tk.Frame(content_frame, bg='#ffffff', relief="solid", borderwidth=1)
        progress_frame.pack(fill="x", pady=(8, 5), ipady=8, ipadx=10)
        
        self.progress_label = tk.Label(progress_frame, text="Ready to process", 
                                       font=("Segoe UI", 8), bg='#ffffff', fg='#7f8c8d')
        self.progress_label.pack(pady=(0, 4))
        
        self.progress_bar = ttk.Progressbar(progress_frame, mode='determinate')
        self.progress_bar.pack(fill="x", padx=10)
        
        # Action Buttons
        action_frame = tk.Frame(content_frame, bg='#ecf0f1')
        action_frame.pack(pady=10, fill='x')

        # inner container centered
        btn_container = tk.Frame(action_frame, bg='#ecf0f1')
        btn_container.pack(anchor='center')

        start_btn = tk.Button(
            btn_container,
            text="▶️  Start Processing",
            command=self.start_processing,
            font=("Segoe UI", 9, "bold"),
            bg='#2ecc71', fg='#ffffff',
            relief="flat", borderwidth=0,
            width=18, height=1,
            padx=5, pady=2,
            cursor="hand2",
            activebackground='#27ae60',
            activeforeground='#ffffff'
        )
        start_btn.pack(side="left", padx=5)

        exit_btn = tk.Button(
            btn_container,
            text="❌  Exit",
            command=self.root.quit,
            font=("Segoe UI", 9, "bold"),
            bg='#c0392b', fg='#ffffff',
            relief="flat", borderwidth=0,
            width=12, height=1,
            padx=5, pady=2,
            cursor="hand2",
            activebackground='#a93226',
            activeforeground='#ffffff'
        )
        exit_btn.pack(side="left", padx=5)
        
        # Footer
        footer_frame = tk.Frame(content_frame, bg='#2c3e50', relief="flat")
        footer_frame.pack(pady=(8, 0))
        
        copyright_content = tk.Frame(footer_frame, bg='#2c3e50')
        copyright_content.pack(padx=15, pady=6)
        
        footer = tk.Label(copyright_content, 
                         text="© 2025 Basel Hassan", 
                         font=("Segoe UI", 7, "bold"),
                         bg='#2c3e50', fg='#ffffff')
        footer.pack(side="left")
        
        
        
        
        
        # Pack canvas and scrollbar
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
    
    def create_step_card(self, parent, icon, title, description, color, command, label_attr):
        """Create a styled step card"""
        card = tk.Frame(parent, bg='#ffffff', relief="solid", borderwidth=1)
        card.pack(fill="x", pady=5)
        
        # Accent bar
        accent = tk.Frame(card, bg=color, height=3)
        accent.pack(fill="x")
        
        # Card content
        content = tk.Frame(card, bg='#ffffff')
        content.pack(fill="both", expand=True, padx=12, pady=8)
        
        # Icon
        icon_bg = tk.Frame(content, bg=color, width=40, height=40)
        icon_bg.pack(side="left", padx=(0, 10))
        icon_bg.pack_propagate(False)
        
        icon_label = tk.Label(icon_bg, text=icon, font=("Segoe UI", 18),
                             bg=color, fg='#ffffff')
        icon_label.place(relx=0.5, rely=0.5, anchor="center")
        
        # Text and button
        text_frame = tk.Frame(content, bg='#ffffff')
        text_frame.pack(side="left", fill="both", expand=True)
        
        tk.Label(text_frame, text=title,
                font=("Segoe UI", 10, "bold"),
                bg='#ffffff', fg='#2c3e50', anchor="w").pack(fill="x")
        
        tk.Label(text_frame, text=description,
                font=("Segoe UI", 8),
                bg='#ffffff', fg='#7f8c8d', anchor="w").pack(fill="x", pady=(2, 5))
        
        # Status label
        status_label = tk.Label(text_frame, text="Not selected",
                               font=("Segoe UI", 7, "italic"),
                               bg='#ffffff', fg='#95a5a6', anchor="w")
        status_label.pack(fill="x", pady=(0, 5))
        setattr(self, label_attr, status_label)
        
        # Button
        launch_btn = tk.Button(text_frame, text=f"Select Files →",
                              command=command,
                              font=("Segoe UI", 8, "bold"),
                              bg=color, fg='#ffffff',
                              relief="flat", borderwidth=0,
                              padx=12, pady=5,
                              cursor="hand2",
                              activebackground=self.darken_color(color),
                              activeforeground='#ffffff')
        launch_btn.pack(anchor="w")
    
    def darken_color(self, hex_color):
        """Darken a hex color by 20%"""
        hex_color = hex_color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        r, g, b = int(r * 0.8), int(g * 0.8), int(b * 0.8)
        return f'#{r:02x}{g:02x}{b:02x}'
    
    def select_exclusion_files(self):
        files = filedialog.askopenfilenames(
            title="Select Exclusion Lists (Hold Ctrl for multiple)",
            filetypes=[("CSV and Excel", "*.csv *.xlsx *.xls"), ("All files", "*.*")]
        )
        if files:
            self.exclusion_files = list(files)
            self.excl_label.config(text=f"✅ {len(files)} file(s) selected", fg="#2ecc71")
            if hasattr(self, 'column_config_label'):
                self.column_config_label.config(text="Not configured", fg="#95a5a6")
    
    def select_main_files(self):
        files = filedialog.askopenfilenames(
            title="Select Main Files to Clean (Hold Ctrl for multiple)",
            filetypes=[("CSV and Excel", "*.csv *.xlsx *.xls"), ("All files", "*.*")]
        )
        if files:
            self.main_files = list(files)
            self.main_label.config(text=f"✅ {len(files)} file(s) selected", fg="#2ecc71")
            if hasattr(self, 'column_config_label'):
                self.column_config_label.config(text="Not configured", fg="#95a5a6")
    
    def configure_columns(self):
        if not self.exclusion_files:
            messagebox.showwarning("No Files", "Please select exclusion files first!")
            return
        if not self.main_files:
            messagebox.showwarning("No Files", "Please select main files first!")
            return
        
        try:
            # Exclusion file headers
            excl_file = self.exclusion_files[0]
            ext = os.path.splitext(excl_file)[1].lower()
            if ext in ['.xlsx', '.xls']:
                excl_df = pd.read_excel(excl_file, nrows=0)
            else:
                excl_df = pd.read_csv(excl_file, nrows=0, encoding_errors='ignore')
            excl_headers = list(excl_df.columns)
            
            # Main file headers
            main_file = self.main_files[0]
            ext = os.path.splitext(main_file)[1].lower()
            if ext in ['.xlsx', '.xls']:
                main_df = pd.read_excel(main_file, nrows=0)
            else:
                main_df = pd.read_csv(main_file, nrows=0, encoding_errors='ignore')
            main_headers = list(main_df.columns)
            
            self.show_column_config_window(excl_headers, main_headers)
            
        except Exception as e:
            messagebox.showerror("Error", f"Error reading file headers:\n{e}")
    
    def show_column_config_window(self, excl_headers, main_headers):
        config_win = tk.Toplevel(self.root)
        config_win.title("Configure Comparison Columns")
        config_win.geometry("900x650")
        config_win.resizable(True, True)
        config_win.transient(self.root)
        config_win.grab_set()
        config_win.configure(bg='#f5f6fa')
        
        # Main container
        main_frame = tk.Frame(config_win, bg='#f5f6fa')
        main_frame.pack(fill="both", expand=True, padx=20, pady=20)
        
        # Header
        header_frame = tk.Frame(main_frame, bg='#f5f6fa')
        header_frame.pack(pady=(0, 15))
        
        icon = tk.Label(header_frame, text="⚙️", font=("Segoe UI", 36), bg='#f5f6fa')
        icon.pack()
        
        title = tk.Label(main_frame, text="Configure Comparison Columns", 
                        font=("Segoe UI", 16, "bold"), bg='#f5f6fa')
        title.pack(pady=(6, 4))
        
        subtitle = tk.Label(main_frame, 
                           text="Select columns to use for matching records between files",
                           font=("Segoe UI", 9), bg='#f5f6fa', fg='#7f8c8d')
        subtitle.pack(pady=(0, 15))
        
        # Columns container
        cols_container = tk.Frame(main_frame, bg='#f5f6fa')
        cols_container.pack(fill="both", expand=True, pady=(0, 15))
        
        # Left: Exclusion columns
        left_card = tk.Frame(cols_container, bg='#ffffff', relief="solid", borderwidth=1)
        left_card.pack(side="left", fill="both", expand=True, padx=(0, 8))
        
        left_accent = tk.Frame(left_card, bg='#e74c3c', height=3)
        left_accent.pack(fill="x")
        
        left_header = tk.Frame(left_card, bg='#ffffff')
        left_header.pack(fill="x", padx=12, pady=12)
        
        tk.Label(left_header, text="Exclusion List Columns",
                font=("Segoe UI", 12, "bold"), bg='#ffffff', fg='#2c3e50').pack(anchor="w")
        tk.Label(left_header, text="Select column(s) to use for matching",
                font=("Segoe UI", 8), bg='#ffffff', fg='#7f8c8d').pack(anchor="w", pady=(2, 0))
        
        excl_canvas = tk.Canvas(left_card, bg='#ffffff', highlightthickness=0)
        excl_scrollbar = ttk.Scrollbar(left_card, orient="vertical", command=excl_canvas.yview)
        excl_scrollable = tk.Frame(excl_canvas, bg='#ffffff')
        
        excl_scrollable.bind("<Configure>", lambda e: excl_canvas.configure(scrollregion=excl_canvas.bbox("all")))
        excl_canvas.create_window((0, 0), window=excl_scrollable, anchor="nw")
        excl_canvas.configure(yscrollcommand=excl_scrollbar.set)
        
        excl_canvas.pack(side="left", fill="both", expand=True, padx=8, pady=(0, 8))
        excl_scrollbar.pack(side="right", fill="y", pady=(0, 8))
        
        excl_vars = {}
        for col in excl_headers:
            var = tk.BooleanVar()
            cb = tk.Checkbutton(excl_scrollable, text=col, variable=var, 
                              font=("Segoe UI", 8), bg='#ffffff', activebackground='#ffffff')
            cb.pack(anchor='w', pady=2, padx=4)
            excl_vars[col] = var
        
        # Right: Main columns
        right_card = tk.Frame(cols_container, bg='#ffffff', relief="solid", borderwidth=1)
        right_card.pack(side="right", fill="both", expand=True, padx=(8, 0))
        
        right_accent = tk.Frame(right_card, bg='#3498db', height=3)
        right_accent.pack(fill="x")
        
        right_header = tk.Frame(right_card, bg='#ffffff')
        right_header.pack(fill="x", padx=12, pady=12)
        
        tk.Label(right_header, text="Main File Columns",
                font=("Segoe UI", 12, "bold"), bg='#ffffff', fg='#2c3e50').pack(anchor="w")
        tk.Label(right_header, text="Select column(s) to compare against",
                font=("Segoe UI", 8), bg='#ffffff', fg='#7f8c8d').pack(anchor="w", pady=(2, 0))
        
        main_canvas = tk.Canvas(right_card, bg='#ffffff', highlightthickness=0)
        main_scrollbar = ttk.Scrollbar(right_card, orient="vertical", command=main_canvas.yview)
        main_scrollable = tk.Frame(main_canvas, bg='#ffffff')
        
        main_scrollable.bind("<Configure>", lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all")))
        main_canvas.create_window((0, 0), window=main_scrollable, anchor="nw")
        main_canvas.configure(yscrollcommand=main_scrollbar.set)
        
        main_canvas.pack(side="left", fill="both", expand=True, padx=8, pady=(0, 8))
        main_scrollbar.pack(side="right", fill="y", pady=(0, 8))
        
        main_vars = {}
        for col in main_headers:
            var = tk.BooleanVar()
            cb = tk.Checkbutton(main_scrollable, text=col, variable=var, 
                              font=("Segoe UI", 8), bg='#ffffff', activebackground='#ffffff')
            cb.pack(anchor='w', pady=2, padx=4)
            main_vars[col] = var
        
        # Buttons
        btn_frame = tk.Frame(main_frame, bg='#f5f6fa')
        btn_frame.pack(pady=(8, 0))
        
        def save_config():
            excl_selected = [col for col, var in excl_vars.items() if var.get()]
            main_selected = [col for col, var in main_vars.items() if var.get()]
            
            if not excl_selected or not main_selected:
                messagebox.showwarning("No Selection", "Please select at least one column from each side!")
                return
            
            self.exclusion_columns_selected = excl_selected
            self.main_columns_selected = main_selected
            
            self.column_config_label.config(
                text=f"✅ Configured: {len(excl_selected)} exclusion col(s) ↔ {len(main_selected)} main col(s)", 
                fg="#2ecc71"
            )
            config_win.destroy()
        
        tk.Button(btn_frame, text="✓ Confirm Selection", command=save_config,
                 bg='#2ecc71', fg='#ffffff', font=("Segoe UI", 10, "bold"),
                 relief="flat", padx=20, pady=8, cursor="hand2",
                 activebackground='#27ae60').pack(side="left", padx=4)
        
        tk.Button(btn_frame, text="✗ Cancel", command=config_win.destroy,
                 bg='#95a5a6', fg='#ffffff', font=("Segoe UI", 10, "bold"),
                 relief="flat", padx=20, pady=8, cursor="hand2",
                 activebackground='#7f8c8d').pack(side="left", padx=4)
        
        # Center window
        config_win.update_idletasks()
        x = (config_win.winfo_screenwidth() // 4) - (config_win.winfo_width() // 4)
        y = (config_win.winfo_screenheight() // 4) - (config_win.winfo_height() // 4)
        config_win.geometry(f"+{x}+{y}")
    
    def normalize_value(self, val):
        """Normalize string for comparison."""
        if pd.isna(val):
            return ""
        return str(val).strip().lower()
    
    def start_processing(self):
        if not self.exclusion_files:
            messagebox.showwarning("Missing Data", "Please select exclusion files!")
            return
        if not self.main_files:
            messagebox.showwarning("Missing Data", "Please select main files!")
            return
        if not self.exclusion_columns_selected or not self.main_columns_selected:
            messagebox.showwarning("Not Configured", "Please configure comparison columns!")
            return
        
        try:
            self.progress_bar['value'] = 0
            self.progress_label.config(text="Loading exclusion lists...")
            self.root.update()
            
            # Build exclusion set with column tracking
            excluded_records = defaultdict(set)
            
            for excl_file in self.exclusion_files:
                ext = os.path.splitext(excl_file)[1].lower()
                if ext in ['.xlsx', '.xls']:
                    excl_df = pd.read_excel(excl_file, dtype=str)
                else:
                    excl_df = pd.read_csv(excl_file, dtype=str, encoding_errors='ignore')
                
                for col in self.exclusion_columns_selected:
                    if col in excl_df.columns:
                        values = excl_df[col].apply(self.normalize_value).dropna()
                        excluded_records[col].update(values)
            
            # Process main files
            total_files = len(self.main_files)
            files_processed = 0
            total_removed = 0
            total_remaining = 0
            all_excluded = []
            summary_data = []
            start_time = datetime.now()
            
            for idx, main_file in enumerate(self.main_files):
                self.progress_label.config(text=f"Processing file {idx+1} of {total_files}...")
                self.progress_bar['value'] = (idx / total_files) * 100
                self.root.update()
                
                try:
                    ext = os.path.splitext(main_file)[1].lower()
                    if ext in ['.xlsx', '.xls']:
                        df = pd.read_excel(main_file, dtype=str)
                    else:
                        df = pd.read_csv(main_file, dtype=str, encoding_errors='ignore')
                    
                    original_count = len(df)
                    exclude_mask = pd.Series([False] * len(df))
                    exclusion_reasons = [[] for _ in range(len(df))]
                    
                    # Track which columns matched for each record
                    for main_col in self.main_columns_selected:
                        if main_col in df.columns:
                            for excl_col, excl_set in excluded_records.items():
                                normalized = df[main_col].apply(self.normalize_value)
                                matches = normalized.isin(excl_set)
                                
                                for i, is_match in enumerate(matches):
                                    if is_match:
                                        exclude_mask.iloc[i] = True
                                        reason = f"{main_col} matched {excl_col}"
                                        if reason not in exclusion_reasons[i]:
                                            exclusion_reasons[i].append(reason)
                    
                    removed_count = exclude_mask.sum()
                    
                    if self.soft_delete_var.get():
                        df['Excluded'] = exclude_mask.map({True: 'Yes', False: 'No'})
                        df['Exclusion_Reason'] = ['; '.join(reasons) if reasons else '' for reasons in exclusion_reasons]
                        filtered_df = df
                    else:
                        if self.extract_var.get() and removed_count > 0:
                            excluded_df = df[exclude_mask].copy()
                            excluded_df['Source_File'] = os.path.basename(main_file)
                            # Add exclusion reason column
                            excluded_df['Exclusion_Reason'] = [
                                '; '.join(exclusion_reasons[i]) 
                                for i in excluded_df.index
                            ]
                            all_excluded.append(excluded_df)
                        filtered_df = df[~exclude_mask].copy()
                    
                    total_removed += removed_count
                    total_remaining += len(filtered_df)
                    
                    # Save
                    output_folder = os.path.join(os.path.dirname(main_file), "Filtered")
                    os.makedirs(output_folder, exist_ok=True)
                    
                    base_name = os.path.splitext(os.path.basename(main_file))[0]
                    output_file = os.path.join(output_folder, f"{base_name}_filtered.csv")
                    filtered_df.to_csv(output_file, index=False)
                    
                    files_processed += 1
                    
                    if self.generate_summary_var.get():
                        summary_data.append({
                            'File Name': os.path.basename(main_file),
                            'Total Records': original_count,
                            'Excluded': removed_count,
                            'Remaining': len(filtered_df),
                            'Exclusion Columns': ', '.join(self.exclusion_columns_selected),
                            'Main Columns': ', '.join(self.main_columns_selected)
                        })
                    
                except Exception as e:
                    messagebox.showwarning("Error", f"Error processing {os.path.basename(main_file)}:\n{e}")
                    continue
            
            # Save extracted records with exclusion reasons
            extracted_file = None
            if self.extract_var.get() and all_excluded:
                combined = pd.concat(all_excluded, ignore_index=True)
                excluded_folder = os.path.join(os.path.dirname(self.main_files[0]), "Excluded_Records")
                os.makedirs(excluded_folder, exist_ok=True)
                timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
                extracted_file = os.path.join(excluded_folder, f"Excluded_{timestamp}.csv")
                combined.to_csv(extracted_file, index=False)
            
            # Save summary
            summary_file = None
            if self.generate_summary_var.get() and summary_data:
                summary_df = pd.DataFrame(summary_data)
                summary_folder = os.path.join(os.path.dirname(self.main_files[0]), "Filtered")
                timestamp = datetime.now().strftime("%Y-%m-%d_%H%M")
                summary_file = os.path.join(summary_folder, f"Exclusion_Summary_{timestamp}.csv")
                summary_df.to_csv(summary_file, index=False)
            
            self.progress_bar['value'] = 100
            self.progress_label.config(text="✅ Processing complete!")
            
            total_time = (datetime.now() - start_time).total_seconds()
            
            # Show completion dialog
            self.show_completion_dialog(files_processed, total_files, total_removed, 
                                       total_remaining, total_time, summary_file, extracted_file)
            
        except Exception as e:
            messagebox.showerror("Error", f"Processing error:\n{e}")
            self.progress_label.config(text="❌ Error occurred")
    
    def show_completion_dialog(self, files_processed, total_files, total_removed, 
                               total_remaining, total_time, summary_file, extracted_file):
        """Show styled completion dialog"""
        completion = tk.Toplevel(self.root)
        completion.title("Processing Complete")
        completion.geometry("600x550")
        completion.resizable(False, False)
        completion.transient(self.root)
        completion.grab_set()
        completion.configure(bg='#f5f6fa')
        
        main_frame = tk.Frame(completion, bg='#f5f6fa')
        main_frame.pack(fill="both", expand=True, padx=30, pady=25)
        
        # Success icon
        icon = tk.Label(main_frame, text="✅", font=("Segoe UI", 56), bg='#f5f6fa')
        icon.pack()
        
        # Title
        title = tk.Label(main_frame, text="Processing Complete!", 
                        font=("Segoe UI", 18, "bold"), bg='#f5f6fa', fg='#2c3e50')
        title.pack(pady=(12, 4))
        
        subtitle = tk.Label(main_frame, 
                           text="All files have been processed successfully",
                           font=("Segoe UI", 9), bg='#f5f6fa', fg='#7f8c8d')
        subtitle.pack(pady=(0, 20))
        
        # Stats card
        stats_card = tk.Frame(main_frame, bg='#ffffff', relief="solid", borderwidth=1)
        stats_card.pack(fill="x", pady=(0, 12), ipady=15, ipadx=20)
        
        stats_data = [
            ("📁 Files Processed", f"{files_processed} of {total_files}"),
            ("🗑️ Records Excluded", f"{total_removed:,}"),
            ("✅ Records Remaining", f"{total_remaining:,}"),
            ("⏱️ Time Taken", f"{round(total_time, 1)}s")
        ]
        
        for label, value in stats_data:
            row = tk.Frame(stats_card, bg='#ffffff')
            row.pack(fill="x", pady=4)
            
            tk.Label(row, text=label, font=("Segoe UI", 9), 
                    bg='#ffffff', fg='#7f8c8d', anchor="w", width=18).pack(side="left")
            tk.Label(row, text=value, font=("Segoe UI", 10, "bold"), 
                    bg='#ffffff', fg='#2c3e50', anchor="e").pack(side="right")
        
        # Output files info
        if summary_file or extracted_file:
            info_card = tk.Frame(main_frame, bg='#e8f4f8', relief="solid", borderwidth=1)
            info_card.pack(fill="x", pady=(8, 12), ipady=12, ipadx=15)
            
            tk.Label(info_card, text="📂 Output Files Created:", 
                    font=("Segoe UI", 9, "bold"), bg='#e8f4f8', fg='#2c3e50').pack(anchor="w")
            
            if summary_file:
                tk.Label(info_card, text=f"• Summary: {os.path.basename(summary_file)}", 
                        font=("Segoe UI", 8), bg='#e8f4f8', fg='#34495e').pack(anchor="w", pady=(4, 2))
            
            if extracted_file:
                tk.Label(info_card, text=f"• Excluded Records: {os.path.basename(extracted_file)}", 
                        font=("Segoe UI", 8), bg='#e8f4f8', fg='#34495e').pack(anchor="w", pady=(2, 0))
            
            tk.Label(info_card, text="✓ Filtered files saved in 'Filtered' folders", 
                    font=("Segoe UI", 8, "italic"), bg='#e8f4f8', fg='#7f8c8d').pack(anchor="w", pady=(6, 0))
        
        # Close button
        tk.Button(main_frame, text="Close", command=completion.destroy,
                 font=("Segoe UI", 10, "bold"), bg='#3498db', fg='#ffffff',
                 relief="flat", padx=35, pady=10, cursor="hand2",
                 activebackground='#2980b9', activeforeground='#ffffff').pack(pady=(12, 0))
        
        # Center window
        completion.update_idletasks()
        x = (completion.winfo_screenwidth() // 2) - (completion.winfo_width() // 2)
        y = (completion.winfo_screenheight() // 2) - (completion.winfo_height() // 2)
        completion.geometry(f"+{x}+{y}")
    
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = AdvancedExclusionTool()
    app.run()