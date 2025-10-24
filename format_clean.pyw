# Basel_format_clean.py
# Last Updated: 2025-01-22

import os
import re
import pandas as pd
import tkinter as tk
from tkinter import messagebox, filedialog
from tkinter import StringVar, BooleanVar
from ttkbootstrap import Style
from tkinter import ttk
import threading
import sys

# ------------------------------
# Version Management
# ------------------------------
APP_VERSION = "2.0.0"
APP_NAME = "Basel Data Tools - Formatting"

def check_version():
    """Display version info on startup to ensure correct file is running"""
    script_path = os.path.abspath(__file__)
    return f"{APP_NAME} v{APP_VERSION}\nRunning from: {script_path}"

# ------------------------------
# Utility / mapping functions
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

def get_phone_column_priority(col_name):
    col_lower = col_name.lower().strip()
    col_clean = col_lower.replace('_',' ').replace('-',' ').replace('  ',' ')
    exact_high = ['phone','phone number','phone 0','phone0','phone 1','phone1','phone 2','phone2',
                  'cell 0','cell0','cell 1','cell1','cell 2','cell2',
                  'mobile 0','mobile0','mobile 1','mobile1','mobile 2','mobile2',
                  'landline 0','landline0','landline 1','landline1','landline 2','landline2',
                  'wireless 0','wireless0','wireless 1','wireless1','wireless 2','wireless2',
                  'mobile','cell','cell phone','mobile phone','landline','wireless']
    if col_clean in exact_high:
        return 300
    return 100

def clean_phone(phone_value):
    if pd.isna(phone_value):
        return None
    phone_str = str(phone_value)
    phone_clean = re.sub(r'[^0-9]', '', phone_str)
    if not phone_clean:
        return None
    if len(phone_clean) > 10:
        phone_clean = phone_clean[-10:]
    if len(phone_clean) == 10:
        return phone_clean
    return None

def find_phone_columns(df, max_columns=2):
    phone_candidates = []
    for col in df.columns:
        col_lower = col.lower()
        phone_keywords = ['phone','cell','mobile','landline','wireless']
        if not any(k in col_lower for k in phone_keywords) or 'type' in col_lower:
            continue
        skip_keywords = ['date','time','status','result','disposition','report','activity','dnc','do not call']
        if any(k in col_lower for k in skip_keywords):
            continue
        priority = get_phone_column_priority(col)
        phone_candidates.append({'column':col,'priority':priority})
    phone_candidates.sort(key=lambda x: x['priority'], reverse=True)
    phone_cols = []
    for candidate in phone_candidates:
        col = candidate['column']
        sample_values = df[col].dropna().head(50)
        if len(sample_values) == 0:
            continue
        valid_count = 0
        for val in sample_values:
            if clean_phone(val) is not None:
                valid_count += 1
        validity_rate = valid_count / len(sample_values) if len(sample_values)>0 else 0
        if validity_rate >= 0.02:
            phone_cols.append(col)
            if len(phone_cols) == max_columns:
                break
    return phone_cols

