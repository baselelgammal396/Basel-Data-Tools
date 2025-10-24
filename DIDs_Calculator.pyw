
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import csv
import os
from collections import defaultdict
from datetime import datetime
import math

try:
    from ttkbootstrap import Style
    TTKBOOTSTRAP_AVAILABLE = True
except ImportError:
    TTKBOOTSTRAP_AVAILABLE = False

# AREA_CODE_TO_STATE mapping (shortened for brevity) - full mapping included
AREA_CODE_TO_STATE = {
    '201': 'NJ', '202': 'DC', '203': 'CT', '205': 'AL', '206': 'WA', '207': 'ME', '208': 'ID', '209': 'CA',
    '210': 'TX', '212': 'NY', '213': 'CA', '214': 'TX', '215': 'PA', '216': 'OH', '217': 'IL', '218': 'MN',
    '219': 'IN', '220': 'OH', '224': 'IL', '225': 'LA', '228': 'MS', '229': 'GA', '231': 'MI', '234': 'OH',
    '239': 'FL', '240': 'MD', '248': 'MI', '251': 'AL', '252': 'NC', '253': 'WA', '254': 'TX', '256': 'AL',
    '260': 'IN', '262': 'WI', '267': 'PA', '269': 'MI', '270': 'KY', '272': 'PA', '274': 'WI', '276': 'VA',
    '281': 'TX', '283': 'OH', '301': 'MD', '302': 'DE', '303': 'CO', '304': 'WV', '305': 'FL', '307': 'WY',
    '308': 'NE', '309': 'IL', '310': 'CA', '312': 'IL', '313': 'MI', '314': 'MO', '315': 'NY', '316': 'KS',
    '317': 'IN', '318': 'LA', '319': 'IA', '320': 'MN', '321': 'FL', '323': 'CA', '325': 'TX', '330': 'OH',
    '331': 'IL', '334': 'AL', '336': 'NC', '337': 'LA', '339': 'MA', '340': 'VI', '341': 'CA', '346': 'TX',
    '347': 'NY', '351': 'MA', '352': 'FL', '360': 'WA', '361': 'TX', '364': 'KY', '380': 'OH', '385': 'UT',
    '386': 'FL', '401': 'RI', '402': 'NE', '404': 'GA', '405': 'OK', '406': 'MT', '407': 'FL', '408': 'CA',
    '409': 'TX', '410': 'MD', '412': 'PA', '413': 'MA', '414': 'WI', '415': 'CA', '417': 'MO', '419': 'OH',
    '423': 'TN', '424': 'CA', '425': 'WA', '430': 'TX', '432': 'TX', '434': 'VA', '435': 'UT', '440': 'OH',
    '442': 'CA', '443': 'MD', '445': 'PA', '447': 'IL', '458': 'OR', '463': 'IN', '464': 'IL', '469': 'TX',
    '470': 'GA', '475': 'CT', '478': 'GA', '479': 'AR', '480': 'AZ', '484': 'PA', '501': 'AR', '502': 'KY',
    '503': 'OR', '504': 'LA', '505': 'NM', '507': 'MN', '508': 'MA', '509': 'WA', '510': 'CA', '512': 'TX',
    '513': 'OH', '515': 'IA', '516': 'NY', '517': 'MI', '518': 'NY', '520': 'AZ', '530': 'CA', '531': 'NE',
    '534': 'WI', '539': 'OK', '540': 'VA', '541': 'OR', '551': 'NJ', '557': 'MO', '559': 'CA', '561': 'FL',
    '562': 'CA', '563': 'IA', '564': 'WA', '567': 'OH', '570': 'PA', '571': 'VA', '573': 'MO', '574': 'IN',
    '575': 'NM', '580': 'OK', '582': 'PA', '585': 'NY', '586': 'MI', '601': 'MS', '602': 'AZ', '603': 'NH',
    '605': 'SD', '606': 'KY', '607': 'NY', '608': 'WI', '609': 'NJ', '610': 'PA', '612': 'MN', '614': 'OH',
    '615': 'TN', '616': 'MI', '617': 'MA', '618': 'IL', '619': 'CA', '620': 'KS', '623': 'AZ', '626': 'CA',
    '628': 'CA', '629': 'TN', '630': 'IL', '631': 'NY', '636': 'MO', '640': 'NJ', '641': 'IA', '646': 'NY',
    '650': 'CA', '651': 'MN', '657': 'CA', '659': 'AL', '660': 'MO', '661': 'CA', '662': 'MS', '667': 'MD',
    '669': 'CA', '678': 'GA', '680': 'NY', '681': 'WV', '682': 'TX', '689': 'FL', '701': 'ND', '702': 'NV',
    '703': 'VA', '704': 'NC', '706': 'GA', '707': 'CA', '708': 'IL', '712': 'IA', '713': 'TX', '714': 'CA',
    '715': 'WI', '716': 'NY', '717': 'PA', '718': 'NY', '719': 'CO', '720': 'CO', '724': 'PA', '725': 'NV',
    '727': 'FL', '730': 'IL', '731': 'TN', '732': 'NJ', '734': 'MI', '737': 'TX', '740': 'OH', '743': 'NC',
    '747': 'CA', '754': 'FL', '757': 'VA', '760': 'CA', '762': 'GA', '763': 'MN', '765': 'IN', '769': 'MS',
    '770': 'GA', '772': 'FL', '773': 'IL', '774': 'MA', '775': 'NV', '779': 'IL', '781': 'MA', '785': 'KS',
    '786': 'FL', '801': 'UT', '802': 'VT', '803': 'SC', '804': 'VA', '805': 'CA', '806': 'TX', '808': 'HI',
    '810': 'MI', '812': 'IN', '813': 'FL', '814': 'PA', '815': 'IL', '816': 'MO', '817': 'TX', '818': 'CA',
    '828': 'NC', '830': 'TX', '831': 'CA', '832': 'TX', '843': 'SC', '845': 'NY', '847': 'IL', '848': 'NJ',
    '850': 'FL', '854': 'SC', '856': 'NJ', '857': 'MA', '858': 'CA', '859': 'KY', '860': 'CT', '862': 'NJ',
    '863': 'FL', '864': 'SC', '865': 'TN', '870': 'AR', '872': 'IL', '878': 'PA', '901': 'TN', '903': 'TX',
    '904': 'FL', '906': 'MI', '907': 'AK', '908': 'NJ', '909': 'CA', '910': 'NC', '912': 'GA', '913': 'KS',
    '914': 'NY', '915': 'TX', '916': 'CA', '917': 'NY', '918': 'OK', '919': 'NC', '920': 'WI', '925': 'CA',
    '928': 'AZ', '929': 'NY', '930': 'IN', '931': 'TN', '934': 'NY', '936': 'TX', '937': 'OH', '938': 'AL',
    '940': 'TX', '941': 'FL', '947': 'MI', '949': 'CA', '951': 'CA', '952': 'MN', '954': 'FL', '956': 'TX',
    '959': 'CT', '970': 'CO', '971': 'OR', '972': 'TX', '973': 'NJ', '978': 'MA', '979': 'TX', '980': 'NC',
    '984': 'NC', '985': 'LA', '989': 'MI'
}

