# split_and_format_with_mapping.py
import os
import re
import pandas as pd
import tkinter as tk
from tkinter import messagebox, filedialog, ttk, StringVar, IntVar
import threading

try:
    from ttkbootstrap import Style
    TTKBOOTSTRAP_AVAILABLE = True
except Exception:
    TTKBOOTSTRAP_AVAILABLE = False

# ------------------------------
# Formatting utilities (kept same as your formatting script)
# ------------------------------
def find_matching_column(col_name):
    col_name_lower = str(col_name).lower()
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
    col_lower = str(col_name).lower().strip()
    col_clean = col_lower.replace('_', ' ').replace('-', ' ')
    score = 100
    if 'mailing' in col_lower:
        return 10
    if col_clean == 'first name' and match_type == 'First Name':
        return 300
    if col_clean == 'last name' and match_type == 'Last Name':
        return 300
    if col_lower.startswith('property') and match_type in ['Address','City','State','Zip']:
        score += 70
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
    col_lower = str(col_name).lower().strip()
    col_clean = col_lower.replace('_',' ').replace('-',' ').replace('  ',' ')
    exact_high = [
        'phone','phone number','phone 0','phone0','phone 1','phone1','phone 2','phone2',
        'cell 0','cell0','cell 1','cell1','cell 2','cell2',
        'mobile 0','mobile0','mobile 1','mobile1','mobile 2','mobile2',
        'landline 0','landline0','landline 1','landline1','landline 2','landline2',
        'mobile','cell','cell phone','mobile phone','landline'
    ]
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
    # prefer last 10 digits
    if len(phone_clean) > 10:
        phone_clean = phone_clean[-10:]
    if len(phone_clean) == 10:
        return phone_clean
    return None

def find_phone_columns(df, max_columns=5):
    phone_candidates = []
    for col in df.columns:
        col_lower = str(col).lower()
        phone_keywords = ['phone','cell','mobile','landline']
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
        valid_count = sum(1 for val in sample_values if clean_phone(val) is not None)
        validity_rate = valid_count / len(sample_values) if len(sample_values) > 0 else 0
        if validity_rate >= 0.02:
            phone_cols.append(col)
            if len(phone_cols) == max_columns:
                break
    return phone_cols

def get_auto_mappings(df):
    standard_cols = ['First Name','Last Name','Address','City','State','Zip']
    column_priorities = {c: {} for c in standard_cols}
    for col in df.columns:
        match = find_matching_column(col)
        if match and match in standard_cols:
            priority = get_column_priority(col, match)
            if priority > column_priorities[match].get('priority', 0):
                column_priorities[match] = {'column': col, 'priority': priority}
    mappings = {}
    for standard_name, info in column_priorities.items():
        mappings[standard_name] = info.get('column') if 'column' in info else None
    return mappings