def get_auto_mappings(df):
    standard_cols = ['First Name','Last Name','Address','City','State','Zip']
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
# Save Location Dialog
# ------------------------------
class SaveLocationDialog(tk.Toplevel):
    def __init__(self, parent, num_files):
        super().__init__(parent)
        self.result = None
        self.save_mode = None
        self.single_folder = None
        
        self.title("Choose Save Location")
        self.geometry("500x300")
        self.transient(parent)
        self.grab_set()
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        
        main_frame = ttk.Frame(self, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        title = ttk.Label(main_frame, text="Where should formatted files be saved?", 
                         font=("Helvetica", 13, "bold"))
        title.pack(pady=(0, 15))
        
        info = ttk.Label(main_frame, 
                        text=f"You're about to format {num_files} file(s).\nChoose how you'd like to save the output:",
                        font=("Helvetica", 10))
        info.pack(pady=(0, 20))
        
        self.mode_var = StringVar(value="default")
        
        rb_frame = ttk.Frame(main_frame)
        rb_frame.pack(fill="x", pady=10)
        
        default_rb = ttk.Radiobutton(rb_frame, text="📁 Default (Cleaned folder next to each file)", 
                                    variable=self.mode_var, value="default")
        default_rb.pack(anchor="w", pady=5)
        
        single_rb = ttk.Radiobutton(rb_frame, text="📂 Single folder for all files", 
                                   variable=self.mode_var, value="single")
        single_rb.pack(anchor="w", pady=5)
        
        if num_files > 1:
            custom_rb = ttk.Radiobutton(rb_frame, text="🎯 Choose location for each file individually", 
                                       variable=self.mode_var, value="custom")
            custom_rb.pack(anchor="w", pady=5)
        
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(pady=20)
        
        ttk.Button(btn_frame, text="Continue", bootstyle="success", 
                  command=self.on_continue).pack(side="left", padx=5)
        ttk.Button(btn_frame, text="Cancel", bootstyle="secondary", 
                  command=self.on_cancel).pack(side="left", padx=5)
        
        self.focus_force()
        self.wait_window()
    
    def on_continue(self):
        self.save_mode = self.mode_var.get()
        
        if self.save_mode == "single":
            folder = filedialog.askdirectory(title="Select folder for all formatted files")
            if not folder:
                return
            self.single_folder = folder
        
        self.result = "continue"
        self.destroy()
    
    def on_cancel(self):
        self.result = "cancel"
        self.destroy()

# ------------------------------
# GUI dialogs
# ------------------------------
class MappingPreview(tk.Toplevel):
    def __init__(self, parent, file_name, mappings, phone_cols, df, custom_columns=None, column_settings=None):
        super().__init__(parent)
        self.parent = parent
        self.file_name = file_name
        self.mappings = mappings.copy()
        self.phone_cols = phone_cols.copy()
        self.custom_columns = custom_columns.copy() if custom_columns else []
        self.column_settings = column_settings.copy() if column_settings else {}
        self.df = df
        self.result = None
        self.preview_maximized = False

        self.title(f"Mapping Preview - {file_name}")
        self.geometry("1100x750")
        self.transient(parent)
        self.grab_set()
        self.focus_force()
        self.protocol("WM_DELETE_WINDOW", self.on_skip)

        header = ttk.Label(self, text=f"Column mappings for:\n{file_name}", 
                          font=("Helvetica", 12, "bold"))
        header.pack(pady=(12,6))

        self.main_container = ttk.Frame(self)
        self.main_container.pack(fill="both", expand=True, padx=10, pady=5)

        # Left panel - Mappings
        self.left_frame = ttk.LabelFrame(self.main_container, text="Column Mappings", padding=10)
        self.left_frame.pack(side="left", fill="both", expand=False, padx=(0,5))

        map_canvas = tk.Canvas(self.left_frame, highlightthickness=0, width=350)
        map_vsb = ttk.Scrollbar(self.left_frame, orient="vertical", command=map_canvas.yview)
        map_inner = ttk.Frame(map_canvas)

        map_inner.bind("<Configure>", lambda e: map_canvas.configure(scrollregion=map_canvas.bbox("all")))
        map_canvas.create_window((0,0), window=map_inner, anchor="nw")
        map_canvas.configure(yscrollcommand=map_vsb.set)

        map_canvas.pack(side="left", fill="both", expand=True)
        map_vsb.pack(side="right", fill="y")

        header_frame = ttk.Frame(map_inner)
        header_frame.grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        ttk.Label(header_frame, text="Output Column", width=18, anchor="w", 
                 font=("Helvetica", 9, "bold")).grid(row=0, column=0, padx=6)
        ttk.Label(header_frame, text="Mapped From", anchor="w", 
                 font=("Helvetica", 9, "bold")).grid(row=0, column=1, padx=6)
        
        row = 1
        for std in ['First Name','Last Name','Address','City','State','Zip']:
            settings = self.column_settings.get(std, {'enabled': True, 'output_name': std})
            if settings.get('enabled', True):
                output_name = settings.get('output_name', std)
                ttk.Label(map_inner, text=output_name, width=18, anchor="w", 
                         font=("Helvetica", 9)).grid(row=row, column=0, sticky="w", padx=6, pady=4)
                mapped = self.mappings.get(std) or "(not mapped)"
                fg = "black" if self.mappings.get(std) else "red"
                lbl = ttk.Label(map_inner, text=mapped, anchor="w", foreground=fg, 
                               font=("Helvetica", 9))
                lbl.grid(row=row, column=1, sticky="w", padx=6, pady=4)
                row += 1

        if self.custom_columns:
            row += 1
            ttk.Label(map_inner, text="Custom Columns:", width=18, anchor="w", 
                     font=("Helvetica", 9, "bold", "italic")).grid(row=row, column=0, 
                                                                    sticky="w", padx=6, pady=(8,4))
            row += 1
            for i, col in enumerate(self.custom_columns, start=1):
                if isinstance(col, dict):
                    output_name = col.get('name', col.get('source'))
                    source_name = col.get('source')
                else:
                    output_name = col
                    source_name = col
                    
                ttk.Label(map_inner, text=output_name, width=18, anchor="w", 
                         foreground="blue", font=("Helvetica", 8)).grid(row=row, column=0, 
                                                                         sticky="w", padx=6, pady=4)
                ttk.Label(map_inner, text=source_name, anchor="w", foreground="blue", 
                         font=("Helvetica", 8)).grid(row=row, column=1, sticky="w", padx=6, pady=4)
                row += 1

        row += 1
        if self.phone_cols:
            for i, pcol in enumerate(self.phone_cols, start=1):
                ttk.Label(map_inner, text=f"Phone {i}", width=18, anchor="w", 
                         font=("Helvetica", 9)).grid(row=row, column=0, sticky="w", padx=6, pady=4)
                ttk.Label(map_inner, text=pcol, anchor="w", 
                         font=("Helvetica", 9)).grid(row=row, column=1, sticky="w", padx=6, pady=4)
                row += 1
        else:
            ttk.Label(map_inner, text="Phone", width=18, anchor="w", 
                     font=("Helvetica", 9)).grid(row=row, column=0, sticky="w", padx=6, pady=4)
            ttk.Label(map_inner, text="(no phone columns found)", anchor="w", foreground="red", 
                     font=("Helvetica", 9)).grid(row=row, column=1, sticky="w", padx=6, pady=4)

        # Right panel - Preview
        self.right_frame = ttk.LabelFrame(self.main_container, text="Data Preview", padding=10)
        self.right_frame.pack(side="right", fill="both", expand=True, padx=(5,0))

        preview_btn_frame = ttk.Frame(self.right_frame)
        preview_btn_frame.pack(pady=10, fill="x")
        
        self.preview_button = ttk.Button(preview_btn_frame, text="📊 Load Preview", 
                                        command=self.load_preview, bootstyle="info")
        self.preview_button.pack(side="left", padx=5)
        
        self.maximize_button = ttk.Button(preview_btn_frame, text="⛶ Maximize Preview", 
                                         command=self.toggle_maximize_preview, 
                                         bootstyle="secondary", state="disabled")
        self.maximize_button.pack(side="left", padx=5)
        
        self.preview_container = ttk.Frame(self.right_frame)
        self.preview_container.pack(fill="both", expand=True)
        
        ttk.Label(self.preview_container, text="Click 'Load Preview' to view data", 
                 font=("Helvetica", 10), foreground="gray").pack(pady=50)

        # Action buttons
        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="Accept", bootstyle="success", 
                  command=self.on_accept).grid(row=0, column=0, padx=8)
        ttk.Button(btn_frame, text="Customize", bootstyle="info", 
                  command=self.on_customize).grid(row=0, column=1, padx=8)
        ttk.Button(btn_frame, text="Skip", bootstyle="danger", 
                  command=self.on_skip).grid(row=0, column=2, padx=8)
        
        footer = ttk.Label(self, text="© 2025 Basel Hassan", 
                          font=("Helvetica", 8), foreground="gray")
        footer.pack(pady=(5,10))

        self.focus_force()
        self.wait_window()

    def toggle_maximize_preview(self):
        if self.preview_maximized:
            # Restore normal view
            self.left_frame.pack(side="left", fill="both", expand=False, padx=(0,5))
            self.right_frame.pack(side="right", fill="both", expand=True, padx=(5,0))
            self.maximize_button.config(text="⛶ Maximize Preview")
            self.geometry("1100x750")
            self.preview_maximized = False
        else:
            # Maximize preview
            self.left_frame.pack_forget()
            self.right_frame.pack_forget()
            self.right_frame.pack(fill="both", expand=True, padx=0)
            self.maximize_button.config(text="⛶ Restore View")
            self.geometry("1400x850")
            self.preview_maximized = True

    def load_preview(self):
        self.preview_button.config(state="disabled", text="Loading...")
        self.update_idletasks()
        
        for widget in self.preview_container.winfo_children():
            widget.destroy()
        
        # Create frame container for tree and scrollbars
        tree_container = ttk.Frame(self.preview_container)
        tree_container.pack(fill="both", expand=True)
        
        # Configure grid weights
        tree_container.grid_rowconfigure(0, weight=1)
        tree_container.grid_columnconfigure(0, weight=1)
        
        # Create scrollbars
        vsb = ttk.Scrollbar(tree_container, orient="vertical")
        hsb = ttk.Scrollbar(tree_container, orient="horizontal")
        
        # Create treeview with optimized settings
        tree = ttk.Treeview(tree_container,
                           show='tree headings',
                           yscrollcommand=vsb.set,
                           xscrollcommand=hsb.set,
                           height=22,
                           selectmode='browse')
        
        # Configure scrollbars
        vsb.config(command=tree.yview)
        hsb.config(command=tree.xview)
        
        # Grid layout
        tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")

        # Load data (30 rows for optimal performance)
        preview_df = self.df.head(30)
        columns = list(preview_df.columns)
        tree['columns'] = columns
        
        # Configure columns
        tree.column('#0', width=50, minwidth=50, stretch=False, anchor='center')
        tree.heading('#0', text='#')
        
        for col in columns:
            # Optimal column width calculation
            header_width = len(str(col)) * 8
            max_content_width = 100
            
            # Sample first 10 rows for width (faster)
            for val in preview_df[col].head(10):
                if pd.notna(val):
                    max_content_width = max(max_content_width, min(len(str(val)) * 7, 200))
            
            col_width = min(max(header_width, max_content_width) + 20, 200)
            tree.column(col, width=col_width, minwidth=80, stretch=True)
            tree.heading(col, text=col, anchor='w')
        
        # Alternating row colors
        tree.tag_configure('oddrow', background='white')
        tree.tag_configure('evenrow', background='#f8f9fa')
        
        # Insert data efficiently
        for idx, row in preview_df.iterrows():
            values = []
            for col in columns:
                val = row[col]
                if pd.isna(val) or str(val).strip() == '':
                    values.append('')
                else:
                    str_val = str(val)
                    # Truncate long values
                    if len(str_val) > 50:
                        str_val = str_val[:47] + "..."
                    values.append(str_val)
            
            tag = 'evenrow' if idx % 2 == 0 else 'oddrow'
            tree.insert('', 'end', text=str(idx+1), values=values, tags=(tag,))
        
        # Bind mousewheel only to tree widget (prevents frame scrolling issues)
        def on_tree_scroll(event):
            tree.yview_scroll(int(-1*(event.delta/120)), "units")
            return "break"  # Prevent event propagation
        
        def on_tree_hscroll(event):
            tree.xview_scroll(int(-1*(event.delta/120)), "units")
            return "break"
        
        tree.bind("<MouseWheel>", on_tree_scroll)
        tree.bind("<Shift-MouseWheel>", on_tree_hscroll)
        
        # Info footer
        info_frame = ttk.Frame(self.preview_container)
        info_frame.pack(fill="x", pady=(8,0))
        
        total_rows = len(self.df)
        shown_rows = len(preview_df)
        info_text = f"Showing {shown_rows} of {total_rows:,} total rows  |  {len(columns)} columns"
        
        ttk.Label(info_frame, text=info_text, 
                 font=("Helvetica", 9), foreground="gray").pack()
        
        self.preview_button.config(state="normal", text="✓ Preview Loaded")
        self.maximize_button.config(state="normal")

    def on_accept(self):
        self.result = 'accept'
        self.destroy()

    def on_customize(self):
        custom = MappingCustomizer(self, self.mappings, self.phone_cols, self.df, 
                                  self.custom_columns, self.column_settings)
        if custom.result == 'apply':
            self.mappings = custom.mappings
            self.phone_cols = custom.phone_cols
            self.custom_columns = custom.custom_columns
            self.column_settings = custom.column_settings
            self.result = 'accept'
            self.destroy()

    def on_skip(self):
        self.result = 'skip'
        self.destroy()


