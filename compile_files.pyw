# Basel_combine_files_enhanced.py
import os
import re
import pandas as pd
import tkinter as tk
from tkinter import messagebox, filedialog
from tkinter import StringVar, BooleanVar
from ttkbootstrap import Style
from tkinter import ttk
import threading

# ------------------------------
# Utility / mapping functions (same as formatting script)
# ------------------------------
def find_matching_column(col_name):
    col_name_lower = col_name.lower()
    if re.search(r'first.*name|name.*first', col_name_lower):
        return 'First Name'
    if re.search(r'last.*name|name.*last', col_name_lower):
        return 'Last Name'
    if re.search(r'list.*name', col_name_lower):
        return 'List Name'
    if re.search(r'zip|postal|zp', col_name_lower):
        return 'Zip'
    if re.search(r'city', col_name_lower):
        return 'City'
    if re.search(r'state', col_name_lower):
        return 'State'
    if re.search(r'phone|\bph\b|mobile|landline|cell', col_name_lower):
        return 'Phone'
    if re.search(r'name', col_name_lower) and not re.search(r'full', col_name_lower):
        return 'First Name'
    if re.search(r'owner', col_name_lower) and re.search(r'name|first|last', col_name_lower) and not re.search(r'full', col_name_lower):
        return 'First Name'
    if re.search(r'address|street|addr|line.*1|line_1|first.*line', col_name_lower):
        return 'Address'
    return None

def get_column_priority(col_name, match_type):
    col_lower = col_name.lower().strip()
    col_clean = col_lower.replace('_', ' ').replace('-', ' ')
    score = 100
    
    if 'mailing' in col_lower:
        return 10
    
    if 'recipient' in col_lower and match_type in ['Address','City','State','Zip']:
        score = 40
    
    if col_clean == 'first name' and match_type == 'First Name':
        return 300
    if col_clean == 'last name' and match_type == 'Last Name':
        return 300
    
    if 'property' in col_lower and match_type in ['Address','City','State','Zip']:
        score += 100
    
    if 'owner' in col_lower and match_type in ['First Name','Last Name']:
        score += 50
    if 'associated' in col_lower:
        score += 30
    if match_type == 'First Name' and 'first' in col_lower:
        score += 20
    if match_type == 'Last Name' and 'last' in col_lower:
        score += 20
    if match_type == 'Address' and ('street' in col_lower or 'line' in col_lower):
        score += 25
    return score

def get_auto_mappings(df):
    standard_cols = ['First Name','Last Name','Address','City','State','Zip','Phone','List Name']
    column_priorities = {c:{} for c in standard_cols}
    for col in df.columns:
        match = find_matching_column(col)
        if match and match in standard_cols:
            priority = get_column_priority(col, match)
            if match not in column_priorities or priority > column_priorities[match].get('priority',0):
                column_priorities[match] = {'column':col,'priority':priority}
    mappings = {}
    for standard_name, info in column_priorities.items():
        mappings[standard_name] = info.get('column') if 'column' in info else None
    return mappings

# ------------------------------
# Quick popup for unknown columns (Auto Mode)
# ------------------------------
class UnknownColumnDialog(tk.Toplevel):
    def __init__(self, parent, column_name, file_name):
        super().__init__(parent)
        self.result = None
        
        self.title("Unknown Column Found")
        self.geometry("500x250")
        self.transient(parent)
        self.grab_set()
        self.focus_force()
        self.protocol("WM_DELETE_WINDOW", self.on_no)
        
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        ttk.Label(main_frame, text="⚠️ New or Unexpected Column", 
                 font=("Helvetica", 14, "bold")).pack(pady=(0, 15))
        
        ttk.Label(main_frame, 
                 text=f"Found in file: {file_name}", 
                 font=("Helvetica", 10)).pack(pady=(0, 10))
        
        ttk.Label(main_frame, 
                 text=f"Column: '{column_name}'", 
                 font=("Helvetica", 11, "bold"),
                 foreground="blue").pack(pady=(0, 20))
        
        ttk.Label(main_frame, 
                 text="Do you want to include this column in the main file?",
                 font=("Helvetica", 10)).pack(pady=(0, 5))
        
        ttk.Label(main_frame, 
                 text="(Similar columns in other files will be included automatically)",
                 font=("Helvetica", 9),
                 foreground="gray").pack(pady=(0, 20))
        
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack()
        
        ttk.Button(btn_frame, text="Yes, Include", 
                  bootstyle="success", 
                  command=self.on_yes,
                  width=15).grid(row=0, column=0, padx=10)
        
        ttk.Button(btn_frame, text="No, Ignore", 
                  bootstyle="danger", 
                  command=self.on_no,
                  width=15).grid(row=0, column=1, padx=10)
        
        self.wait_window()
    
    def on_yes(self):
        self.result = 'include'
        self.destroy()
    
    def on_no(self):
        self.result = 'ignore'
        self.destroy()