# ------------------------------
# Mapping Preview & Customizer (copied & preserved behavior)
# ------------------------------
class MappingPreview(tk.Toplevel):
    def __init__(self, parent, file_name, mappings, phone_cols, df, style, custom_columns=None):
        super().__init__(parent)
        self.parent = parent
        self.file_name = file_name
        self.mappings = mappings.copy()
        self.phone_cols = phone_cols.copy()
        self.custom_columns = custom_columns.copy() if custom_columns else []
        self.df = df
        self.result = None
        self.style = style

        self.title(f"Mapping Preview - {file_name}")
        self.geometry("700x480")
        self.transient(parent)
        self.grab_set()
        self.focus_force()
        self.protocol("WM_DELETE_WINDOW", self.on_skip)

        header = ttk.Label(self, text=f"Column mappings for:\n{file_name}", font=("Helvetica", 12, "bold"))
        header.pack(pady=(12,6))

        content = ttk.Frame(self, padding=(10,10))
        content.pack(fill="both", expand=True)

        canvas = tk.Canvas(content, highlightthickness=0)
        vsb = ttk.Scrollbar(content, orient="vertical", command=canvas.yview)
        inner = ttk.Frame(canvas)

        inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0,0), window=inner, anchor="nw")
        canvas.configure(yscrollcommand=vsb.set)

        canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")

        header_frame = ttk.Frame(inner)
        header_frame.grid(row=0, column=0, sticky="ew", padx=4, pady=4)
        ttk.Label(header_frame, text="Standard Column", width=20, anchor="w", font=("Helvetica", 10, "bold")).grid(row=0, column=0, padx=6)
        ttk.Label(header_frame, text="Mapped From", anchor="w", font=("Helvetica", 10, "bold")).grid(row=0, column=1, padx=6)
        row = 1
        for std in ['First Name','Last Name','Address','City','State','Zip']:
            ttk.Label(inner, text=std, width=20, anchor="w").grid(row=row, column=0, sticky="w", padx=6, pady=4)
            mapped = self.mappings.get(std) or "(not mapped)"
            fg = "black" if self.mappings.get(std) else "red"
            lbl = ttk.Label(inner, text=mapped, anchor="w", foreground=fg)
            lbl.grid(row=row, column=1, sticky="w", padx=6, pady=4)
            row += 1

        if self.custom_columns:
            row += 1
            ttk.Label(inner, text="Custom Columns:", width=20, anchor="w", font=("Helvetica", 9, "bold", "italic")).grid(row=row, column=0, sticky="w", padx=6, pady=(8,4))
            row += 1
            for i, col in enumerate(self.custom_columns, start=1):
                ttk.Label(inner, text=f"Custom {i}", width=20, anchor="w", foreground="blue").grid(row=row, column=0, sticky="w", padx=6, pady=4)
                ttk.Label(inner, text=col, anchor="w", foreground="blue").grid(row=row, column=1, sticky="w", padx=6, pady=4)
                row += 1

        row += 1
        if self.phone_cols:
            for i, pcol in enumerate(self.phone_cols, start=1):
                ttk.Label(inner, text=f"Phone {i}", width=20, anchor="w").grid(row=row, column=0, sticky="w", padx=6, pady=4)
                ttk.Label(inner, text=pcol, anchor="w").grid(row=row, column=1, sticky="w", padx=6, pady=4)
                row += 1
        else:
            ttk.Label(inner, text="Phone", width=20, anchor="w").grid(row=row, column=0, sticky="w", padx=6, pady=4)
            ttk.Label(inner, text="(no phone columns found)", anchor="w", foreground="red").grid(row=row, column=1, sticky="w", padx=6, pady=4)
            row += 1

        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="Accept", command=self.on_accept).grid(row=0, column=0, padx=8)
        ttk.Button(btn_frame, text="Customize", command=self.on_customize).grid(row=0, column=1, padx=8)
        ttk.Button(btn_frame, text="Skip", command=self.on_skip).grid(row=0, column=2, padx=8)

        self.wait_window(self)

    def on_accept(self):
        self.result = 'accept'
        self.destroy()

    def on_customize(self):
        custom = MappingCustomizer(self, self.mappings, self.phone_cols, self.df, self.custom_columns)
        if custom.result == 'apply':
            self.mappings = custom.mappings
            self.phone_cols = custom.phone_cols
            self.custom_columns = custom.custom_columns
            self.result = 'accept'
            self.destroy()

    def on_skip(self):
        self.result = 'skip'
        self.destroy()