STATE_REGIONS = {
    'Northeast': {'CT', 'ME', 'MA', 'NH', 'RI', 'VT', 'NJ', 'NY', 'PA'},
    'Southeast': {'DE', 'FL', 'GA', 'MD', 'NC', 'SC', 'VA', 'DC', 'WV', 'AL', 'KY', 'MS', 'TN', 'AR', 'LA'},
    'Midwest': {'IL', 'IN', 'MI', 'OH', 'WI', 'IA', 'KS', 'MN', 'MO', 'NE', 'ND', 'SD'},
    'Southwest': {'AZ', 'NM', 'OK', 'TX'},
    'West': {'AK', 'CA', 'CO', 'HI', 'ID', 'MT', 'NV', 'OR', 'UT', 'WA', 'WY'}
}

REGION_COLORS = {
    'Northeast': '#3498db',
    'Southeast': '#e74c3c',
    'Midwest': '#f39c12',
    'Southwest': '#9b59b6',
    'West': '#2ecc71',
    'Unknown': '#95a5a6'
}

def get_state_region(state):
    for region, states in STATE_REGIONS.items():
        if state in states:
            return region
    return 'Unknown'

class AreaCodeCalculator(tk.Tk):
    def __init__(self):
        super().__init__()
        if TTKBOOTSTRAP_AVAILABLE:
            self.style = Style(theme='flatly')
        self.title("Basel Data Tools - DIDs Distribution Calculator")
        self.geometry("1200x700")
        self.resizable(True, True)
        self.area_code_entries = []
        self.leads_entries = []
        self.state_totals = {}
        self.current_data = []
        self.current_totals = {}
        self.all_results = []
        self.rounding_method = tk.StringVar(value="nearest")
        self.show_chart = tk.BooleanVar(value=True)
        self.create_widgets()

    def create_widgets(self):
        header_frame = ttk.Frame(self, padding=10)
        header_frame.pack(fill="x")
        ttk.Label(header_frame, text="📊 Area Code DIDs Distribution Calculator", font=("Helvetica", 16, "bold")).pack()
        ttk.Label(header_frame, text="Distribute total DIDs across area codes based on lead counts", font=("Helvetica", 9)).pack(pady=(2,0))

        paned = ttk.PanedWindow(self, orient=tk.HORIZONTAL)
        paned.pack(fill="both", expand=True, padx=8, pady=8)

        left_frame = ttk.LabelFrame(paned, text="📝 Input Area Codes & Leads", padding=8)
        paned.add(left_frame, weight=1)

        settings_frame = ttk.Frame(left_frame)
        settings_frame.pack(fill="x", pady=(0,8))

        dids_frame = ttk.Frame(settings_frame)
        dids_frame.pack(fill="x", pady=(0,8))
        tk.Label(dids_frame, text="🎯 Total DIDs:", font=("Helvetica", 11, "bold")).pack(side="left", padx=(0,8))
        self.total_dids_entry = ttk.Entry(dids_frame, width=12, font=("Helvetica", 12, "bold"))
        self.total_dids_entry.pack(side="left")
        self.total_dids_entry.insert(0, "0")

        round_frame = ttk.Frame(settings_frame)
        round_frame.pack(fill="x", pady=(4,6))
        ttk.Label(round_frame, text="⚙️ Rounding:", font=("Helvetica", 9, "bold")).pack(side="left", padx=(0,8))
        ttk.Radiobutton(round_frame, text="Always Round Up", variable=self.rounding_method, value="up").pack(side="left", padx=3)
        ttk.Radiobutton(round_frame, text="Always Round Down", variable=self.rounding_method, value="down").pack(side="left", padx=3)
        ttk.Radiobutton(round_frame, text="Normal (Nearest)", variable=self.rounding_method, value="nearest").pack(side="left", padx=3)

        ttk.Separator(left_frame, orient="horizontal").pack(fill="x", pady=(6,8))

        quick_frame = ttk.LabelFrame(left_frame, text="⚡ Quick Fill", padding=6)
        quick_frame.pack(fill="x", pady=(0,8))
        ttk.Button(quick_frame, text="📊 Distribute Evenly", command=self.distribute_evenly, width=20).pack(side="left", padx=4)
        ttk.Label(quick_frame, text="Top States:", font=("Helvetica", 9)).pack(side="left", padx=(12,4))
        self.top_states_count = ttk.Spinbox(quick_frame, from_=1, to=20, width=5)
        self.top_states_count.set(5)
        self.top_states_count.pack(side="left", padx=2)
        ttk.Button(quick_frame, text="🏆 Keep Top States Only", command=self.keep_top_states, width=22).pack(side="left", padx=6)

        paste_frame = ttk.Frame(left_frame)
        paste_frame.pack(fill="x", pady=(0,6))
        ttk.Label(paste_frame, text="💡 Tip: Copy 2 columns from Excel and paste here", font=("Helvetica", 8), foreground="blue").pack(anchor="w")

        header_table = ttk.Frame(left_frame)
        header_table.pack(fill="x", pady=(3,0))
        ttk.Label(header_table, text="Area Code", font=("Helvetica", 9, "bold"), width=13).grid(row=0, column=0, padx=4)
        ttk.Label(header_table, text="Leads", font=("Helvetica", 9, "bold"), width=13).grid(row=0, column=1, padx=4)

        input_canvas = tk.Canvas(left_frame, height=300, highlightthickness=0)
        input_vsb = ttk.Scrollbar(left_frame, orient="vertical", command=input_canvas.yview)
        input_frame = ttk.Frame(input_canvas)
        input_frame.bind("<Configure>", lambda e: input_canvas.configure(scrollregion=input_canvas.bbox("all")))
        input_canvas.create_window((0,0), window=input_frame, anchor="nw")
        input_canvas.configure(yscrollcommand=input_vsb.set)
        input_canvas.pack(side="left", fill="both", expand=True, pady=(3,8))
        input_vsb.pack(side="right", fill="y", pady=(3,8))

        for i in range(10):
            self._add_input_row(input_frame, i)

        btn_frame = ttk.Frame(left_frame)
        btn_frame.pack(fill="x", pady=(6,0))
        ttk.Button(btn_frame, text="+ Add Row", command=lambda: self._add_input_row(input_frame, len(self.area_code_entries)), width=12).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="🗑️ Clear", command=self.clear_inputs, width=12).pack(side="left", padx=2)
        ttk.Button(btn_frame, text="🔢 Calculate", command=self.calculate, width=20).pack(side="right", padx=2)

        right_frame = ttk.LabelFrame(paned, text="📊 DIDs Distribution Results", padding=8)
        paned.add(right_frame, weight=2)

        filter_frame = ttk.LabelFrame(right_frame, text="🔍 Filters", padding=8)
        filter_frame.pack(fill="x", pady=(0,8))

        state_filter_frame = ttk.Frame(filter_frame)
        state_filter_frame.pack(side="left", padx=(0,15))
        ttk.Label(state_filter_frame, text="State:", font=("Helvetica", 9)).pack(side="left", padx=(0,5))
        self.state_filter = ttk.Combobox(state_filter_frame, width=12, state="readonly")
        self.state_filter.pack(side="left")
        self.state_filter.bind('<<ComboboxSelected>>', lambda e: self.apply_filters())

        min_filter_frame = ttk.Frame(filter_frame)
        min_filter_frame.pack(side="left", padx=(8,10))
        ttk.Label(min_filter_frame, text="Min DIDs:", font=("Helvetica", 9)).pack(side="left", padx=(0,5))
        self.min_dids_filter = ttk.Entry(min_filter_frame, width=8)
        self.min_dids_filter.pack(side="left")
        self.min_dids_filter.bind('<KeyRelease>', lambda e: self.apply_filters())

        ttk.Button(filter_frame, text="↻ Reset Filters", command=self.reset_filters, width=15).pack(side="left", padx=6)

        self.stats_label = ttk.Label(right_frame, text="Calculate to see results...", font=("Helvetica", 10), foreground="gray")
        self.stats_label.pack(pady=(5,8))

        notebook = ttk.Notebook(right_frame)
        notebook.pack(fill="both", expand=True, pady=(4,8))

        results_tab = ttk.Frame(notebook)
        notebook.add(results_tab, text="📋 Area Code Distribution")

        tree_container = ttk.Frame(results_tab, padding=5)
        tree_container.pack(fill="both", expand=True)

        self.results_tree = ttk.Treeview(tree_container, columns=('area_code','state','leads','percentage','dids'), show='headings', height=12)
        self.results_tree.heading('area_code', text='Area Code')
        self.results_tree.heading('state', text='State')
        self.results_tree.heading('leads', text='Leads')
        self.results_tree.heading('percentage', text='% of Total')
        self.results_tree.heading('dids', text='DIDs')
        self.results_tree.column('area_code', width=120, anchor='center')
        self.results_tree.column('state', width=100, anchor='center')
        self.results_tree.column('leads', width=120, anchor='center')
        self.results_tree.column('percentage', width=120, anchor='center')
        self.results_tree.column('dids', width=120, anchor='center')

        vsb = ttk.Scrollbar(tree_container, orient="vertical", command=self.results_tree.yview)
        hsb = ttk.Scrollbar(tree_container, orient="horizontal", command=self.results_tree.xview)
        self.results_tree.configure(yscrollcommand=vsb.set, xscrollcommand=hsb.set)
        self.results_tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns")
        hsb.grid(row=1, column=0, sticky="ew")
        tree_container.grid_rowconfigure(0, weight=1)
        tree_container.grid_columnconfigure(0, weight=1)

        state_tab = ttk.Frame(notebook)
        notebook.add(state_tab, text="🗺️ State Summary")
        state_container = ttk.Frame(state_tab, padding=5)
        state_container.pack(fill="both", expand=True)

        self.state_tree = ttk.Treeview(state_container, columns=('state','area_codes','total_leads','total_dids','percentage'), show='headings', height=12)
        self.state_tree.heading('state', text='State')
        self.state_tree.heading('area_codes', text='# Area Codes')
        self.state_tree.heading('total_leads', text='Total Leads')
        self.state_tree.heading('total_dids', text='Total DIDs')
        self.state_tree.heading('percentage', text='% of Total')
        self.state_tree.column('state', width=100, anchor='center')
        self.state_tree.column('area_codes', width=120, anchor='center')
        self.state_tree.column('total_leads', width=120, anchor='center')
        self.state_tree.column('total_dids', width=120, anchor='center')
        self.state_tree.column('percentage', width=120, anchor='center')
        state_vsb = ttk.Scrollbar(state_container, orient="vertical", command=self.state_tree.yview)
        self.state_tree.configure(yscrollcommand=state_vsb.set)
        self.state_tree.grid(row=0, column=0, sticky="nsew")
        state_vsb.grid(row=0, column=1, sticky="ns")
        state_container.grid_rowconfigure(0, weight=1)
        state_container.grid_columnconfigure(0, weight=1)

        chart_tab = ttk.Frame(notebook)
        notebook.add(chart_tab, text="📊 Visual Chart")
        chart_container = ttk.Frame(chart_tab, padding=10)
        chart_container.pack(fill="both", expand=True)
        self.chart_canvas = tk.Canvas(chart_container, bg='white', highlightthickness=1, highlightbackground='#ddd')
        self.chart_canvas.pack(fill="both", expand=True)

        action_frame = ttk.Frame(right_frame)
        action_frame.pack(fill="x", pady=(8,0))
        ttk.Button(action_frame, text="📋 Copy Results", command=self.copy_results, width=15).pack(side="left", padx=2)
        ttk.Button(action_frame, text="💾 Export CSV", command=self.export_csv, width=15).pack(side="left", padx=2)

        footer = ttk.Label(self, text="© 2025 Basel Hassan", font=("Helvetica", 8), foreground="gray")
        footer.pack(pady=(3,10))

    def _add_input_row(self, parent, index):
        row_frame = ttk.Frame(parent)
        row_frame.pack(fill="x", pady=1)
        area_code_entry = ttk.Entry(row_frame, width=13, font=("Helvetica", 9))
        area_code_entry.grid(row=0, column=0, padx=4)
        area_code_entry.bind('<Control-v>', lambda e: self.handle_paste(e, index))
        area_code_entry.bind('<Command-v>', lambda e: self.handle_paste(e, index))
        leads_entry = ttk.Entry(row_frame, width=13, font=("Helvetica", 9))
        leads_entry.grid(row=0, column=1, padx=4)
        self.area_code_entries.append(area_code_entry)
        self.leads_entries.append(leads_entry)

    def handle_paste(self, event, start_index):
        try:
            clipboard_data = self.clipboard_get()
            lines = clipboard_data.strip().split('\n')
            for i, line in enumerate(lines):
                current_index = start_index + i
                while current_index >= len(self.area_code_entries):
                    parent = self.area_code_entries[-1].master.master
                    self._add_input_row(parent, len(self.area_code_entries))
                parts = line.split('\t') if '\t' in line else line.split()
                if len(parts) >= 2:
                    self.area_code_entries[current_index].delete(0, tk.END)
                    self.area_code_entries[current_index].insert(0, parts[0].strip())
                    self.leads_entries[current_index].delete(0, tk.END)
                    self.leads_entries[current_index].insert(0, parts[1].strip())
                elif len(parts) == 1:
                    self.area_code_entries[current_index].delete(0, tk.END)
                    self.area_code_entries[current_index].insert(0, parts[0].strip())
            return "break"
        except:
            pass

    def distribute_evenly(self):
        filled_count = sum(1 for entry in self.area_code_entries if entry.get().strip())
        if filled_count == 0:
            messagebox.showinfo("No Area Codes", "Please enter some area codes first.")
            return
        even_value = 1000
        for i, entry in enumerate(self.area_code_entries):
            if entry.get().strip():
                self.leads_entries[i].delete(0, tk.END)
                self.leads_entries[i].insert(0, str(even_value))
        messagebox.showinfo("Distributed", f"Set {even_value} leads for each area code.")

    def keep_top_states(self):
        try:
            top_n = int(self.top_states_count.get())
            if top_n < 1:
                top_n = 5
        except:
            top_n = 5
        data = []
        for area_entry, leads_entry in zip(self.area_code_entries, self.leads_entries):
            area_code = area_entry.get().strip()
            leads_str = leads_entry.get().strip()
            if not area_code or not leads_str:
                continue
            area_code = ''.join(filter(str.isdigit, area_code))[:3]
            if len(area_code) != 3:
                continue
            try:
                leads = int(''.join(filter(str.isdigit, leads_str)))
            except:
                continue
            state = AREA_CODE_TO_STATE.get(area_code, 'Unknown')
            data.append({'area_code': area_code, 'state': state, 'leads': leads})
        if not data:
            messagebox.showinfo("No Data", "Please enter some area codes with leads first.")
            return
        state_totals = {}
        for item in data:
            state = item['state']
            state_totals[state] = state_totals.get(state, 0) + item['leads']
        top_states = sorted(state_totals.items(), key=lambda x: -x[1])[:top_n]
        top_state_names = [s for s, _ in top_states]
        filtered_data = [item for item in data if item['state'] in top_state_names]
        if not filtered_data:
            messagebox.showwarning("No Results", "No area codes found for top states.")
            return
        self.clear_inputs()
        for i, item in enumerate(filtered_data):
            if i >= len(self.area_code_entries):
                parent = self.area_code_entries[-1].master.master
                self._add_input_row(parent, len(self.area_code_entries))
            self.area_code_entries[i].insert(0, item['area_code'])
            self.leads_entries[i].insert(0, str(item['leads']))
        state_list = ', '.join(top_state_names[:5])
        if len(top_state_names) > 5:
            state_list += f", +{len(top_state_names)-5} more"
        messagebox.showinfo("Top States Filtered", f"Kept {len(filtered_data)} area codes from top {top_n} states:\n\n{state_list}")

    def clear_inputs(self):
        for entry in self.area_code_entries + self.leads_entries:
            entry.delete(0, tk.END)
        self.clear_results()

    def clear_results(self):
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        for item in self.state_tree.get_children():
            self.state_tree.delete(item)
        self.stats_label.config(text="Calculate to see results...", foreground="gray")
        self.chart_canvas.delete("all")
        self.all_results = []

    def apply_rounding(self, value):
        method = self.rounding_method.get()
        if method == "up":
            return math.ceil(value)
        elif method == "down":
            return math.floor(value)
        else:
            return round(value)

    def calculate(self):
        self.clear_results()
        total_dids_str = self.total_dids_entry.get().strip()
        try:
            total_dids = int(''.join(filter(str.isdigit, total_dids_str)))
            if total_dids <= 0:
                raise ValueError()
        except:
            messagebox.showerror("Invalid Input", "Please enter a valid total number of DIDs.")
            return
        data = []
        total_leads = 0
        for area_entry, leads_entry in zip(self.area_code_entries, self.leads_entries):
            area_code = area_entry.get().strip()
            leads_str = leads_entry.get().strip()
            if not area_code:
                continue
            area_code = ''.join(filter(str.isdigit, area_code))[:3]
            if len(area_code) != 3:
                continue
            try:
                leads = int(''.join(filter(str.isdigit, leads_str))) if leads_str else 0
            except:
                leads = 0
            if leads <= 0:
                continue
            state = AREA_CODE_TO_STATE.get(area_code, 'Unknown')
            region = get_state_region(state)
            data.append({'area_code': area_code, 'state': state, 'region': region, 'leads': leads})
            total_leads += leads
        if not data:
            messagebox.showwarning("No Data", "Please enter at least one area code with leads.")
            return
        distributed_dids = 0
        for item in data:
            percentage = (item['leads'] / total_leads) * 100
            raw_dids = (item['leads'] / total_leads) * total_dids
            dids_allocated = self.apply_rounding(raw_dids)
            if dids_allocated == 0 and item['leads'] > 0:
                dids_allocated = 1
            item['percentage'] = percentage
            item['dids'] = dids_allocated
            distributed_dids += dids_allocated
        diff = total_dids - distributed_dids
        if diff != 0 and data:
            data.sort(key=lambda x: x['dids'], reverse=True)
            data[0]['dids'] += diff
        actual_distributed = sum(item['dids'] for item in data)
        data.sort(key=lambda x: (-x['dids'], x['area_code']))
        self.all_results = data
        self.current_totals = {'leads': total_leads, 'dids': actual_distributed, 'target_dids': total_dids}
        state_data = {}
        for item in data:
            state = item['state']
            if state not in state_data:
                state_data[state] = {'area_codes': [], 'total_leads': 0, 'total_dids': 0, 'region': get_state_region(state)}
        for item in data:
            state = item['state']
            state_data[state]['area_codes'].append(item['area_code'])
            state_data[state]['total_leads'] += item['leads']
            state_data[state]['total_dids'] += item['dids']
        self.state_totals = state_data
        states = ['All States'] + sorted(set(item['state'] for item in data))
        self.state_filter['values'] = states
        self.state_filter.set('All States')
        self.display_results(data)
        self.draw_chart(data)

    def apply_filters(self):
        if not self.all_results:
            return
        filtered_data = self.all_results.copy()
        state_filter = self.state_filter.get()
        if state_filter and state_filter != 'All States':
            filtered_data = [item for item in filtered_data if item['state'] == state_filter]
        min_dids_str = self.min_dids_filter.get().strip()
        if min_dids_str:
            try:
                min_dids = int(min_dids_str)
                filtered_data = [item for item in filtered_data if item['dids'] >= min_dids]
            except:
                pass
        self.display_results(filtered_data, filtered=True)

    def reset_filters(self):
        self.state_filter.set('All States')
        self.min_dids_filter.delete(0, tk.END)
        if self.all_results:
            self.display_results(self.all_results)

    def display_results(self, data, filtered=False):
        for item in self.results_tree.get_children():
            self.results_tree.delete(item)
        if not data:
            self.stats_label.config(text="No results to display", foreground="gray")
            return
        total_dids = sum(item.get('dids', 0) for item in data)
        total_leads = sum(item.get('leads', 0) for item in data)
        unique_states = len(set(item.get('state', 'Unknown') for item in data))
        filter_text = " (Filtered)" if filtered else ""
        self.stats_label.config(text=f"✅ Total DIDs: {total_dids:,}  |  📍 Area Codes: {len(data)}  |  🗺️ States: {unique_states}{filter_text}", foreground="green", font=("Helvetica", 10, "bold"))
        for idx, item in enumerate(data):
            tag = 'evenrow' if idx % 2 == 0 else 'oddrow'
            self.results_tree.insert('', 'end', values=(item.get('area_code',''), item.get('state',''), f"{item.get('leads',0):,}", f"{item.get('percentage',0):.1f}%", f"{item.get('dids',0):,}"), tags=(tag,))
        self.results_tree.tag_configure('evenrow', background='#f0f0f0')
        self.results_tree.tag_configure('oddrow', background='white')
        if not filtered and hasattr(self, 'state_totals') and self.state_totals:
            for item in self.state_tree.get_children():
                self.state_tree.delete(item)
            sorted_states = sorted(self.state_totals.items(), key=lambda x: (-x[1].get('total_dids',0), x[0]))
            total_dids_all = self.current_totals.get('dids', 1)
            if total_dids_all == 0:
                total_dids_all = 1
            for idx, (state, info) in enumerate(sorted_states):
                percentage = (info.get('total_dids',0) / total_dids_all) * 100
                tag = 'evenrow' if idx % 2 == 0 else 'oddrow'
                self.state_tree.insert('', 'end', values=(state, len(info.get('area_codes',[])), f"{info.get('total_leads',0):,}", f"{info.get('total_dids',0):,}", f"{percentage:.1f}%"), tags=(tag,))
            self.state_tree.tag_configure('evenrow', background='#e8f4f8')
            self.state_tree.tag_configure('oddrow', background='white')

    def lighten_color(self, hex_color):
        try:
            hex_color = hex_color.lstrip('#')
            r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0,2,4))
            r = int(r + (255 - r) * 0.7)
            g = int(g + (255 - g) * 0.7)
            b = int(b + (255 - b) * 0.7)
            return f'#{r:02x}{g:02x}{b:02x}'
        except:
            return '#f0f0f0'

    def draw_chart(self, data):
        self.chart_canvas.delete("all")
        if not data:
            return
        width = self.chart_canvas.winfo_width()
        height = self.chart_canvas.winfo_height()
        if width <= 1 or height <= 1:
            self.chart_canvas.update()
            width = self.chart_canvas.winfo_width()
            height = self.chart_canvas.winfo_height()
        chart_data = sorted(data, key=lambda x: -x.get('dids',0))[:15]
        if not chart_data:
            return
        left_margin, right_margin, top_margin, bottom_margin = 80, 20, 40, 100
        chart_width = width - left_margin - right_margin
        chart_height = height - top_margin - bottom_margin
        if chart_width <= 0 or chart_height <= 0:
            return
        self.chart_canvas.create_text(width//2, 20, text="Top Area Codes by DIDs Allocated", font=("Helvetica", 12, "bold"))
        max_dids = max(item.get('dids',0) for item in chart_data)
        bar_width = chart_width / len(chart_data) * 0.7
        spacing = chart_width / len(chart_data)
        colors = ['#3498db', '#2ecc71', '#e74c3c', '#f39c12', '#9b59b6', '#1abc9c', '#34495e', '#e67e22', '#95a5a6', '#c0392b', '#27ae60', '#2980b9', '#8e44ad', '#d35400', '#16a085']
        for i, item in enumerate(chart_data):
            x = left_margin + i * spacing + spacing / 2
            bar_height = (item.get('dids',0) / max_dids) * chart_height if max_dids else 0
            y1 = top_margin + chart_height - bar_height
            y2 = top_margin + chart_height
            color = colors[i % len(colors)]
            self.chart_canvas.create_rectangle(x - bar_width/2, y1, x + bar_width/2, y2, fill=color, outline='#333', width=1)
            self.chart_canvas.create_text(x, y1 - 5, text=str(item.get('dids',0)), font=("Helvetica", 8, "bold"), anchor='s')
            self.chart_canvas.create_text(x, y2 + 10, text=item.get('area_code',''), font=("Helvetica", 9, "bold"), angle=45, anchor='ne')
            self.chart_canvas.create_text(x, y2 + 25, text=item.get('state',''), font=("Helvetica", 7), angle=45, anchor='ne', fill='gray')
        self.chart_canvas.create_line(left_margin, top_margin, left_margin, top_margin + chart_height, width=2)
        self.chart_canvas.create_line(left_margin, top_margin + chart_height, left_margin + chart_width, top_margin + chart_height, width=2)
        for i in range(5):
            y = top_margin + chart_height - (i * chart_height / 4)
            value = int(i * max_dids / 4) if max_dids else 0
            self.chart_canvas.create_text(left_margin - 10, y, text=str(value), font=("Helvetica", 8), anchor='e')
            self.chart_canvas.create_line(left_margin - 5, y, left_margin, y, width=1)

    def copy_results(self):
        if not self.all_results:
            messagebox.showwarning("No Results", "Please calculate first.")
            return
        try:
            text = "Area Code\tState\tRegion\tLeads\tPercentage\tDIDs Allocated\n"
            for item in self.all_results:
                text += f"{item.get('area_code','')}\t{item.get('state','')}\t{item.get('region','')}\t{item.get('leads',0)}\t{item.get('percentage',0):.1f}%\t{item.get('dids',0)}\n"
            text += "\n--- DIDs by State ---\n"
            text += "State\tRegion\tArea Codes\tTotal Leads\tTotal DIDs\tPercentage\n"
            total_dids_all = self.current_totals.get('dids', 0) or 0
            denom = total_dids_all if total_dids_all else 1
            if hasattr(self, 'state_totals') and self.state_totals:
                for state, info in sorted(self.state_totals.items(), key=lambda x: -x[1].get('total_dids', 0)):
                    percentage = (info.get('total_dids', 0) / denom) * 100 if denom else 0.0
                    text += f"{state}\t{info.get('region','')}\t{len(info.get('area_codes', []))}\t{info.get('total_leads',0)}\t{info.get('total_dids',0)}\t{percentage:.1f}%\n"
            text += f"\nTOTAL DIDs:\t{self.current_totals.get('dids',0)}\n"
            text += f"Rounding Method:\t{self.rounding_method.get()}\n"
            self.clipboard_clear()
            self.clipboard_append(text)
            self.update()
            messagebox.showinfo("✅ Copied!", f"Results copied to clipboard!\n\n• {len(self.all_results)} area codes\n• {len(self.state_totals) if hasattr(self, 'state_totals') else 0} states\n• {self.current_totals.get('dids',0):,} total DIDs")
        except Exception as e:
            messagebox.showerror("Copy Error", f"Failed to copy:\n{str(e)}")

    def export_csv(self):
        if not self.all_results:
            messagebox.showwarning("No Results", "Please calculate first.")
            return
        filename = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV files","*.csv"), ("All files","*.*")], initialfile=f"dids_distribution_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
        if not filename:
            return
        try:
            with open(filename, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                writer.writerow(['Area Code','State','Region','Leads','Percentage','DIDs Allocated'])
                for item in self.all_results:
                    writer.writerow([item.get('area_code',''), item.get('state',''), item.get('region',''), item.get('leads',0), f"{item.get('percentage',0):.1f}%", item.get('dids',0)])
                writer.writerow([])
                writer.writerow(['--- DIDs by State ---'])
                writer.writerow(['State','Region','# Area Codes','Total Leads','Total DIDs','Percentage'])
                total_dids_all = self.current_totals.get('dids', 0) or 0
                denom = total_dids_all if total_dids_all else 1
                if hasattr(self, 'state_totals') and self.state_totals:
                    for state, info in sorted(self.state_totals.items(), key=lambda x: -x[1].get('total_dids',0)):
                        writer.writerow([state, info.get('region',''), len(info.get('area_codes',[])), info.get('total_leads',0), info.get('total_dids',0), f"{(info.get('total_dids',0)/denom)*100:.1f}%"])
                writer.writerow([])
                writer.writerow(['TOTAL DIDs', self.current_totals.get('dids',0)])
                writer.writerow(['Rounding Method', self.rounding_method.get()])
            messagebox.showinfo("Exported", f"Results exported to:\n{filename}")
        except Exception as e:
            messagebox.showerror("Export Error", f"Failed to export:\n{str(e)}")

if __name__ == "__main__":
    app = AreaCodeCalculator()
    app.mainloop()