# ------------------------------
# Mapping Customizer (Manual Mode) - Matches formatting script
# ------------------------------
class MappingCustomizerForCombine(tk.Toplevel):
    def __init__(self, parent, file_name, mappings, df, custom_columns=None, column_settings=None):
        super().__init__(parent)
        self.parent = parent
        self.file_name = file_name
        self.mappings = mappings.copy()
        self.df = df
        self.custom_columns = custom_columns.copy() if custom_columns else []
        self.column_settings = column_settings.copy() if column_settings else {}
        self.result = None

        self.title(f"Customize Mappings - {file_name}")
        self.geometry("900x700")
        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)

        container = ttk.Frame(self, padding=12)
        container.pack(fill="both", expand=True)

        ttk.Label(container, text=f"Customize column mappings for: {file_name}", 
                 font=("Helvetica", 12, "bold")).pack(anchor="w", pady=(0,8))

        canvas = tk.Canvas(container, highlightthickness=0)
        vsb = ttk.Scrollbar(container, orient="vertical", command=canvas.yview)
        self.inner = ttk.Frame(canvas)
        self.inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0), window=self.inner, anchor="nw")
        canvas.configure(yscrollcommand=vsb.set)

        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        def _bind_mousewheel(event):
            canvas.bind_all("<MouseWheel>", _on_mousewheel)
        def _unbind_mousewheel(event):
            canvas.unbind_all("<MouseWheel>")

        canvas.bind('<Enter>', _bind_mousewheel)
        canvas.bind('<Leave>', _unbind_mousewheel)

        canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        all_columns = list(self.df.columns)
        self.non_phone_columns = all_columns

        # Header row
        self.current_row = 0
        ttk.Label(self.inner, text="Enable", width=8, font=("Helvetica", 9, "bold")).grid(row=self.current_row, column=0, sticky="w", padx=6, pady=4)
        ttk.Label(self.inner, text="Output Name", width=18, font=("Helvetica", 9, "bold")).grid(row=self.current_row, column=1, sticky="w", padx=6, pady=4)
        ttk.Label(self.inner, text="Source Column", width=50, font=("Helvetica", 9, "bold")).grid(row=self.current_row, column=2, sticky="w", padx=6, pady=4)
        self.current_row += 1
        
        fields = ['First Name','Last Name','Address','City','State','Zip','Phone','List Name']
        self.vars = {}
        self.name_vars = {}
        self.enable_vars = {}
        
        for field in fields:
            enable_var = BooleanVar(value=self.column_settings.get(field, {}).get('enabled', True))
            chk = ttk.Checkbutton(self.inner, variable=enable_var)
            chk.grid(row=self.current_row, column=0, sticky="w", padx=6, pady=6)
            self.enable_vars[field] = enable_var
            
            name_var = StringVar(value=self.column_settings.get(field, {}).get('output_name', field))
            entry = ttk.Entry(self.inner, textvariable=name_var, width=20)
            entry.grid(row=self.current_row, column=1, sticky="w", padx=6, pady=6)
            self.name_vars[field] = name_var
            
            var = StringVar()
            comb = ttk.Combobox(self.inner, textvariable=var, state="readonly", width=50)
            comb['values'] = ["(none)"] + self.non_phone_columns
            cur = self.mappings.get(field)
            comb.set(cur if cur in self.non_phone_columns else "(none)")
            comb.grid(row=self.current_row, column=2, sticky="w", padx=6, pady=6)
            self.vars[field] = var
            self.current_row += 1
        
        self.separator1 = ttk.Separator(self.inner, orient='horizontal')
        self.separator1.grid(row=self.current_row, column=0, columnspan=4, sticky="ew", padx=6, pady=12)
        self.current_row += 1
        
        ttk.Label(self.inner, text="Custom Columns:", font=("Helvetica",10,"bold")).grid(row=self.current_row, column=0, columnspan=3, sticky="w", padx=6, pady=(8,4))
        self.current_row += 1
        
        self.custom_start_row = self.current_row
        self.custom_column_widgets = []
        
        for col_name in self.custom_columns:
            self._add_custom_column_row(col_name)
        
        self.add_button_row = self.custom_start_row + len(self.custom_column_widgets)
        self.add_button = ttk.Button(self.inner, text="+ Add Custom Column", command=self._add_custom_column_row)
        self.add_button.grid(row=self.add_button_row, column=0, columnspan=3, pady=8, padx=6, sticky="w")

        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="Apply", bootstyle="success", command=self.on_apply).grid(row=0, column=0, padx=8)
        ttk.Button(btn_frame, text="Cancel", bootstyle="secondary", command=self.on_cancel).grid(row=0, column=1, padx=8)
        
        footer = ttk.Label(self, text="© 2025 Basel Hassan", 
                          font=("Helvetica", 8), foreground="gray")
        footer.pack(pady=(5,10))

        self.wait_window(self)

    def _add_custom_column_row(self, initial_value=None):
        row_idx = len(self.custom_column_widgets)
        insert_row = self.custom_start_row + row_idx
        
        lbl = ttk.Label(self.inner, text=f"Custom {row_idx+1}:", width=18)
        lbl.grid(row=insert_row, column=1, sticky="w", padx=6, pady=6)
        
        var = StringVar()
        comb = ttk.Combobox(self.inner, textvariable=var, state="readonly", width=50)
        comb['values'] = ["(none)"] + self.non_phone_columns
        comb.set(initial_value if initial_value in self.non_phone_columns else "(none)")
        comb.grid(row=insert_row, column=2, sticky="w", padx=6, pady=6)
        
        remove_btn = ttk.Button(self.inner, text="✖", width=3, command=lambda: self._remove_custom_column_row(row_idx))
        remove_btn.grid(row=insert_row, column=3, sticky="w", padx=2, pady=6)
        
        self.custom_column_widgets.append({'var': var, 'label': lbl, 'combo': comb, 'button': remove_btn})
        self._reposition_add_button()

    def _remove_custom_column_row(self, idx):
        if idx < len(self.custom_column_widgets):
            widget_info = self.custom_column_widgets[idx]
            widget_info['label'].destroy()
            widget_info['combo'].destroy()
            widget_info['button'].destroy()
            self.custom_column_widgets.pop(idx)
            self._rebuild_custom_columns()

    def _rebuild_custom_columns(self):
        for idx, widget_info in enumerate(self.custom_column_widgets):
            row = self.custom_start_row + idx
            
            widget_info['label'].destroy()
            new_label = ttk.Label(self.inner, text=f"Custom {idx+1}:", width=18)
            new_label.grid(row=row, column=1, sticky="w", padx=6, pady=6)
            widget_info['label'] = new_label
            
            widget_info['combo'].grid(row=row, column=2, sticky="w", padx=6, pady=6)
            widget_info['button'].configure(command=lambda i=idx: self._remove_custom_column_row(i))
            widget_info['button'].grid(row=row, column=3, sticky="w", padx=2, pady=6)
        
        self._reposition_add_button()

    def _reposition_add_button(self):
        num_custom = len(self.custom_column_widgets)
        self.add_button_row = self.custom_start_row + num_custom
        self.add_button.grid(row=self.add_button_row, column=0, columnspan=3, pady=8, padx=6, sticky="w")

    def on_apply(self):
        for k, var in self.vars.items():
            v = var.get()
            self.mappings[k] = None if v == "(none)" else v
            
            self.column_settings[k] = {
                'enabled': self.enable_vars[k].get(),
                'output_name': self.name_vars[k].get(),
                'source': self.mappings[k],
                'standard_name': k  # Keep track of original standard name
            }
        
        self.custom_columns = []
        for widget_info in self.custom_column_widgets:
            v = widget_info['var'].get()
            if v != "(none)":
                self.custom_columns.append(v)
        
        self.result = 'apply'
        self.destroy()

    def on_cancel(self):
        self.result = None
        self.destroy()