class MappingCustomizer(tk.Toplevel):
    def __init__(self, parent, mappings, phone_cols, df, custom_columns=None):
        super().__init__(parent)
        self.parent = parent
        self.mappings = mappings.copy()
        self.phone_cols = phone_cols.copy()
        self.df = df
        self.custom_columns = custom_columns.copy() if custom_columns else []
        self.result = None

        self.title("Customize Column Mappings")
        self.geometry("720x650")
        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)

        container = ttk.Frame(self, padding=12)
        container.pack(fill="both", expand=True)

        ttk.Label(container, text="Select columns for each field", font=("Helvetica", 12, "bold")).pack(anchor="w", pady=(0,8))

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
        self.phone_columns = [c for c in all_columns if any(k in c.lower() for k in ['phone','cell','mobile','landline']) and 'type' not in c.lower()]
        self.non_phone_columns = [c for c in all_columns if c not in self.phone_columns]

        self.current_row = 0
        fields = ['First Name','Last Name','Address','City','State','Zip']
        self.vars = {}
        for i, field in enumerate(fields):
            ttk.Label(self.inner, text=field+":", width=18).grid(row=self.current_row, column=0, sticky="w", padx=6, pady=8)
            var = StringVar()
            comb = ttk.Combobox(self.inner, textvariable=var, state="readonly", width=60)
            comb['values'] = ["(none)"] + self.non_phone_columns
            cur = self.mappings.get(field)
            comb.set(cur if cur in self.non_phone_columns else "(none)")
            comb.grid(row=self.current_row, column=1, sticky="w", padx=6, pady=8)
            self.vars[field] = var
            self.current_row += 1

        ttk.Separator(self.inner, orient='horizontal').grid(row=self.current_row, column=0, columnspan=3, sticky="ew", padx=6, pady=12)
        self.current_row += 1

        ttk.Label(self.inner, text="Custom Columns (added before Phone):", font=("Helvetica",10,"bold")).grid(row=self.current_row, column=0, columnspan=2, sticky="w", padx=6, pady=(8,4))
        self.current_row += 1

        self.custom_column_widgets = []
        for col_name in self.custom_columns:
            self._add_custom_column_row(col_name)

        self.add_col_row = self.current_row
        ttk.Button(self.inner, text="+ Add Custom Column", command=self._add_custom_column_row).grid(row=self.current_row, column=0, columnspan=2, pady=8, padx=6, sticky="w")
        self.current_row += 1

        self.separator_row = self.current_row
        self.separator = ttk.Separator(self.inner, orient='horizontal')
        self.separator.grid(row=self.separator_row, column=0, columnspan=3, sticky="ew", padx=6, pady=12)
        self.current_row += 1

        self.phone_label_row = self.current_row
        self.phone_label = ttk.Label(self.inner, text="Phone Columns:", font=("Helvetica",10,"bold"))
        self.phone_label.grid(row=self.phone_label_row, column=0, columnspan=2, sticky="w", padx=6, pady=(8,4))
        self.current_row += 1

        self.phone_start_row = self.current_row
        self.phone_vars = []
        for i in range(5):
            row = self.phone_start_row + i
            ttk.Label(self.inner, text=f"Phone {i+1}:", width=18).grid(row=row, column=0, sticky="w", padx=6, pady=6)
            var = StringVar()
            comb = ttk.Combobox(self.inner, textvariable=var, state="readonly", width=60)
            comb['values'] = ["(none)"] + self.phone_columns
            comb.set(self.phone_cols[i] if i < len(self.phone_cols) and self.phone_cols[i] in self.phone_columns else "(none)")
            comb.grid(row=row, column=1, sticky="w", padx=6, pady=6)
            self.phone_vars.append(var)

        btn_frame = ttk.Frame(self)
        btn_frame.pack(pady=10)
        ttk.Button(btn_frame, text="Apply", command=self.on_apply).grid(row=0, column=0, padx=8)
        ttk.Button(btn_frame, text="Cancel", command=self.on_cancel).grid(row=0, column=1, padx=8)

        self.wait_window(self)

    def _add_custom_column_row(self, initial_value=None):
        row_idx = len(self.custom_column_widgets)
        insert_row = self.add_col_row + row_idx
        ttk.Label(self.inner, text=f"Custom {row_idx+1}:", width=18).grid(row=insert_row, column=0, sticky="w", padx=6, pady=6)
        var = StringVar()
        comb = ttk.Combobox(self.inner, textvariable=var, state="readonly", width=55)
        comb['values'] = ["(none)"] + self.non_phone_columns
        comb.set(initial_value if initial_value in self.non_phone_columns else "(none)")
        comb.grid(row=insert_row, column=1, sticky="w", padx=6, pady=6)
        remove_btn = ttk.Button(self.inner, text="✖", width=3, command=lambda idx=row_idx: self._remove_custom_column_row(idx))
        remove_btn.grid(row=insert_row, column=2, sticky="w", padx=2, pady=6)
        self.custom_column_widgets.append({'var': var, 'combo': comb, 'button': remove_btn})
        self._shift_rows_down()

    def _remove_custom_column_row(self, idx):
        if idx < len(self.custom_column_widgets):
            self.custom_column_widgets.pop(idx)
            self._rebuild_custom_rows()

    def _rebuild_custom_rows(self):
        for widget in self.inner.grid_slaves():
            info = widget.grid_info()
            if info and info.get('row') >= self.add_col_row and info.get('row') < self.separator_row:
                widget.grid_forget()
        for idx, widget_info in enumerate(self.custom_column_widgets):
            row = self.add_col_row + idx
            ttk.Label(self.inner, text=f"Custom {idx+1}:", width=18).grid(row=row, column=0, sticky="w", padx=6, pady=6)
            widget_info['combo'].grid(row=row, column=1, sticky="w", padx=6, pady=6)
            widget_info['button'].configure(command=lambda i=idx: self._remove_custom_column_row(i))
            widget_info['button'].grid(row=row, column=2, sticky="w", padx=2, pady=6)
        self._shift_rows_down()

    def _shift_rows_down(self):
        new_add_row = self.add_col_row + len(self.custom_column_widgets)
        for widget in self.inner.grid_slaves():
            info = widget.grid_info()
            if info and info.get('row') == self.add_col_row and isinstance(widget, ttk.Button) and "+ Add Custom Column" in str(widget.cget('text')):
                widget.grid(row=new_add_row, column=0, columnspan=2, pady=8, padx=6, sticky="w")
                break
        new_separator_row = new_add_row + 1
        self.separator.grid(row=new_separator_row, column=0, columnspan=3, sticky="ew", padx=6, pady=12)
        new_phone_label_row = new_separator_row + 1
        self.phone_label.grid(row=new_phone_label_row, column=0, columnspan=2, sticky="w", padx=6, pady=(8,4))
        new_phone_start = new_phone_label_row + 1
        for i in range(5):
            old_row = self.phone_start_row + i
            new_row = new_phone_start + i
            for widget in list(self.inner.grid_slaves(row=old_row)):
                info = widget.grid_info()
                widget.grid(row=new_row, column=info.get('column', 0), sticky=info.get('sticky', ''), padx=info.get('padx', 0), pady=info.get('pady', 0))
        self.phone_start_row = new_phone_start

    def on_apply(self):
        for k, var in self.vars.items():
            v = var.get()
            self.mappings[k] = None if v == "(none)" else v
        self.custom_columns = []
        for widget_info in self.custom_column_widgets:
            v = widget_info['var'].get()
            if v != "(none)":
                self.custom_columns.append(v)
        new_phone_cols = []
        for var in self.phone_vars:
            v = var.get()
            if v != "(none)":
                new_phone_cols.append(v)
        self.phone_cols = new_phone_cols
        self.result = 'apply'
        self.destroy()

    def on_cancel(self):
        self.result = 'cancel'
        self.destroy()