class MappingCustomizer(tk.Toplevel):
    def __init__(self, parent, mappings, phone_cols, df, custom_columns=None, column_settings=None):
        super().__init__(parent)
        self.parent = parent
        self.mappings = mappings.copy()
        self.phone_cols = phone_cols.copy()
        self.df = df
        self.custom_columns = custom_columns.copy() if custom_columns else []
        self.column_settings = column_settings.copy() if column_settings else {}
        self.result = None

        self.title("Customize Column Mappings")
        self.geometry("900x700")
        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)

        container = ttk.Frame(self, padding=12)
        container.pack(fill="both", expand=True)

        ttk.Label(container, text="Customize column mappings and output names", 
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
        self.phone_columns = [c for c in all_columns if any(k in c.lower() for k in ['phone','cell','mobile','landline','wireless']) and 'type' not in c.lower()]
        self.non_phone_columns = [c for c in all_columns if c not in self.phone_columns]

        self.current_row = 0
        ttk.Label(self.inner, text="Enable", width=8, font=("Helvetica", 9, "bold")).grid(row=self.current_row, column=0, sticky="w", padx=6, pady=4)
        ttk.Label(self.inner, text="Output Name", width=18, font=("Helvetica", 9, "bold")).grid(row=self.current_row, column=1, sticky="w", padx=6, pady=4)
        ttk.Label(self.inner, text="Source Column", width=50, font=("Helvetica", 9, "bold")).grid(row=self.current_row, column=2, sticky="w", padx=6, pady=4)
        self.current_row += 1
        
        fields = ['First Name','Last Name','Address','City','State','Zip']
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
        self.separator1_row = self.current_row
        self.separator1.grid(row=self.separator1_row, column=0, columnspan=4, sticky="ew", padx=6, pady=12)
        self.current_row += 1
        
        self.custom_section_row = self.current_row
        ttk.Label(self.inner, text="Custom Columns (added before Phone):", 
                 font=("Helvetica",10,"bold")).grid(row=self.current_row, column=0, columnspan=3, sticky="w", padx=6, pady=(8,4))
        self.current_row += 1
        
        self.custom_start_row = self.current_row
        self.custom_column_widgets = []
        
        # Load existing custom columns with their names
        for col_info in self.custom_columns:
            if isinstance(col_info, dict):
                self._add_custom_column_row(col_info.get('source'), col_info.get('name'))
            else:
                # Legacy format: just column name
                self._add_custom_column_row(col_info, col_info)
        
        self.add_button_row = self.custom_start_row + len(self.custom_column_widgets)
        self.add_button = ttk.Button(self.inner, text="+ Add Custom Column", command=self._add_custom_column_row)
        self.add_button.grid(row=self.add_button_row, column=0, columnspan=3, pady=8, padx=6, sticky="w")
        
        self.separator2_row = self.add_button_row + 1
        self.separator2 = ttk.Separator(self.inner, orient='horizontal')
        self.separator2.grid(row=self.separator2_row, column=0, columnspan=4, sticky="ew", padx=6, pady=12)

        self.phone_section_row = self.separator2_row + 1
        self.phone_label = ttk.Label(self.inner, text="Phone Columns:", font=("Helvetica",10,"bold"))
        self.phone_label.grid(row=self.phone_section_row, column=0, columnspan=3, sticky="w", padx=6, pady=(8,4))
        
        self.phone_start_row = self.phone_section_row + 1
        self.phone_widgets = []
        self.phone_vars = []
        
        for i in range(5):
            row = self.phone_start_row + i
            lbl = ttk.Label(self.inner, text=f"Phone {i+1}:", width=18)
            lbl.grid(row=row, column=1, sticky="w", padx=6, pady=6)
            
            var = StringVar()
            comb = ttk.Combobox(self.inner, textvariable=var, state="readonly", width=50)
            comb['values'] = ["(none)"] + self.phone_columns
            comb.set(self.phone_cols[i] if i < len(self.phone_cols) and self.phone_cols[i] in self.phone_columns else "(none)")
            comb.grid(row=row, column=2, sticky="w", padx=6, pady=6)
            
            self.phone_vars.append(var)
            self.phone_widgets.append({'label': lbl, 'combo': comb, 'row': row})

        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="Apply", bootstyle="success", command=self.on_apply).grid(row=0, column=0, padx=8)
        ttk.Button(btn_frame, text="Cancel", bootstyle="secondary", command=self.on_cancel).grid(row=0, column=1, padx=8)
        
        footer = ttk.Label(self, text="© 2025 Basel Hassan", 
                          font=("Helvetica", 8), foreground="gray")
        footer.pack(pady=(5,10))

        self.wait_window(self)

    def _add_custom_column_row(self, initial_value=None, initial_name=None):
        row_idx = len(self.custom_column_widgets)
        insert_row = self.custom_start_row + row_idx
        
        # Output name entry
        name_var = StringVar(value=initial_name if initial_name else initial_value if initial_value else "")
        name_entry = ttk.Entry(self.inner, textvariable=name_var, width=20)
        name_entry.grid(row=insert_row, column=1, sticky="w", padx=6, pady=6)
        
        # Source column combobox
        var = StringVar()
        comb = ttk.Combobox(self.inner, textvariable=var, state="readonly", width=50)
        comb['values'] = ["(none)"] + self.non_phone_columns
        comb.set(initial_value if initial_value in self.non_phone_columns else "(none)")
        comb.grid(row=insert_row, column=2, sticky="w", padx=6, pady=6)
        
        # Auto-update name when source changes (if name is empty or matches old source)
        def on_source_change(event):
            new_source = var.get()
            current_name = name_var.get()
            # Auto-fill name if empty or if it matches the previous source
            if not current_name or current_name == "(none)" or current_name in self.non_phone_columns + ["(none)"]:
                if new_source != "(none)":
                    name_var.set(new_source)
                else:
                    name_var.set("")
        
        comb.bind("<<ComboboxSelected>>", on_source_change)
        
        # Remove button
        remove_btn = ttk.Button(self.inner, text="✖", width=3, 
                               command=lambda: self._remove_custom_column_row(row_idx))
        remove_btn.grid(row=insert_row, column=3, sticky="w", padx=2, pady=6)
        
        self.custom_column_widgets.append({
            'var': var, 
            'name_var': name_var,
            'name_entry': name_entry,
            'combo': comb, 
            'button': remove_btn
        })
        self._reposition_all()

    def _remove_custom_column_row(self, idx):
        if idx < len(self.custom_column_widgets):
            widget_info = self.custom_column_widgets[idx]
            widget_info['name_entry'].destroy()
            widget_info['combo'].destroy()
            widget_info['button'].destroy()
            self.custom_column_widgets.pop(idx)
            self._rebuild_custom_columns()

    def _rebuild_custom_columns(self):
        for idx, widget_info in enumerate(self.custom_column_widgets):
            row = self.custom_start_row + idx
            
            # Update positions
            widget_info['name_entry'].grid(row=row, column=1, sticky="w", padx=6, pady=6)
            widget_info['combo'].grid(row=row, column=2, sticky="w", padx=6, pady=6)
            widget_info['button'].configure(command=lambda i=idx: self._remove_custom_column_row(i))
            widget_info['button'].grid(row=row, column=3, sticky="w", padx=2, pady=6)
        
        self._reposition_all()

    def _reposition_all(self):
        num_custom = len(self.custom_column_widgets)
        
        self.add_button_row = self.custom_start_row + num_custom
        self.add_button.grid(row=self.add_button_row, column=0, columnspan=3, pady=8, padx=6, sticky="w")
        
        self.separator2_row = self.add_button_row + 1
        self.separator2.grid(row=self.separator2_row, column=0, columnspan=4, sticky="ew", padx=6, pady=12)
        
        self.phone_section_row = self.separator2_row + 1
        self.phone_label.grid(row=self.phone_section_row, column=0, columnspan=3, sticky="w", padx=6, pady=(8,4))
        
        self.phone_start_row = self.phone_section_row + 1
        for i, widget_info in enumerate(self.phone_widgets):
            new_row = self.phone_start_row + i
            widget_info['label'].grid(row=new_row, column=1, sticky="w", padx=6, pady=6)
            widget_info['combo'].grid(row=new_row, column=2, sticky="w", padx=6, pady=6)
            widget_info['row'] = new_row

    def on_apply(self):
        for k, var in self.vars.items():
            v = var.get()
            self.mappings[k] = None if v == "(none)" else v
            self.column_settings[k] = {
                'enabled': self.enable_vars[k].get(),
                'output_name': self.name_vars[k].get(),
                'source': self.mappings[k]
            }

        self.custom_columns = []
        for widget_info in getattr(self, 'custom_column_widgets', []):
            v = widget_info['var'].get()
            if v != "(none)":
                self.custom_columns.append(v)

        new_phone_cols = []
        for var in getattr(self, 'phone_vars', []):
            v = var.get()
            if v != "(none)":
                new_phone_cols.append(v)
        self.phone_cols = new_phone_cols

        self.result = 'apply'
        self.destroy()

    def on_cancel(self):
        self.result = None
        self.destroy()