# ------------------------------
# Summary dialog
# ------------------------------
class CombineSummaryDialog(tk.Toplevel):
    def __init__(self, parent, total_files, total_records, duplicates_removed, state_breakdown, output_file):
        super().__init__(parent)
        self.parent = parent

        self.title("Files Combined Successfully")
        self.geometry("650x600")
        self.transient(parent)
        self.grab_set()
        self.resizable(False, False)
        
        main_container = ttk.Frame(self)
        main_container.pack(fill="both", expand=True)
        
        canvas = tk.Canvas(main_container, highlightthickness=0)
        vsb = ttk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        
        main_frame = ttk.Frame(canvas, padding=20)
        main_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=main_frame, anchor="nw", width=630)
        canvas.configure(yscrollcommand=vsb.set)
        
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        title = ttk.Label(main_frame, text="✓ Files Combined Successfully", 
                         font=("Helvetica", 14, "bold"), foreground="green")
        title.pack(pady=(0, 15))
        
        stats_frame = ttk.Frame(main_frame)
        stats_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(stats_frame, text="Files combined:", font=("Helvetica", 11, "bold")).grid(row=0, column=0, sticky="w", pady=4)
        ttk.Label(stats_frame, text=f"{total_files:,}", font=("Helvetica", 11)).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=4)
        
        ttk.Label(stats_frame, text="Total records:", font=("Helvetica", 11, "bold")).grid(row=1, column=0, sticky="w", pady=4)
        ttk.Label(stats_frame, text=f"{total_records:,}", font=("Helvetica", 11)).grid(row=1, column=1, sticky="w", padx=(10, 0), pady=4)
        
        ttk.Label(stats_frame, text="Duplicates removed:", font=("Helvetica", 11, "bold")).grid(row=2, column=0, sticky="w", pady=4)
        ttk.Label(stats_frame, text=f"{duplicates_removed:,}", font=("Helvetica", 11)).grid(row=2, column=1, sticky="w", padx=(10, 0), pady=4)
        
        if state_breakdown:
            ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=15)
            
            states_label = ttk.Label(main_frame, text="States:", font=("Helvetica", 12, "bold"))
            states_label.pack(anchor="w", pady=(0, 8))
            
            states_container = ttk.Frame(main_frame)
            states_container.pack(fill="x", pady=(0, 15))
            
            for state_line in state_breakdown:
                ttk.Label(states_container, text=state_line, font=("Helvetica", 10)).pack(anchor="w", pady=2)
        
        ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=15)
        
        path_label = ttk.Label(main_frame, text="Saved to:", font=("Helvetica", 11, "bold"))
        path_label.pack(anchor="w", pady=(0, 5))
        
        path_text = ttk.Label(main_frame, text=output_file, font=("Helvetica", 9), 
                             foreground="blue", wraplength=590)
        path_text.pack(anchor="w", pady=(0, 15))
        
        ttk.Button(main_frame, text="Close", bootstyle="primary", 
                  command=self.destroy, width=20).pack(pady=(10, 0))
        
        footer = ttk.Label(main_frame, text="© 2025 Basel Hassan", 
                          font=("Helvetica", 8), foreground="gray")
        footer.pack(pady=(10,5))
        
        self.focus_force()
        self.wait_window()