# ------------------------------
# Split-by-count UI
# ------------------------------
class RecordSplitConfig(tk.Toplevel):
    def __init__(self, parent, total_records, file_name):
        super().__init__(parent)
        self.total_records = total_records
        self.file_name = file_name
        self.result = None
        self.split_configs = []
        self.title("Configure Split by Record Count")
        self.geometry("600x650")
        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)

        header_frame = ttk.Frame(self, padding=15)
        header_frame.pack(fill="x")
        ttk.Label(header_frame, text=f"Split Configuration", font=("Helvetica", 14, "bold")).pack(anchor="w")
        ttk.Label(header_frame, text=f"File: {file_name}", font=("Helvetica", 10)).pack(anchor="w", pady=(5,0))
        ttk.Label(header_frame, text=f"Total Records: {total_records:,}", font=("Helvetica", 10, "bold"), foreground="blue").pack(anchor="w", pady=(2,0))

        ttk.Label(self, text="Specify how many records you want in each output file (max 10 files):", font=("Helvetica", 9)).pack(anchor="w", padx=15)

        self.frame_rows = []
        self.entries_frame = ttk.Frame(self, padding=10)
        self.entries_frame.pack(fill="both", expand=True)
        self.add_split_row()

        ttk.Button(self, text="+ Add Another Split", command=self.add_split_row).pack(pady=6)

        self.allocated_var = StringVar(value="0")
        self.remaining_var = StringVar(value=f"{total_records:,}")
        summary_frame = ttk.Frame(self, padding=10)
        summary_frame.pack(fill="x")
        ttk.Label(summary_frame, text="Allocated:").grid(row=0, column=0, sticky="w")
        ttk.Label(summary_frame, textvariable=self.allocated_var, foreground="green").grid(row=0, column=1, sticky="w")
        ttk.Label(summary_frame, text="Remaining:").grid(row=1, column=0, sticky="w")
        ttk.Label(summary_frame, textvariable=self.remaining_var, foreground="orange").grid(row=1, column=1, sticky="w")

        action_frame = ttk.Frame(self, padding=10)
        action_frame.pack(fill="x")
        ttk.Button(action_frame, text="✓ Split Files", command=self.on_split).pack(side="left", padx=5)
        ttk.Button(action_frame, text="✖ Cancel", command=self.on_cancel).pack(side="left", padx=5)

        self.update_idletasks()
        self.wait_window(self)

    def add_split_row(self):
        if len(self.frame_rows) >= 10:
            messagebox.showwarning("Max Reached", "Maximum 10 output files allowed.")
            return
        idx = len(self.frame_rows) + 1
        row = ttk.Frame(self.entries_frame)
        row.pack(fill="x", pady=4, padx=6)
        ttk.Label(row, text=f"File {idx}:", width=10).pack(side="left")
        var = IntVar(value=0)
        ent = ttk.Entry(row, textvariable=var, width=15)
        ent.pack(side="left", padx=6)
        
        # Add "Add Rest" checkbox
        rest_var = tk.BooleanVar(value=False)
        rest_check = ttk.Checkbutton(row, text="Add rest of records", variable=rest_var, command=lambda: self._on_rest_toggle(var, rest_var))
        rest_check.pack(side="left", padx=6)
        
        btn = ttk.Button(row, text="✖", command=lambda r=row: self._remove_row(r))
        btn.pack(side="left", padx=6)
        self.frame_rows.append({'frame': row, 'var': var, 'entry': ent, 'rest_var': rest_var, 'rest_check': rest_check})
        ent.bind("<KeyRelease>", lambda e: self._update_summary())
    
    def _on_rest_toggle(self, var, rest_var):
        """When 'Add rest' is checked, calculate and set remaining records"""
        if rest_var.get():
            # Calculate remaining records
            allocated = 0
            for info in self.frame_rows:
                if info['rest_var'] != rest_var:  # Don't count the current one
                    try:
                        v = int(info['var'].get())
                        if v > 0:
                            allocated += v
                    except Exception:
                        pass
            remaining = self.total_records - allocated
            var.set(max(0, remaining))
            self._update_summary()

    def _remove_row(self, rframe):
        if len(self.frame_rows) <= 1:
            messagebox.showwarning("Cannot Remove", "At least one output required.")
            return
        for idx, info in enumerate(self.frame_rows):
            if info['frame'] == rframe:
                info['frame'].destroy()
                self.frame_rows.pop(idx)
                break
        self._update_summary()

    def _update_summary(self):
        allocated = 0
        for info in self.frame_rows:
            try:
                v = int(info['var'].get())
                if v > 0:
                    allocated += v
            except Exception:
                pass
        remaining = self.total_records - allocated
        self.allocated_var.set(f"{allocated:,}")
        self.remaining_var.set(f"{remaining:,}")

    def on_split(self):
        configs = []
        allocated = 0
        for i, info in enumerate(self.frame_rows, start=1):
            try:
                count = int(info['var'].get())
            except Exception:
                messagebox.showerror("Invalid", f"File {i} value invalid.")
                return
            if count <= 0:
                messagebox.showerror("Invalid", f"File {i} must be > 0.")
                return
            configs.append(count)
            allocated += count
        if allocated > self.total_records:
            messagebox.showerror("Too Many", f"Allocated {allocated:,} exceeds {self.total_records:,}.")
            return
        if allocated < self.total_records:
            remaining = self.total_records - allocated
            if messagebox.askyesno("Remaining", f"{remaining:,} remaining. Add final file with remaining records?"):
                configs.append(remaining)
        self.split_configs = configs
        self.result = 'split'
        self.destroy()

    def on_cancel(self):
        self.result = 'cancel'
        self.destroy()

