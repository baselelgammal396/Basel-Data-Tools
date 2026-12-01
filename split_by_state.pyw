import pandas as pd
import os
import re
import tkinter as tk
from tkinter import messagebox, filedialog, ttk, StringVar, BooleanVar
try:
    from ttkbootstrap import Style
    TTKBOOTSTRAP_AVAILABLE = True
except ImportError:
    TTKBOOTSTRAP_AVAILABLE = False

def find_matching_column(col_name):
    """Find which standard column a header should map to based on patterns."""
    col_name_lower = col_name.lower()
    
    if re.search(r'zip|postal|zp', col_name_lower):
        return 'Zip'
    if re.search(r'city', col_name_lower):
        return 'City'
    if re.search(r'state', col_name_lower):
        return 'State'
    if re.search(r'phone|\bph\b|mobile|landline|wireless', col_name_lower):
        return 'Phone'
    if re.search(r'first.*name|name.*first', col_name_lower):
        return 'First Name'
    if re.search(r'last.*name|name.*last', col_name_lower):
        return 'Last Name'
    if re.search(r'list.*name', col_name_lower):
        return 'List Name'
    
    if re.search(r'name|owner', col_name_lower):
        return 'First Name'
    
    if re.search(r'address|street|addr|line.*1|line_1|first.*line', col_name_lower):
        return 'Address'
    
    return None