# ------------------------------
# Main application window
# ------------------------------
class BaselCombinerApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.style = Style(theme='flatly')
        self.title("Basel Combine Files")
        
        # Set window size (not full screen, but sizeable)
        window_width = 700
        window_height = 750
        
        # Get screen dimensions
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        
        # Calculate center position
        center_x = int(screen_width/2 - window_width/2)
        center_y = int(screen_height/2 - window_height/2)
        
        # Set geometry
        self.geometry(f'{window_width}x{window_height}+{center_x}+{center_y}')
        
        # Create main container with scrolling
        main_container = ttk.Frame(self)
        main_container.pack(fill="both", expand=True)
        
        canvas = tk.Canvas(main_container, highlightthickness=0)
        vsb = ttk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        
        content_frame = ttk.Frame(canvas)
        content_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        
        # Center the content
        canvas_window = canvas.create_window((window_width//2, 0), window=content_frame, anchor="n")
        
        def on_canvas_configure(event):
            canvas.itemconfig(canvas_window, width=event.width)
        
        canvas.bind('<Configure>', on_canvas_configure)
        canvas.configure(yscrollcommand=vsb.set)
        
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        self.mapping_mode = None

        # Centered content
        inner_frame = ttk.Frame(content_frame)
        inner_frame.pack(expand=True, fill="both", padx=40, pady=20)

        header = ttk.Label(inner_frame, text="Basel Combine Files", 
                          font=("Helvetica", 20, "bold"), anchor="center")
        header.pack(pady=(10,8))

        subtitle = ttk.Label(inner_frame, text="Combine multiple formatted CSV files into one master file", 
                            font=("Helvetica", 11), anchor="center")
        subtitle.pack(pady=(0,15))

        info_frame = ttk.Frame(inner_frame, padding=15)
        info_frame.pack(fill="x", pady=15)
        
        info_text = """Choose your mapping mode:

• Manual Mode: Review and customize each file individually
  Full control over mappings, renaming, and custom fields
  
• Auto Mode: Smart detection with minimal interaction
  Only asks when new/unexpected columns are found"""
        
        ttk.Label(info_frame, text=info_text, font=("Helvetica", 10), 
                 justify="left").pack(anchor="w")

        mode_frame = ttk.Frame(inner_frame, padding=10)
        mode_frame.pack(fill="x", pady=15)
        
        ttk.Label(mode_frame, text="Select Mapping Mode:", 
                 font=("Helvetica", 12, "bold"), anchor="center").pack(pady=(0,15))

        btn_frame = ttk.Frame(inner_frame)
        btn_frame.pack(fill="x", pady=10)

        ttk.Button(btn_frame, text="🔧 Manual Mode", command=self.select_manual_mode, 
                  bootstyle='info', width=40).pack(pady=8)
        ttk.Label(btn_frame, text="Review and customize each file individually", 
                 font=("Helvetica", 9), foreground="gray", anchor="center").pack(pady=(0,15))
        
        ttk.Button(btn_frame, text="⚡ Auto Mode", command=self.select_auto_mode, 
                  bootstyle='success', width=40).pack(pady=8)
        ttk.Label(btn_frame, text="Smart detection with minimal interaction", 
                 font=("Helvetica", 9), foreground="gray", anchor="center").pack(pady=(0,15))
        
        ttk.Button(btn_frame, text="⚙️ Exit", command=self.quit, 
                  bootstyle='danger', width=40).pack(pady=8)

        status_frame = ttk.Frame(inner_frame, padding=(15,10))
        status_frame.pack(fill="x", pady=(15,0))
        self.status_var = StringVar(value="Ready - Select a mapping mode")
        ttk.Label(status_frame, textvariable=self.status_var, anchor="center").pack()
        self.progress = ttk.Progressbar(status_frame, mode='indeterminate')
        self.progress.pack(fill="x", pady=(8,0))
        
        footer = ttk.Label(inner_frame, text="© 2025 Basel Hassan", 
                          font=("Helvetica", 8), foreground="gray", anchor="center")
        footer.pack(pady=(20,10))

    def select_manual_mode(self):
        self.mapping_mode = 'manual'
        self.select_and_combine()
    
    def select_auto_mode(self):
        self.mapping_mode = 'auto'
        self.select_and_combine()

    def select_and_combine(self):
        input_files = filedialog.askopenfilenames(
            title="Select CSV or Excel files to combine",
            filetypes=[("CSV and Excel files","*.csv *.xlsx *.xls"),("CSV files","*.csv"),
                      ("Excel files","*.xlsx *.xls"),("All files","*.*")]
        )
        if not input_files:
            return
        if len(input_files) < 2:
            messagebox.showwarning("Not Enough Files", "Please select at least 2 files to combine.")
            return
        
        output_file = filedialog.asksaveasfilename(
            title="Save combined file as",
            defaultextension=".csv",
            filetypes=[("CSV files","*.csv")],
            initialfile="combined_master.csv"
        )
        
        if not output_file:
            return
            
        t = threading.Thread(target=self._combine_files, args=(input_files, output_file), daemon=True)
        t.start()

    def _combine_files(self, input_files, output_file):
        try:
            self._set_busy("Analyzing files...")
            self.progress.start(10)
            
            standard_cols = ['First Name', 'Last Name', 'Address', 'City', 'State', 'Zip', 'Phone', 'List Name']
            
            confirmed_custom_columns = set()
            ignored_columns = set()
            dataframes = []
            global_column_settings = {}
            
            for file_idx, input_file in enumerate(input_files, 1):
                try:
                    file_name = os.path.basename(input_file)
                    self._set_busy(f"Processing {file_idx}/{len(input_files)}: {file_name}")
                    
                    ext = os.path.splitext(input_file)[1].lower()
                    if ext in ['.xlsx','.xls']:
                        df = pd.read_excel(input_file, dtype=str)
                    else:
                        try:
                            df = pd.read_csv(input_file, dtype=str, encoding='utf-8')
                        except UnicodeDecodeError:
                            try:
                                df = pd.read_csv(input_file, dtype=str, encoding='latin-1')
                            except UnicodeDecodeError:
                                df = pd.read_csv(input_file, dtype=str, encoding='cp1252')
                    
                    if len(df) == 0:
                        messagebox.showwarning("Empty File", f"The file {file_name} is empty. Skipping.")
                        continue
                    
                    file_name = os.path.splitext(file_name)[0]
                    
                    auto_mappings = get_auto_mappings(df)
                    
                    final_mappings = auto_mappings
                    final_custom_cols = []
                    column_settings = {}
                    
                    # MANUAL MODE - Always show customizer
                    if self.mapping_mode == 'manual':
                        self.progress.stop()
                        
                        # Build column settings from global or defaults
                        for std_col in standard_cols:
                            if std_col in global_column_settings:
                                column_settings[std_col] = global_column_settings[std_col].copy()
                            elif std_col in auto_mappings:
                                column_settings[std_col] = {
                                    'enabled': True,
                                    'output_name': std_col,
                                    'source': auto_mappings[std_col],
                                    'standard_name': std_col
                                }
                        
                        customizer = MappingCustomizerForCombine(
                            self, 
                            file_name, 
                            auto_mappings, 
                            df,
                            list(confirmed_custom_columns),
                            column_settings
                        )
                        
                        if customizer.result != 'apply':
                            messagebox.showinfo("Skipped", f"Skipped file: {file_name}")
                            continue
                        
                        final_mappings = customizer.mappings
                        final_custom_cols = customizer.custom_columns
                        column_settings = customizer.column_settings
                        
                        # Update global settings - ALWAYS use latest names
                        for std_col, settings in column_settings.items():
                            global_column_settings[std_col] = settings
                        
                        for col in final_custom_cols:
                            confirmed_custom_columns.add(col)
                        
                        self.progress.start(10)
                    
                    # AUTO MODE - Minimal interaction
                    elif self.mapping_mode == 'auto':
                        # Use global column settings if available
                        for std_col in standard_cols:
                            if std_col in global_column_settings:
                                column_settings[std_col] = global_column_settings[std_col].copy()
                            elif std_col in auto_mappings:
                                column_settings[std_col] = {
                                    'enabled': True,
                                    'output_name': std_col,
                                    'source': auto_mappings[std_col],
                                    'standard_name': std_col
                                }
                        
                        # Find unmapped columns
                        mapped_cols = set()
                        for settings in column_settings.values():
                            if settings.get('source'):
                                mapped_cols.add(settings['source'])
                        
                        extra_cols = [col for col in df.columns 
                                     if col not in mapped_cols 
                                     and col not in standard_cols
                                     and col not in confirmed_custom_columns
                                     and col not in ignored_columns]
                        
                        # Check each extra column
                        for col in extra_cols:
                            # Check if similar column already confirmed
                            col_keywords = set(re.findall(r'\w+', col.lower()))
                            already_similar = False
                            
                            for confirmed_col in confirmed_custom_columns:
                                confirmed_keywords = set(re.findall(r'\w+', confirmed_col.lower()))
                                if col_keywords & confirmed_keywords:  # Has common keywords
                                    confirmed_custom_columns.add(col)
                                    already_similar = True
                                    break
                            
                            if not already_similar:
                                # Ask user about this new column
                                self.progress.stop()
                                
                                dialog = UnknownColumnDialog(self, col, file_name)
                                
                                if dialog.result == 'include':
                                    confirmed_custom_columns.add(col)
                                    # Auto-include similar columns from other files
                                    col_keywords = set(re.findall(r'\w+', col.lower()))
                                    for other_col in df.columns:
                                        if other_col != col:
                                            other_keywords = set(re.findall(r'\w+', other_col.lower()))
                                            if col_keywords & other_keywords:
                                                confirmed_custom_columns.add(other_col)
                                else:
                                    ignored_columns.add(col)
                                
                                self.progress.start(10)
                    
                    # Build mapped dataframe
                    mapped_df = pd.DataFrame()
                    
                    # Track which output columns we've already added to avoid duplicates
                    added_output_columns = set()
                    
                    for std_col in standard_cols:
                        settings = column_settings.get(std_col, {'enabled': True, 'output_name': std_col})
                        if settings.get('enabled', True):
                            source_col = settings.get('source')
                            # Check both the current mappings and global settings for source
                            if not source_col and std_col in final_mappings:
                                source_col = final_mappings[std_col]
                            
                            if source_col and source_col in df.columns:
                                output_name = settings.get('output_name', std_col)
                                # Only add if we haven't added this output column yet
                                if output_name not in added_output_columns:
                                    mapped_df[output_name] = df[source_col]
                                    added_output_columns.add(output_name)
                    
                    # Add custom columns
                    for custom_col in confirmed_custom_columns:
                        if custom_col in df.columns and custom_col not in added_output_columns:
                            mapped_df[custom_col] = df[custom_col]
                            added_output_columns.add(custom_col)
                    
                    dataframes.append((file_name, mapped_df))
                    
                except Exception as e:
                    import traceback
                    messagebox.showerror("Error Loading File", 
                                       f"Error loading {os.path.basename(input_file)}:\n{e}\n\n{traceback.format_exc()}")
                    self.progress.stop()
                    return
            
            if not dataframes:
                messagebox.showwarning("No Files Processed", "No files were successfully processed.")
                self.progress.stop()
                return
            
            self._set_busy("Combining files...")
            
            # Get all unique columns across all dataframes
            all_columns = set()
            for _, df in dataframes:
                all_columns.update(df.columns)
            
            # Ensure all dataframes have all columns
            combined_rows = []
            for file_name, df in dataframes:
                for col in all_columns:
                    if col not in df.columns:
                        df[col] = ""
                
                combined_rows.append(df)
            
            # Combine all dataframes
            combined_df = pd.concat(combined_rows, ignore_index=True)
            
            # Remove duplicates
            initial_count = len(combined_df)
            
            # Find Phone column (it might be renamed)
            phone_col = None
            for col in combined_df.columns:
                if col.lower() in ['phone', 'phone number'] or 'phone' in col.lower():
                    phone_col = col
                    break
            
            if phone_col and phone_col in combined_df.columns:
                combined_df = combined_df.drop_duplicates(subset=[phone_col], keep='first')
            else:
                combined_df = combined_df.drop_duplicates(keep='first')
            
            duplicates_removed = initial_count - len(combined_df)
            
            # Build final column order - using renamed columns
            final_order = []
            
            # Create a mapping of standard names to their output names
            std_to_output = {}
            for std_col, settings in global_column_settings.items():
                if settings.get('enabled', True):
                    output_name = settings.get('output_name', std_col)
                    std_to_output[std_col] = output_name
            
            # Add standard columns in order (using their renamed versions)
            standard_order = ['First Name', 'Last Name', 'Address', 'City', 'State', 'Zip']
            for std_name in standard_order:
                output_name = std_to_output.get(std_name, std_name)
                if output_name in combined_df.columns and output_name not in final_order:
                    final_order.append(output_name)
            
            # Add custom columns (sorted)
            custom_in_df = sorted([col for col in confirmed_custom_columns 
                                  if col in combined_df.columns and col not in final_order])
            final_order.extend(custom_in_df)
            
            # Add Phone and List Name at the end (using renamed versions)
            for std_name in ['Phone', 'List Name']:
                output_name = std_to_output.get(std_name, std_name)
                if output_name in combined_df.columns and output_name not in final_order:
                    final_order.append(output_name)
            
            # Add any remaining columns
            for col in combined_df.columns:
                if col not in final_order:
                    final_order.append(col)
            
            combined_df = combined_df[final_order]
            
            # Save to file
            combined_df.to_csv(output_file, index=False)
            
            # Generate state breakdown
            state_breakdown = []
            state_col = None
            
            # Find the state column using the renamed version
            state_output_name = std_to_output.get('State', 'State')
            if state_output_name in combined_df.columns:
                state_col = state_output_name
            else:
                # Fallback: search by column name
                for col in combined_df.columns:
                    if 'state' in col.lower():
                        state_col = col
                        break
            
            # Generate breakdown safely
            if state_col and state_col in combined_df.columns:
                try:
                    # Ensure we're working with a Series, not a DataFrame
                    state_series = combined_df[state_col]
                    if isinstance(state_series, pd.DataFrame):
                        state_series = state_series.iloc[:, 0]
                    
                    state_counts = state_series.value_counts().head(10)
                    for idx, (state, count) in enumerate(state_counts.items(), 1):
                        state_breakdown.append(f"{idx}. {state} - {count:,}")
                except Exception:
                    pass  # Skip state breakdown if there's an issue
            
            self.progress.stop()
            
            # Show summary
            CombineSummaryDialog(
                self,
                total_files=len(dataframes),
                total_records=len(combined_df),
                duplicates_removed=duplicates_removed,
                state_breakdown=state_breakdown,
                output_file=output_file
            )
            
        except Exception as e:
            import traceback
            messagebox.showerror("Combining Error", 
                               f"Error combining files:\n{e}\n\n{traceback.format_exc()}")
        finally:
            self._set_ready()

    def _set_busy(self, text):
        self.status_var.set(text)
        self.progress.start(8)

    def _set_ready(self):
        self.status_var.set("Ready - Select a mapping mode")
        try:
            self.progress.stop()
        except Exception:
            pass


if __name__ == "__main__":
    try:
        app = BaselCombinerApp()
        app.mainloop()
    except Exception as e:
        import traceback
        error_log = os.path.join(os.path.expanduser("~"), "Desktop", "Basel_combiner_error.txt")
        with open(error_log, "w") as f:
            f.write("Error starting Basel Combine Files:\n\n")
            f.write(str(e) + "\n\n")
            f.write(traceback.format_exc())
        
        try:
            import tkinter as tk
            from tkinter import messagebox
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(
                "Startup Error",
                f"Error starting application:\n\n{e}\n\nError log saved to Desktop/Basel_combiner_error.txt"
            )
        except:
            pass