class SplitSummaryDialog(tk.Toplevel):
    def __init__(self, parent, total_original, total_formatted, total_duplicates, split_details, full_file_path):
        super().__init__(parent)
        self.parent = parent

        self.title("Split & Format Complete")
        self.geometry("700x750")
        self.transient(parent)
        self.grab_set()
        self.resizable(False, False)
        
        # Main container with scrollbar
        main_container = ttk.Frame(self)
        main_container.pack(fill="both", expand=True)
        
        # Create canvas and scrollbar
        canvas = tk.Canvas(main_container, highlightthickness=0)
        vsb = ttk.Scrollbar(main_container, orient="vertical", command=canvas.yview)
        
        # Main content frame inside canvas
        main_frame = ttk.Frame(canvas, padding=20)
        
        # Configure canvas
        main_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=main_frame, anchor="nw", width=680)
        canvas.configure(yscrollcommand=vsb.set)
        
        # Enable mousewheel scrolling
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
        
        # Title
        title = ttk.Label(main_frame, text="✓ Split & Format Complete", font=("Helvetica", 14, "bold"), foreground="green")
        title.pack(pady=(0, 15))
        
        # Overall Summary
        overall_frame = ttk.LabelFrame(main_frame, text="Overall Summary", padding=10)
        overall_frame.pack(fill="x", pady=(0, 15))
        
        ttk.Label(overall_frame, text="Total Original Records:", font=("Helvetica", 10, "bold")).grid(row=0, column=0, sticky="w", pady=4)
        ttk.Label(overall_frame, text=f"{total_original:,}", font=("Helvetica", 10)).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=4)
        
        ttk.Label(overall_frame, text="Total After Formatted:", font=("Helvetica", 10, "bold")).grid(row=1, column=0, sticky="w", pady=4)
        ttk.Label(overall_frame, text=f"{total_formatted:,}", font=("Helvetica", 10)).grid(row=1, column=1, sticky="w", padx=(10, 0), pady=4)
        
        ttk.Label(overall_frame, text="Total Duplicates Removed:", font=("Helvetica", 10, "bold")).grid(row=2, column=0, sticky="w", pady=4)
        ttk.Label(overall_frame, text=f"{total_duplicates:,}", font=("Helvetica", 10)).grid(row=2, column=1, sticky="w", padx=(10, 0), pady=4)
        
        # Separator
        ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=15)
        
        # Individual Files Summary
        files_label = ttk.Label(main_frame, text="Split Files Details:", font=("Helvetica", 12, "bold"))
        files_label.pack(anchor="w", pady=(0, 10))
        
        for detail in split_details:
            file_frame = ttk.LabelFrame(main_frame, text=detail['file'], padding=10)
            file_frame.pack(fill="x", pady=(0, 10))
            
            ttk.Label(file_frame, text="Original:", font=("Helvetica", 9, "bold")).grid(row=0, column=0, sticky="w", pady=2)
            ttk.Label(file_frame, text=f"{detail['original']:,}", font=("Helvetica", 9)).grid(row=0, column=1, sticky="w", padx=(10, 0), pady=2)
            
            ttk.Label(file_frame, text="After Formatted:", font=("Helvetica", 9, "bold")).grid(row=1, column=0, sticky="w", pady=2)
            ttk.Label(file_frame, text=f"{detail['formatted']:,}", font=("Helvetica", 9)).grid(row=1, column=1, sticky="w", padx=(10, 0), pady=2)
            
            ttk.Label(file_frame, text="Duplicates Removed:", font=("Helvetica", 9, "bold")).grid(row=2, column=0, sticky="w", pady=2)
            ttk.Label(file_frame, text=f"{detail['duplicates']:,}", font=("Helvetica", 9)).grid(row=2, column=1, sticky="w", padx=(10, 0), pady=2)
            
            # States
            if detail.get('states'):
                ttk.Label(file_frame, text="States:", font=("Helvetica", 9, "bold")).grid(row=3, column=0, sticky="nw", pady=(6, 2))
                states_text = "\n".join(detail['states'][:5])  # Show top 5
                if len(detail['states']) > 5:
                    states_text += f"\n... and {len(detail['states']) - 5} more"
                ttk.Label(file_frame, text=states_text, font=("Helvetica", 8)).grid(row=3, column=1, sticky="w", padx=(10, 0), pady=(6, 2))
        
        # Separator
        ttk.Separator(main_frame, orient="horizontal").pack(fill="x", pady=15)
        
        # Full file path
        path_label = ttk.Label(main_frame, text="Full formatted file saved to:", font=("Helvetica", 10, "bold"))
        path_label.pack(anchor="w", pady=(0, 5))
        
        path_text = ttk.Label(main_frame, text=full_file_path, font=("Helvetica", 9), foreground="blue", wraplength=640)
        path_text.pack(anchor="w", pady=(0, 15))
        
        # Close button
        ttk.Button(main_frame, text="Close", command=self.destroy, width=20).pack(pady=(10, 0))
        
        self.focus_force()
        self.wait_window()