# ------------------------------
# Main application window
# ------------------------------
class BaselApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.style = Style(theme='flatly')
        self.title(APP_NAME)
        self.geometry("750x700")
        self.resizable(False, False)
        
        self.formatting_mode = None

        header = ttk.Label(self, text=APP_NAME, font=("Helvetica", 18, "bold"))
        header.pack(pady=(18,6))

        subtitle = ttk.Label(self, text="Quickly format, deduplicate and extract phone leads", 
                           font=("Helvetica", 10))
        subtitle.pack(pady=(0,8))

        info_frame = ttk.Frame(self, padding=12)
        info_frame.pack(fill="x", padx=20, pady=10)
        
        info_text = """Choose your formatting mode:
        
• Manual Mode: Review and customize each file individually
  Full control over mappings, renaming, and custom fields
  
• Automatic Mode: Batch process all files with smart detection
  Fastest way to process multiple files at once"""
        
        ttk.Label(info_frame, text=info_text, font=("Helvetica", 9), justify="left").pack(anchor="w")

        mode_frame = ttk.Frame(self, padding=12)
        mode_frame.pack(fill="x", padx=20, pady=10)
        
        ttk.Label(mode_frame, text="Select Formatting Mode:", 
                 font=("Helvetica", 11, "bold")).pack(anchor="w", pady=(0,10))

        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="x")

        btn_cfg = {'width':36}
        ttk.Button(frame, text="🔧 Manual Mode", command=self.select_manual_mode, 
                  bootstyle='info', **btn_cfg).pack(pady=8)
        ttk.Label(frame, text="Review and customize each file individually", 
                 font=("Helvetica", 8), foreground="gray").pack(pady=(0,10))
        
        ttk.Button(frame, text="⚡ Automatic Mode", command=self.select_auto_mode, 
                  bootstyle='success', **btn_cfg).pack(pady=8)
        ttk.Label(frame, text="Batch process with smart auto-detection", 
                 font=("Helvetica", 8), foreground="gray").pack(pady=(0,10))
        
        ttk.Button(frame, text="⚙️ Exit", command=self.quit, width=36, 
                  bootstyle='danger').pack(pady=18)

        status_frame = ttk.Frame(self, padding=(12,8))
        status_frame.pack(fill="x", pady=(6,0))
        self.status_var = StringVar(value="Ready - Select a formatting mode")
        ttk.Label(status_frame, textvariable=self.status_var).pack(anchor="w")
        self.progress = ttk.Progressbar(status_frame, mode='indeterminate')
        self.progress.pack(fill="x", pady=(6,0))
        
        footer = ttk.Label(self, text="© 2025 Basel Hassan", 
                          font=("Helvetica", 8), foreground="gray")
        footer.pack(pady=(10,15))

    def select_manual_mode(self):
        self.formatting_mode = 'manual'
        self.select_and_process()
    
    def select_auto_mode(self):
        self.formatting_mode = 'auto'
        self.select_and_process()

    def select_and_process(self):
        input_files = filedialog.askopenfilenames(
            title="Select CSV or Excel files (you can select multiple)",
            filetypes=[("CSV and Excel files","*.csv *.xlsx *.xls"),
                      ("CSV files","*.csv"),
                      ("Excel files","*.xlsx *.xls"),
                      ("All files","*.*")]
        )
        if not input_files:
            return
        
        # Show save location dialog
        save_dialog = SaveLocationDialog(self, len(input_files))
        if save_dialog.result != "continue":
            return
        
        save_config = {
            'mode': save_dialog.save_mode,
            'single_folder': save_dialog.single_folder
        }
        
        t = threading.Thread(target=self._process_files, 
                           args=(input_files, save_config), daemon=True)
        t.start()

    def _get_output_path(self, input_file, file_name, save_config, file_index=0):
        """Determine output path based on save configuration"""
        if save_config['mode'] == 'default':
            output_folder = os.path.join(os.path.dirname(input_file), "Cleaned")
            os.makedirs(output_folder, exist_ok=True)
            return os.path.join(output_folder, f"{file_name}.csv")
        
        elif save_config['mode'] == 'single':
            return os.path.join(save_config['single_folder'], f"{file_name}.csv")
        
        elif save_config['mode'] == 'custom':
            suggested_name = f"{file_name}.csv"
            output_file = filedialog.asksaveasfilename(
                title=f"Save formatted file: {file_name}",
                defaultextension=".csv",
                initialfile=suggested_name,
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
            )
            return output_file if output_file else None
        
        return None

    def _process_files(self, input_files, save_config):
        confirmed_custom_columns = set()

        try:
            self._set_busy("Preparing files...")
            total_files = len(input_files)
            files_processed = 0
            total_records = 0
            total_duplicates = 0
            
            batch_data = {
                'total_original': 0,
                'total_formatted': 0,
                'total_duplicates': 0,
                'all_states': {},
                'files_details': []
            }

            for file_idx, input_file in enumerate(input_files):
                self._set_busy(f"Processing: {os.path.basename(input_file)}")
                self.progress.start(10)
                try:
                    file_name = os.path.splitext(os.path.basename(input_file))[0]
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

                    original_rows = len(df)
                    if original_rows == 0:
                        messagebox.showwarning("Empty File", f"The file {file_name} is empty. Skipping.")
                        self.progress.stop()
                        continue

                    auto_mappings = get_auto_mappings(df)
                    auto_phone = find_phone_columns(df)

                    final_mappings = auto_mappings
                    final_phone_cols = auto_phone
                    final_custom_cols = []
                    column_settings = {}
                    
                    # Manual mode - show customization
                    if self.formatting_mode == 'manual':
                        preview = MappingPreview(self, file_name, auto_mappings, auto_phone, df, 
                                               list(confirmed_custom_columns), column_settings)
                        if preview.result != 'accept':
                            self.progress.stop()
                            continue

                        final_mappings = preview.mappings
                        final_phone_cols = preview.phone_cols
                        final_custom_cols = preview.custom_columns if hasattr(preview, 'custom_columns') else []
                        column_settings = preview.column_settings if hasattr(preview, 'column_settings') else {}
                    
                    # Automatic mode - use auto-detected mappings
                    elif self.formatting_mode == 'auto':
                        for std_col in ['First Name','Last Name','Address','City','State','Zip']:
                            if std_col in auto_mappings:
                                column_settings[std_col] = {
                                    'enabled': True,
                                    'output_name': std_col,
                                    'source': auto_mappings[std_col]
                                }
                    
                    if not final_phone_cols:
                        if self.formatting_mode == 'manual':
                            messagebox.showwarning("No phone columns", 
                                                 f"No phone columns selected for {file_name}. Skipping.")
                        self.progress.stop()
                        continue

                    # Build mapped dataframe with only enabled columns
                    mapped_df = pd.DataFrame()
                    fields = ['First Name','Last Name','Address','City','State','Zip']
                    
                    for std in fields:
                        settings = column_settings.get(std, {'enabled': True, 'output_name': std})
                        if settings.get('enabled', True) and final_mappings.get(std):
                            output_name = settings.get('output_name', std)
                            mapped_df[output_name] = df[final_mappings[std]]
                    
                    # Add custom columns with their output names
                    for custom_col in final_custom_cols:
                        if isinstance(custom_col, dict):
                            source_col = custom_col.get('source')
                            output_name = custom_col.get('name', source_col)
                            if source_col in df.columns:
                                mapped_df[output_name] = df[source_col]
                        else:
                            # Legacy format: just column name
                            if custom_col in df.columns:
                                mapped_df[custom_col] = df[custom_col]

                    # Unpivot phones
                    all_rows = []
                    for pcol in final_phone_cols:
                        temp = mapped_df.copy()
                        temp['Phone'] = df[pcol].apply(clean_phone)
                        temp['List Name'] = file_name
                        temp = temp[temp['Phone'].notna()]
                        all_rows.append(temp)

                    if not all_rows:
                        if self.formatting_mode == 'manual':
                            messagebox.showwarning("No valid phones", 
                                                 f"No valid phone numbers found in {file_name}. Skipping.")
                        self.progress.stop()
                        continue

                    final_df = pd.concat(all_rows, ignore_index=True)

                    # Ensure Phone and List Name exist
                    if 'Phone' not in final_df.columns:
                        final_df['Phone'] = ""
                    if 'List Name' not in final_df.columns:
                        final_df['List Name'] = ""
                    
                    # Build final column order
                    final_column_order = []
                    for std in fields:
                        settings = column_settings.get(std, {'enabled': True, 'output_name': std})
                        if settings.get('enabled', True):
                            output_name = settings.get('output_name', std)
                            if output_name in final_df.columns:
                                final_column_order.append(output_name)
                    
                    # Add custom columns by their output names
                    for custom_col in final_custom_cols:
                        if isinstance(custom_col, dict):
                            output_name = custom_col.get('name')
                            if output_name and output_name in final_df.columns:
                                final_column_order.append(output_name)
                        else:
                            # Legacy format
                            if custom_col in final_df.columns:
                                final_column_order.append(custom_col)
                    
                    final_column_order.extend(['Phone','List Name'])
                    
                    # Remove duplicates from column order
                    final_column_order = list(dict.fromkeys(final_column_order))
                    final_df = final_df[final_column_order]

                    initial_count = len(final_df)
                    final_df = final_df.drop_duplicates(subset=['Phone'], keep='first')
                    duplicates_removed = initial_count - len(final_df)

                    # Get output path based on save configuration
                    output_file = self._get_output_path(input_file, file_name, save_config, file_idx)
                    
                    if not output_file:
                        self.progress.stop()
                        continue
                    
                    # Ensure output directory exists
                    output_dir = os.path.dirname(output_file)
                    if output_dir:
                        os.makedirs(output_dir, exist_ok=True)
                    
                    final_df.to_csv(output_file, index=False)

                    final_count = len(final_df)
                    files_processed += 1
                    total_records += final_count
                    total_duplicates += duplicates_removed

                    state_breakdown = []
                    file_states = {}
                    
                    # Find State column in output
                    state_col_name = None
                    for std in fields:
                        if std == 'State':
                            settings = column_settings.get(std, {'enabled': True, 'output_name': std})
                            if settings.get('enabled', True):
                                state_col_name = settings.get('output_name', std)
                                break
                    
                    if state_col_name and state_col_name in final_df.columns:
                        state_counts = final_df[state_col_name].value_counts().head(10)
                        for idx, (state, count) in enumerate(state_counts.items(), 1):
                            state_breakdown.append(f"{idx}. {state} - {count:,}")
                            file_states[state] = count
                            if state in batch_data['all_states']:
                                batch_data['all_states'][state] += count
                            else:
                                batch_data['all_states'][state] = count
                    
                    batch_data['total_original'] += original_rows
                    batch_data['total_formatted'] += final_count
                    batch_data['total_duplicates'] += duplicates_removed
                    batch_data['files_details'].append({
                        'file_name': file_name,
                        'original': original_rows,
                        'formatted': final_count,
                        'duplicates': duplicates_removed,
                        'states': file_states
                    })
                    
                    # Only show individual file summary in manual mode
                    if self.formatting_mode == 'manual':
                        self._show_file_summary(
                            file_name=file_name,
                            original_rows=original_rows,
                            final_count=final_count,
                            duplicates_removed=duplicates_removed,
                            state_breakdown=state_breakdown,
                            output_file=output_file
                        )

                except Exception as e:
                    import traceback
                    messagebox.showerror("Processing Error", 
                                       f"Error processing {input_file}:\n{e}\n\n{traceback.format_exc()}")
                finally:
                    self.progress.stop()

            # Show batch summary
            if files_processed > 1 or (files_processed >= 1 and self.formatting_mode == 'auto'):
                self._show_batch_summary(batch_data, files_processed, len(input_files))
            elif files_processed == 0:
                messagebox.showwarning("No Files Processed", "No files were successfully processed.")

        finally:
            self._set_ready()
    
    def _show_batch_summary(self, batch_data, files_processed, total_files):
        """Show comprehensive batch processing summary"""
        dialog = tk.Toplevel(self)
        dialog.title("Batch Processing Complete")
        dialog.geometry("750x750")
        dialog.transient(self)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        main_container = ttk.Frame(dialog)
        main_container.pack(fill="both", expand=True)
        
        canvas = tk.Canvas(main_container, highlightthickness=0)
        vsb = ttk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        
        main_frame = ttk.Frame(canvas, padding=20)
        main_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=main_frame, anchor="nw", width=730)
        canvas.configure(yscrollcommand=vsb.set)
        
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        title = ttk.Label(main_frame, text="✓ Batch Processing Complete", 
                         font=("Helvetica", 16, "bold"), foreground="green")
        title.pack(pady=(0, 20))
        
        overall_frame = ttk.LabelFrame(main_frame, text="Overall Summary", padding=15)
        overall_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(overall_frame, text="Files Processed:", 
                 font=("Helvetica", 11, "bold")).grid(row=0, column=0, sticky="w", pady=4)
        ttk.Label(overall_frame, text=f"{files_processed} of {total_files}", 
                 font=("Helvetica", 11)).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=4)
        
        ttk.Label(overall_frame, text="Total Original Records:", 
                 font=("Helvetica", 11, "bold")).grid(row=1, column=0, sticky="w", pady=4)
        ttk.Label(overall_frame, text=f"{batch_data['total_original']:,}", 
                 font=("Helvetica", 11)).grid(row=1, column=1, sticky="w", padx=(10, 0), pady=4)
        
        ttk.Label(overall_frame, text="Total After Formatted:", 
                 font=("Helvetica", 11, "bold")).grid(row=2, column=0, sticky="w", pady=4)
        ttk.Label(overall_frame, text=f"{batch_data['total_formatted']:,}", 
                 font=("Helvetica", 11)).grid(row=2, column=1, sticky="w", padx=(10, 0), pady=4)
        
        ttk.Label(overall_frame, text="Total Duplicates Removed:", 
                 font=("Helvetica", 11, "bold")).grid(row=3, column=0, sticky="w", pady=4)
        ttk.Label(overall_frame, text=f"{batch_data['total_duplicates']:,}", 
                 font=("Helvetica", 11)).grid(row=3, column=1, sticky="w", padx=(10, 0), pady=4)
        
        def copy_overall():
            text = "BATCH PROCESSING SUMMARY\n" + "="*50 + "\n\n"
            text += f"Files Processed: {files_processed} of {total_files}\n"
            text += f"Total Original Records: {batch_data['total_original']:,}\n"
            text += f"Total After Formatted: {batch_data['total_formatted']:,}\n"
            text += f"Total Duplicates Removed: {batch_data['total_duplicates']:,}\n"
            dialog.clipboard_clear()
            dialog.clipboard_append(text)
            copy_overall_btn.config(text="✓ Copied!")
            dialog.after(2000, lambda: copy_overall_btn.config(text="📋 Copy Overall"))
        
        copy_overall_btn = ttk.Button(overall_frame, text="📋 Copy Overall", 
                                     command=copy_overall, width=20)
        copy_overall_btn.grid(row=4, column=0, columnspan=2, pady=(10, 0))
        
        if batch_data['all_states']:
            ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=15)
            
            states_frame = ttk.LabelFrame(main_frame, text="All States Summary", padding=15)
            states_frame.pack(fill="x", pady=(0, 15))
            
            sorted_states = sorted(batch_data['all_states'].items(), key=lambda x: x[1], reverse=True)
            
            states_text_widget = tk.Text(states_frame, height=8, width=60, font=("Helvetica", 10))
            states_text_widget.pack(fill="x", pady=(0, 10))
            
            for idx, (state, count) in enumerate(sorted_states[:15], 1):
                states_text_widget.insert(tk.END, f"{idx}. {state}: {count:,} records\n")
            
            if len(sorted_states) > 15:
                states_text_widget.insert(tk.END, f"... and {len(sorted_states) - 15} more states")
            
            states_text_widget.config(state="disabled")
            
            def copy_states():
                text = "ALL STATES\n" + "="*50 + "\n"
                for idx, (state, count) in enumerate(sorted_states, 1):
                    text += f"{idx}. {state}: {count:,} records\n"
                dialog.clipboard_clear()
                dialog.clipboard_append(text)
                copy_states_btn.config(text="✓ Copied!")
                dialog.after(2000, lambda: copy_states_btn.config(text="📋 Copy States"))
            
            copy_states_btn = ttk.Button(states_frame, text="📋 Copy States", 
                                        command=copy_states, width=20)
            copy_states_btn.pack()
        
        ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=15)
        
        files_frame = ttk.LabelFrame(main_frame, text="Files Breakdown", padding=15)
        files_frame.pack(fill="x", pady=(0, 15))
        
        files_text_widget = tk.Text(files_frame, height=12, width=80, font=("Courier", 9))
        files_text_widget.pack(fill="x", pady=(0, 10))
        
        for file_detail in batch_data['files_details']:
            files_text_widget.insert(tk.END, f"\n{'='*60}\n")
            files_text_widget.insert(tk.END, f"FILE: {file_detail['file_name']}\n")
            files_text_widget.insert(tk.END, f"{'='*60}\n")
            files_text_widget.insert(tk.END, f"Original: {file_detail['original']:,}\n")
            files_text_widget.insert(tk.END, f"After Formatted: {file_detail['formatted']:,}\n")
            files_text_widget.insert(tk.END, f"Duplicates Removed: {file_detail['duplicates']:,}\n")
            
            if file_detail['states']:
                files_text_widget.insert(tk.END, f"\nStates:\n")
                sorted_file_states = sorted(file_detail['states'].items(), 
                                          key=lambda x: x[1], reverse=True)
                for state, count in sorted_file_states[:10]:
                    files_text_widget.insert(tk.END, f"  {state}: {count:,}\n")
                if len(sorted_file_states) > 10:
                    files_text_widget.insert(tk.END, 
                                           f"  ... and {len(sorted_file_states) - 10} more\n")
        
        files_text_widget.config(state="disabled")
        
        def copy_breakdown():
            text = "FILES BREAKDOWN\n" + "="*70 + "\n"
            for file_detail in batch_data['files_details']:
                text += f"\nFILE: {file_detail['file_name']}\n"
                text += f"Original: {file_detail['original']:,}\n"
                text += f"After Formatted: {file_detail['formatted']:,}\n"
                text += f"Duplicates Removed: {file_detail['duplicates']:,}\n"
                if file_detail['states']:
                    text += f"\nStates:\n"
                    sorted_file_states = sorted(file_detail['states'].items(), 
                                              key=lambda x: x[1], reverse=True)
                    for state, count in sorted_file_states:
                        text += f"  {state}: {count:,}\n"
                text += "\n" + "-"*70 + "\n"
            dialog.clipboard_clear()
            dialog.clipboard_append(text)
            copy_breakdown_btn.config(text="✓ Copied!")
            dialog.after(2000, lambda: copy_breakdown_btn.config(text="📋 Copy Breakdown"))
        
        copy_breakdown_btn = ttk.Button(files_frame, text="📋 Copy Breakdown", 
                                       command=copy_breakdown, width=20)
        copy_breakdown_btn.pack()
        
        ttk.Button(main_frame, text="Close", bootstyle="primary", 
                  command=dialog.destroy, width=20).pack(pady=(20, 10))
        
        footer = ttk.Label(main_frame, text="© 2025 Basel Hassan", 
                          font=("Helvetica", 8), foreground="gray")
        footer.pack(pady=(5,10))
        
        dialog.focus_force()
        dialog.wait_window()

    def _set_busy(self, text):
        self.status_var.set(text)
        self.progress.start(8)

    def _set_ready(self):
        self.status_var.set("Ready")
        try:
            self.progress.stop()
        except Exception:
            pass
    
    def _show_file_summary(self, file_name, original_rows, final_count, 
                          duplicates_removed, state_breakdown, output_file):
        dialog = tk.Toplevel(self)
        dialog.title("File Processed Successfully")
        dialog.geometry("600x600")
        dialog.transient(self)
        dialog.grab_set()
        dialog.resizable(False, False)
        
        main_frame = ttk.Frame(dialog, padding=20)
        main_frame.pack(fill="both", expand=True)
        
        title = ttk.Label(main_frame, text=f"✓ {file_name}", 
                         font=("Helvetica", 14, "bold"), foreground="green")
        title.pack(pady=(0, 15))
        
        stats_frame = ttk.Frame(main_frame)
        stats_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(stats_frame, text="Original:", 
                 font=("Helvetica", 11, "bold")).grid(row=0, column=0, sticky="w", pady=4)
        ttk.Label(stats_frame, text=f"{original_rows:,}", 
                 font=("Helvetica", 11)).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=4)
        
        ttk.Label(stats_frame, text="After formatted:", 
                 font=("Helvetica", 11, "bold")).grid(row=1, column=0, sticky="w", pady=4)
        ttk.Label(stats_frame, text=f"{final_count:,}", 
                 font=("Helvetica", 11)).grid(row=1, column=1, sticky="w", padx=(10, 0), pady=4)
        
        ttk.Label(stats_frame, text="Removed duplicates:", 
                 font=("Helvetica", 11, "bold")).grid(row=2, column=0, sticky="w", pady=4)
        ttk.Label(stats_frame, text=f"{duplicates_removed:,}", 
                 font=("Helvetica", 11)).grid(row=2, column=1, sticky="w", padx=(10, 0), pady=4)
        
        def copy_stats():
            stats_text = f"{file_name}\n"
            stats_text += f"Original: {original_rows:,}\n"
            stats_text += f"After formatted: {final_count:,}\n"
            stats_text += f"Removed duplicates: {duplicates_removed:,}\n"
            if state_breakdown:
                stats_text += f"\nStates:\n" + "\n".join(state_breakdown)
            dialog.clipboard_clear()
            dialog.clipboard_append(stats_text)
            copy_btn.config(text="✓ Copied!")
            dialog.after(2000, lambda: copy_btn.config(text="📋 Copy Summary"))
        
        copy_btn = ttk.Button(stats_frame, text="📋 Copy Summary", 
                             command=copy_stats, width=20)
        copy_btn.grid(row=3, column=0, columnspan=2, pady=(10, 0))
        
        ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=15)
        
        if state_breakdown:
            states_label = ttk.Label(main_frame, text="States:", font=("Helvetica", 12, "bold"))
            states_label.pack(anchor="w", pady=(0, 8))
            
            states_container = ttk.Frame(main_frame)
            states_container.pack(fill="both", expand=True, pady=(0, 15))
            
            canvas = tk.Canvas(states_container, height=150, highlightthickness=0)
            vsb = ttk.Scrollbar(states_container, orient="vertical", command=canvas.yview)
            states_inner = ttk.Frame(canvas)
            
            states_inner.bind("<Configure>", 
                            lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
            canvas.create_window((0, 0), window=states_inner, anchor="nw")
            canvas.configure(yscrollcommand=vsb.set)
            
            canvas.pack(side="left", fill="both", expand=True)
            vsb.pack(side="right", fill="y")
            
            for state_line in state_breakdown:
                ttk.Label(states_inner, text=state_line, 
                         font=("Helvetica", 10)).pack(anchor="w", pady=2)
        
        ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=15)
        
        path_label = ttk.Label(main_frame, text="Saved to:", font=("Helvetica", 11, "bold"))
        path_label.pack(anchor="w", pady=(0, 5))
        
        path_text = ttk.Label(main_frame, text=output_file, 
                             font=("Helvetica", 9), foreground="blue", wraplength=540)
        path_text.pack(anchor="w", pady=(0, 15))
        
        ttk.Button(main_frame, text="Close", bootstyle="primary", 
                  command=dialog.destroy, width=20).pack(pady=(10, 0))
        
        footer = ttk.Label(main_frame, text="© 2025 Basel Hassan", 
                          font=("Helvetica", 8), foreground="gray")
        footer.pack(pady=(10,5))
        
        dialog.focus_force()
        dialog.wait_window()


if __name__ == "__main__":
    try:
        app = BaselApp()
        app.mainloop()
    except Exception as e:
        import traceback
        error_log = os.path.join(os.path.expanduser("~"), "Desktop", "Basel_error.txt")
        with open(error_log, "w") as f:
            f.write(f"Error starting {APP_NAME} v{APP_VERSION}:\n\n")
            f.write(f"Script location: {os.path.abspath(__file__)}\n\n")
            f.write(str(e) + "\n\n")
            f.write(traceback.format_exc())
        
        try:
            root = tk.Tk()
            root.withdraw()
            messagebox.showerror(
                "Startup Error",
                f"Error starting application:\n\n{e}\n\nError log saved to Desktop/Basel_error.txt"
            )
        except:
            pass