class StateSelectionDialog(tk.Toplevel):
    def __init__(self, parent, states_with_counts, file_name):
        super().__init__(parent)
        self.parent = parent
        self.file_name = file_name
        self.states_with_counts = states_with_counts
        self.result = None
        self.selected_states = []
        self.include_others = False
        
        self.title("Select States to Split")
        self.geometry("700x800")
        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        
        # Configure background
        self.configure(bg='#f5f6fa')
        
        # Main container
        main_frame = tk.Frame(self, bg='#f5f6fa')
        main_frame.pack(fill="both", expand=True, padx=30, pady=25)
        
        # Header with icon
        header_frame = tk.Frame(main_frame, bg='#f5f6fa')
        header_frame.pack(pady=(0, 20))
        
        icon_label = tk.Label(header_frame, text="🗺️", font=("Segoe UI", 42), bg='#f5f6fa')
        icon_label.pack()
        
        title_label = tk.Label(header_frame, text="Select States to Split", 
                              font=("Segoe UI", 18, "bold"), bg='#f5f6fa')
        title_label.pack(pady=(8, 0))
        
        file_label = tk.Label(header_frame, text=f"File: {file_name}", 
                             font=("Segoe UI", 10), bg='#f5f6fa', fg='#7f8c8d')
        file_label.pack(pady=(4, 0))
        
        count_label = tk.Label(header_frame, 
                              text=f"Total States Found: {len(states_with_counts)}", 
                              font=("Segoe UI", 10, "bold"), bg='#f5f6fa', fg='#3498db')
        count_label.pack(pady=(2, 0))
        
        # Instructions
        inst_label = tk.Label(main_frame, 
                             text="Select the states you want to create separate files for:", 
                             font=("Segoe UI", 9), bg='#f5f6fa', fg='#2c3e50')
        inst_label.pack(anchor="w", pady=(0, 10))
        
        # Search and actions frame
        search_frame = tk.Frame(main_frame, bg='#f5f6fa')
        search_frame.pack(fill="x", pady=(0, 10))
        
        tk.Label(search_frame, text="Search:", font=("Segoe UI", 9), 
                bg='#f5f6fa').pack(side="left", padx=(0, 5))
        
        self.search_var = StringVar()
        self.search_var.trace('w', self._filter_states)
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, 
                               width=25, font=("Segoe UI", 9))
        search_entry.pack(side="left", padx=(0, 10))
        
        tk.Button(search_frame, text="Select All", command=self._select_all, 
                 font=("Segoe UI", 8), bg='#3498db', fg='#ffffff', 
                 relief="flat", padx=12, pady=4, cursor="hand2").pack(side="left", padx=2)
        
        tk.Button(search_frame, text="Clear All", command=self._clear_all, 
                 font=("Segoe UI", 8), bg='#95a5a6', fg='#ffffff', 
                 relief="flat", padx=12, pady=4, cursor="hand2").pack(side="left", padx=2)
        
        # Scrollable state list
        list_frame = tk.Frame(main_frame, bg='#ffffff', relief="solid", borderwidth=1)
        list_frame.pack(fill="both", expand=True, pady=(0, 10))
        
        canvas = tk.Canvas(list_frame, highlightthickness=0, bg='#ffffff')
        vsb = tk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        self.states_inner = tk.Frame(canvas, bg='#ffffff')
        
        self.states_inner.bind("<Configure>", 
                              lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.states_inner, anchor="nw")
        canvas.configure(yscrollcommand=vsb.set)
        
        # Enable mousewheel scrolling
        def _on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind_all("<MouseWheel>", _on_mousewheel)
        
        canvas.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        
        # Create checkboxes for each state
        self.state_vars = {}
        self.state_widgets = []
        
        for state, count in states_with_counts:
            var = BooleanVar(value=False)
            frame = tk.Frame(self.states_inner, bg='#ffffff')
            frame.pack(fill="x", pady=3, padx=10)
            
            cb = tk.Checkbutton(frame, text=f"{state} ({count:,} records)", 
                               variable=var, font=("Segoe UI", 9), bg='#ffffff',
                               activebackground='#ffffff', cursor="hand2")
            cb.pack(side="left", anchor="w")
            
            self.state_vars[state] = var
            self.state_widgets.append({
                'frame': frame, 
                'state': state, 
                'count': count, 
                'var': var, 
                'checkbox': cb
            })
        
        # "Include all other states" option
        separator_frame = tk.Frame(main_frame, bg='#e0e0e0', height=1)
        separator_frame.pack(fill="x", pady=8)
        
        others_frame = tk.Frame(main_frame, bg='#f5f6fa')
        others_frame.pack(fill="x", pady=(0, 15))
        
        self.others_var = BooleanVar(value=False)
        tk.Checkbutton(others_frame, 
                      text="Include all remaining states in one file (named 'Other States')", 
                      variable=self.others_var, font=("Segoe UI", 9, "bold"), 
                      bg='#f5f6fa', activebackground='#f5f6fa', 
                      cursor="hand2").pack(side="left")
        
        # Action buttons
        action_frame = tk.Frame(main_frame, bg='#f5f6fa')
        action_frame.pack(fill="x")
        
        tk.Button(action_frame, text="✓ Split Files", command=self.on_split, 
                 font=("Segoe UI", 10, "bold"), bg='#2ecc71', fg='#ffffff',
                 relief="flat", padx=25, pady=10, cursor="hand2",
                 activebackground='#27ae60').pack(side="left", padx=5)
        
        tk.Button(action_frame, text="✕ Cancel", command=self.on_cancel, 
                 font=("Segoe UI", 10), bg='#95a5a6', fg='#ffffff',
                 relief="flat", padx=25, pady=10, cursor="hand2",
                 activebackground='#7f8c8d').pack(side="left", padx=5)
        
        # Footer
        footer = tk.Label(main_frame, 
                         text="© 2025 Basel Hassan", 
                         font=("Segoe UI", 8), bg='#f5f6fa', fg='#95a5a6')
        footer.pack(pady=(10, 0))
        
        # Center window
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")
        
        self.wait_window(self)
    
    def _filter_states(self, *args):
        """Filter state list based on search text"""
        search_text = self.search_var.get().lower()
        
        for widget_info in self.state_widgets:
            state = widget_info['state'].lower()
            if search_text in state:
                widget_info['frame'].pack(fill="x", pady=3, padx=10)
            else:
                widget_info['frame'].pack_forget()
    
    def _select_all(self):
        """Select all visible states"""
        for state, var in self.state_vars.items():
            var.set(True)
    
    def _clear_all(self):
        """Clear all selections"""
        for state, var in self.state_vars.items():
            var.set(False)
    
    def on_split(self):
        """Confirm selection and proceed"""
        selected = []
        for state, var in self.state_vars.items():
            if var.get():
                selected.append(state)
        
        if not selected and not self.others_var.get():
            messagebox.showwarning("No Selection", 
                                 "Please select at least one state or enable 'Include all remaining states'.")
            return
        
        self.selected_states = selected
        self.include_others = self.others_var.get()
        self.result = 'split'
        self.destroy()
    
    def on_cancel(self):
        """Cancel the operation"""
        self.result = 'cancel'
        self.destroy()