# ------------------------------
# Main app
# ------------------------------
class SplitAndFormatApp(tk.Tk):
    def __init__(self):
        super().__init__()
        if TTKBOOTSTRAP_AVAILABLE:
            try:
                self.style = Style(theme='flatly')
            except Exception:
                self.style = None

        self.title("Basel Data Tools- Split by Records & Format")
        self.geometry("560x420")
        self.resizable(False, False)

        header = ttk.Label(self, text="Split by Original Records + Formatting", font=("Helvetica", 16, "bold"))
        header.pack(pady=(12,8))
        ttk.Label(self, text="Select one unformatted file, choose split sizes, then configure mapping (one prompt) and finish.", wraplength=520).pack(pady=(0,8))

        btn_frame = ttk.Frame(self, padding=12)
        btn_frame.pack(fill="x")
        ttk.Button(btn_frame, text="📁 Select File to Split & Format", command=self.select_file, width=40).pack(pady=8)
        ttk.Button(btn_frame, text="❌ Exit", command=self.quit, width=40).pack(pady=8)

        self.status_var = StringVar(value="Ready")
        ttk.Label(self, textvariable=self.status_var).pack(anchor="w", padx=12)
        self.progress = ttk.Progressbar(self, mode='indeterminate')
        self.progress.pack(fill="x", padx=12, pady=(8,10))
        
        # Footer
        footer = ttk.Label(self, text="© 2025 Basel Hassan", 
                          font=("Helvetica", 8), foreground="gray")
        footer.pack(pady=(5,10))

    def select_file(self):
        input_file = filedialog.askopenfilename(
            title="Select a CSV or Excel file to split & format",
            filetypes=[("CSV and Excel", "*.csv *.xlsx *.xls"), ("CSV", "*.csv"), ("Excel", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        if not input_file:
            return
        # run heavy work in a thread
        t = threading.Thread(target=self._process_file_flow, args=(input_file,), daemon=True)
        t.start()

    def _process_file_flow(self, input_file):
        try:
            self.status_var.set("Reading file...")
            self.progress.start(8)
            self.update_idletasks()

            ext = os.path.splitext(input_file)[1].lower()
            file_name = os.path.splitext(os.path.basename(input_file))[0]
            if ext in ['.xlsx', '.xls']:
                df = pd.read_excel(input_file, dtype=str)
            else:
                # CSV reading with enc fallback
                try:
                    df = pd.read_csv(input_file, dtype=str, encoding='utf-8')
                except UnicodeDecodeError:
                    try:
                        df = pd.read_csv(input_file, dtype=str, encoding='latin-1')
                    except UnicodeDecodeError:
                        df = pd.read_csv(input_file, dtype=str, encoding='cp1252')

            total_records = len(df)
            if total_records == 0:
                messagebox.showerror("Empty File", "The selected file is empty.")
                self.progress.stop()
                self.status_var.set("Ready")
                return

            # ask split sizes
            self.progress.stop()
            self.status_var.set("Configure split...")
            config = RecordSplitConfig(self, total_records, file_name)
            if config.result != 'split':
                self.status_var.set("Ready")
                return
            splits = config.split_configs

            # BEFORE splitting: show mapping preview for the full file
            self.status_var.set("Preparing mapping preview...")
            self.progress.start(6)

            auto_mappings = get_auto_mappings(df)
            auto_phone_cols = find_phone_columns(df, max_columns=5)

            preview = MappingPreview(self, file_name, auto_mappings, auto_phone_cols, df, getattr(self, 'style', None))
            if preview.result == 'skip' or preview.result is None:
                # user chose skip -> abort entire operation
                self.progress.stop()
                self.status_var.set("Ready")
                return

            # Use final mapping selections for all splits and full formatted file
            final_mappings = preview.mappings
            final_phone_cols = preview.phone_cols
            final_custom_cols = preview.custom_columns

            if not final_phone_cols:
                messagebox.showwarning("No phone columns", "No phone columns chosen. Aborting split & format.")
                self.progress.stop()
                self.status_var.set("Ready")
                return

            # prepare output folders
            base_dir = os.path.dirname(input_file)
            split_folder = os.path.join(base_dir, "Split_by_Count")
            os.makedirs(split_folder, exist_ok=True)
            cleaned_folder = os.path.join(base_dir, "Cleaned")
            os.makedirs(cleaned_folder, exist_ok=True)

            # split & format each chunk using the selected mapping
            start_idx = 0
            created = []
            total_original_records = 0
            total_formatted_records = 0
            total_duplicates_removed = 0
            
            for idx, count in enumerate(splits, start=1):
                end_idx = start_idx + count
                split_df = df.iloc[start_idx:end_idx].reset_index(drop=True)
                start_idx = end_idx
                
                original_count = len(split_df)
                total_original_records += original_count

                # Map and format this split
                mapped = pd.DataFrame()
                # apply standard fields if mapped
                for std in ['First Name','Last Name','Address','City','State','Zip']:
                    if final_mappings.get(std) and final_mappings[std] in split_df.columns:
                        mapped[std] = split_df[final_mappings[std]]
                # add selected custom columns only
                for c in final_custom_cols:
                    if c in split_df.columns:
                        mapped[c] = split_df[c]
                # unpivot chosen phone columns
                rows = []
                for pcol in final_phone_cols:
                    if pcol not in split_df.columns:
                        continue
                    temp = mapped.copy()
                    temp['Phone'] = split_df[pcol].apply(clean_phone)
                    temp['List Name'] = file_name
                    temp = temp[temp['Phone'].notna()]
                    if not temp.empty:
                        rows.append(temp)
                if rows:
                    final_split_df = pd.concat(rows, ignore_index=True)
                    # ensure standard columns exist
                    for c in ['First Name','Last Name','Address','City','State','Zip','Phone','List Name']:
                        if c not in final_split_df.columns:
                            final_split_df[c] = ""
                    # reorder columns: standard + custom + Phone + List Name
                    final_cols = ['First Name','Last Name','Address','City','State','Zip'] + [c for c in final_custom_cols if c in final_split_df.columns] + ['Phone','List Name']
                    final_cols = [c for c in final_cols if c in final_split_df.columns]
                    final_split_df = final_split_df[final_cols]
                    # drop duplicates by phone within this split
                    before = len(final_split_df)
                    final_split_df = final_split_df.drop_duplicates(subset=['Phone'], keep='first')
                    after = len(final_split_df)
                    dup_removed = before - after
                    
                    total_formatted_records += after
                    total_duplicates_removed += dup_removed
                    
                    # Get state breakdown
                    state_breakdown = []
                    if 'State' in final_split_df.columns:
                        state_counts = final_split_df['State'].value_counts().head(10)
                        for s_idx, (state, count) in enumerate(state_counts.items(), 1):
                            state_breakdown.append(f"{s_idx}. {state} - {count:,}")
                    
                    out_path = os.path.join(split_folder, f"{file_name} - {idx}.csv")
                    final_split_df.to_csv(out_path, index=False)
                    created.append({
                        'file': os.path.basename(out_path), 
                        'original': original_count,
                        'formatted': after, 
                        'duplicates': dup_removed,
                        'states': state_breakdown
                    })
                else:
                    # no valid phones found in this split
                    out_path = os.path.join(split_folder, f"{file_name} - {idx}.csv")
                    split_df.to_csv(out_path, index=False)
                    created.append({
                        'file': os.path.basename(out_path), 
                        'original': original_count,
                        'formatted': 0, 
                        'duplicates': 0,
                        'states': []
                    })

            # Create full formatted dataset
            mapped_full = pd.DataFrame()
            for std in ['First Name','Last Name','Address','City','State','Zip']:
                if final_mappings.get(std) and final_mappings[std] in df.columns:
                    mapped_full[std] = df[final_mappings[std]]
            for c in final_custom_cols:
                if c in df.columns:
                    mapped_full[c] = df[c]
            rows_full = []
            for pcol in final_phone_cols:
                if pcol not in df.columns:
                    continue
                temp = mapped_full.copy()
                temp['Phone'] = df[pcol].apply(clean_phone)
                temp['List Name'] = file_name
                temp = temp[temp['Phone'].notna()]
                if not temp.empty:
                    rows_full.append(temp)
            if rows_full:
                final_full_df = pd.concat(rows_full, ignore_index=True)
                for c in ['First Name','Last Name','Address','City','State','Zip','Phone','List Name']:
                    if c not in final_full_df.columns:
                        final_full_df[c] = ""
                final_cols = ['First Name','Last Name','Address','City','State','Zip'] + [c for c in final_custom_cols if c in final_full_df.columns] + ['Phone','List Name']
                final_cols = [c for c in final_cols if c in final_full_df.columns]
                final_full_df = final_full_df[final_cols]
                before_full = len(final_full_df)
                final_full_df = final_full_df.drop_duplicates(subset=['Phone'], keep='first')
                dup_removed_full = before_full - len(final_full_df)
                full_out = os.path.join(cleaned_folder, f"{file_name}.csv")
                final_full_df.to_csv(full_out, index=False)
            else:
                # fallback: save raw full file if formatting failed
                full_out = os.path.join(cleaned_folder, f"{file_name}.csv")
                df.to_csv(full_out, index=False)
                dup_removed_full = 0

            self.progress.stop()
            self.status_var.set("Ready")
            
            # Show detailed summary dialog
            SplitSummaryDialog(
                self,
                total_original=total_original_records,
                total_formatted=total_formatted_records,
                total_duplicates=total_duplicates_removed,
                split_details=created,
                full_file_path=full_out
            )
        except Exception as e:
            import traceback
            self.progress.stop()
            self.status_var.set("Ready")
            messagebox.showerror("Error", f"Error: {e}\n\n{traceback.format_exc()}")

if __name__ == "__main__":
    app = SplitAndFormatApp()
    app.mainloop()