class SplitByStateApp(tk.Tk):
    def __init__(self):
        super().__init__()
        
        if TTKBOOTSTRAP_AVAILABLE:
            self.style = Style(theme='flatly')
        
        self.title("Basel Data Tools — Split by State")
        self.geometry("800x600")
        self.resizable(False, False)
        
        # Configure background
        self.configure(bg='#f5f6fa')
        
        # State mapping
        self.state_mapping = {
            'alabama': 'AL', 'al': 'AL', 'alaska': 'AK', 'ak': 'AK',
            'arizona': 'AZ', 'az': 'AZ', 'arkansas': 'AR', 'ar': 'AR',
            'california': 'CA', 'ca': 'CA', 'colorado': 'CO', 'co': 'CO',
            'connecticut': 'CT', 'ct': 'CT', 'delaware': 'DE', 'de': 'DE',
            'florida': 'FL', 'fl': 'FL', 'georgia': 'GA', 'ga': 'GA',
            'hawaii': 'HI', 'hi': 'HI', 'idaho': 'ID', 'id': 'ID',
            'illinois': 'IL', 'il': 'IL', 'indiana': 'IN', 'in': 'IN',
            'iowa': 'IA', 'ia': 'IA', 'kansas': 'KS', 'ks': 'KS',
            'kentucky': 'KY', 'ky': 'KY', 'louisiana': 'LA', 'la': 'LA',
            'maine': 'ME', 'me': 'ME', 'maryland': 'MD', 'md': 'MD',
            'massachusetts': 'MA', 'ma': 'MA', 'michigan': 'MI', 'mi': 'MI',
            'minnesota': 'MN', 'mn': 'MN', 'mississippi': 'MS', 'ms': 'MS',
            'missouri': 'MO', 'mo': 'MO', 'montana': 'MT', 'mt': 'MT',
            'nebraska': 'NE', 'ne': 'NE', 'nevada': 'NV', 'nv': 'NV',
            'new hampshire': 'NH', 'new_hampshire': 'NH', 'nh': 'NH',
            'new jersey': 'NJ', 'new_jersey': 'NJ', 'nj': 'NJ',
            'new mexico': 'NM', 'new_mexico': 'NM', 'nm': 'NM',
            'new york': 'NY', 'new_york': 'NY', 'ny': 'NY',
            'north carolina': 'NC', 'north_carolina': 'NC', 'nc': 'NC',
            'north dakota': 'ND', 'north_dakota': 'ND', 'nd': 'ND',
            'ohio': 'OH', 'oh': 'OH', 'oklahoma': 'OK', 'ok': 'OK',
            'oregon': 'OR', 'or': 'OR', 'pennsylvania': 'PA', 'pa': 'PA',
            'rhode island': 'RI', 'rhode_island': 'RI', 'ri': 'RI',
            'south carolina': 'SC', 'south_carolina': 'SC', 'sc': 'SC',
            'south dakota': 'SD', 'south_dakota': 'SD', 'sd': 'SD',
            'tennessee': 'TN', 'tn': 'TN', 'texas': 'TX', 'tx': 'TX',
            'utah': 'UT', 'ut': 'UT', 'vermont': 'VT', 'vt': 'VT',
            'virginia': 'VA', 'va': 'VA', 'washington': 'WA', 'wa': 'WA',
            'west virginia': 'WV', 'west_virginia': 'WV', 'wv': 'WV',
            'wisconsin': 'WI', 'wi': 'WI', 'wyoming': 'WY', 'wy': 'WY'
        }
        
        # Center window
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (400)
        y = (self.winfo_screenheight() // 2) - (300)
        self.geometry(f"800x600+{x}+{y}")
        
        self.create_ui()
    
    def create_ui(self):
        # Main container
        main_container = tk.Frame(self, bg='#f5f6fa')
        main_container.pack(fill="both", expand=True, padx=40, pady=30)
        
        # Header with icon
        header_frame = tk.Frame(main_container, bg='#f5f6fa')
        header_frame.pack(pady=(0, 25))
        
        icon = tk.Label(header_frame, text="🗺️", font=("Segoe UI", 48), bg='#f5f6fa')
        icon.pack()
        
        title = tk.Label(header_frame, text="Split by State", 
                        font=("Segoe UI", 20, "bold"), bg='#f5f6fa')
        title.pack(pady=(10, 0))
        
        subtitle = tk.Label(header_frame, 
                           text="Segment property leads by geographic state locations", 
                           font=("Segoe UI", 10), bg='#f5f6fa', fg='#7f8c8d')
        subtitle.pack(pady=(6, 0))
        
        # Info card
        info_card = tk.Frame(main_container, bg='#ffffff', relief="solid", borderwidth=1)
        info_card.pack(fill="x", pady=(0, 20), ipady=15, ipadx=20)
        
        info_text = """• Select a CSV file containing property lead data
• Choose which states to split into separate files
• Organize leads by geographic location for targeted campaigns"""
        
        tk.Label(info_card, text=info_text, font=("Segoe UI", 9), 
                bg='#ffffff', fg='#2c3e50', justify="left").pack(anchor="w", padx=10, pady=5)
        
        # Action button
        select_btn = tk.Button(main_container, text="📁  Select File to Split", 
                              command=self.select_file,
                              font=("Segoe UI", 11, "bold"), bg='#3498db', fg='#ffffff',
                              relief="flat", padx=30, pady=12, cursor="hand2",
                              activebackground='#2980b9', activeforeground='#ffffff')
        select_btn.pack(pady=(0, 15))
        
        # Status section
        status_frame = tk.Frame(main_container, bg='#f5f6fa')
        status_frame.pack(fill="x", pady=(10, 0))
        
        self.status_var = StringVar(value="Ready to split property leads by state")
        status_label = tk.Label(status_frame, textvariable=self.status_var, 
                               font=("Segoe UI", 9), bg='#f5f6fa', fg='#7f8c8d')
        status_label.pack(anchor="w")
        
        self.progress = tk.ttk.Progressbar(status_frame, mode='indeterminate')
        self.progress.pack(fill="x", pady=(6, 0))
        
        # Exit button
        exit_btn = tk.Button(main_container, text="✕  Exit", command=self.quit,
                            font=("Segoe UI", 10), bg='#95a5a6', fg='#ffffff',
                            relief="flat", padx=25, pady=10, cursor="hand2",
                            activebackground='#7f8c8d', activeforeground='#ffffff')
        exit_btn.pack(pady=(20, 10))
        
        # Footer
        footer = tk.Label(main_container, 
                         text="© 2025 Basel Hassan", 
                         font=("Segoe UI", 8), bg='#f5f6fa', fg='#95a5a6')
        footer.pack(pady=(5, 0))
    
    def select_file(self):
        input_file = filedialog.askopenfilename(
            title="Select CSV file containing property leads",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not input_file:
            return
        
        self.split_file(input_file)
    
    def normalize_state(self, state_value):
        if pd.isna(state_value):
            return None
        state_clean = str(state_value).strip().lower()
        return self.state_mapping.get(state_clean, str(state_value).strip().upper())
    
    def split_file(self, input_file):
        try:
            self.status_var.set("Reading property lead data...")
            self.progress.start(10)
            self.update_idletasks()
            
            # Read file
            df = pd.read_csv(input_file, dtype=str)
            file_name = os.path.splitext(os.path.basename(input_file))[0]
            
            # Map columns
            standard_cols = ['First Name', 'Last Name', 'Address', 'City', 'State', 
                           'Zip', 'Phone', 'List Name']
            new_df = pd.DataFrame()
            
            for col in df.columns:
                match = find_matching_column(col)
                if match:
                    if match not in new_df.columns:
                        new_df[match] = df[col]
                else:
                    new_df[col] = df[col]
            
            for col in standard_cols:
                if col not in new_df.columns:
                    new_df[col] = ""
            
            df = new_df
            
            # Check columns
            if 'State' not in df.columns or df['State'].dropna().empty:
                messagebox.showerror("Missing Data", 
                                   "The file does not contain a valid 'State' column!\n\n"
                                   "Please ensure your file has property location data.")
                self.progress.stop()
                self.status_var.set("Ready to split property leads by state")
                return
            
            # Normalize states
            self.status_var.set("Analyzing geographic distribution...")
            self.update_idletasks()
            
            df['State_Normalized'] = df['State'].apply(self.normalize_state)
            
            state_counts = df['State_Normalized'].value_counts()
            state_counts = state_counts[state_counts.index.notna()]
            state_counts = state_counts[state_counts.index.str.upper() != 'STATE']
            
            if len(state_counts) == 0:
                messagebox.showwarning("No Data", 
                                     "No valid states found in the property lead file!")
                self.progress.stop()
                self.status_var.set("Ready to split property leads by state")
                return
            
            # Show state selection dialog
            self.progress.stop()
            states_list = [(state, count) for state, count in state_counts.items()]
            
            selection_dialog = StateSelectionDialog(self, states_list, file_name)
            
            if selection_dialog.result != 'split':
                self.status_var.set("Ready to split property leads by state")
                return
            
            selected_states = selection_dialog.selected_states
            include_others = selection_dialog.include_others
            
            if not selected_states and not include_others:
                self.status_var.set("Ready to split property leads by state")
                return
            
            # Create output folder
            self.progress.start(10)
            output_folder = os.path.join(os.path.dirname(input_file), "Split_by_State")
            os.makedirs(output_folder, exist_ok=True)
            
            # Split and save selected states
            files_created = 0
            processed_states = set()
            
            for state in selected_states:
                self.status_var.set(f"Processing: {state} property leads")
                self.update_idletasks()
                
                state_df = df[df['State_Normalized'] == state]
                
                # Use original list name if available
                list_name_col = state_df['List Name'].dropna()
                if len(list_name_col) > 0 and list_name_col.iloc[0]:
                    base_name = str(list_name_col.iloc[0])
                else:
                    base_name = file_name
                
                state_df = state_df.drop(columns=['State_Normalized'])
                
                filename = f"{base_name} - {state}"
                output_file = os.path.join(output_folder, f"{filename}.csv")
                
                state_df.to_csv(output_file, index=False)
                files_created += 1
                processed_states.add(state)
            
            # Handle "Other States" if selected
            if include_others:
                self.status_var.set("Processing remaining state property leads...")
                self.update_idletasks()
                
                other_states_df = df[~df['State_Normalized'].isin(processed_states)]
                
                if len(other_states_df) > 0:
                    list_name_col = other_states_df['List Name'].dropna()
                    if len(list_name_col) > 0 and list_name_col.iloc[0]:
                        base_name = str(list_name_col.iloc[0])
                    else:
                        base_name = file_name
                    
                    other_states_df = other_states_df.drop(columns=['State_Normalized'])
                    
                    filename = f"{base_name} - Other States"
                    output_file = os.path.join(output_folder, f"{filename}.csv")
                    
                    other_states_df.to_csv(output_file, index=False)
                    files_created += 1
            
            self.progress.stop()
            self.status_var.set("Split complete!")
            
            messagebox.showinfo(
                "Split Complete",
                f"✓ Successfully split property leads into {files_created} files!\n\n"
                f"Selected states: {len(selected_states)}\n"
                f"Other states file: {'Yes' if include_others else 'No'}\n\n"
                f"Files saved in:\n{output_folder}"
            )
            
            self.status_var.set("Ready to split property leads by state")
            
        except Exception as e:
            import traceback
            self.progress.stop()
            messagebox.showerror("Error", 
                               f"Error processing property lead file:\n{str(e)}\n\n{traceback.format_exc()}")
            self.status_var.set("Ready to split property leads by state")

if __name__ == "__main__":
    app = SplitByStateApp()
    app.mainloop()