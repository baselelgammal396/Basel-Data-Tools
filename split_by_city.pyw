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
    if re.search(r'phone|\bph\b|mobile|landline', col_name_lower):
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

class CitySelectionDialog(tk.Toplevel):
    def __init__(self, parent, cities_with_counts, file_name):
        super().__init__(parent)
        self.parent = parent
        self.file_name = file_name
        self.cities_with_counts = cities_with_counts
        self.result = None
        self.selected_cities = []
        self.include_others = False
        
        self.title("Select Cities to Split")
        self.geometry("650x600")
        self.transient(parent)
        self.grab_set()
        self.protocol("WM_DELETE_WINDOW", self.on_cancel)
        
        # Header
        header_frame = ttk.Frame(self, padding=15)
        header_frame.pack(fill="x")
        ttk.Label(header_frame, text="Select Cities for Splitting", font=("Helvetica", 14, "bold")).pack(anchor="w")
        ttk.Label(header_frame, text=f"File: {file_name}", font=("Helvetica", 10)).pack(anchor="w", pady=(5,0))
        ttk.Label(header_frame, text=f"Total Cities Found: {len(cities_with_counts)}", font=("Helvetica", 10, "bold"), foreground="blue").pack(anchor="w", pady=(2,0))
        
        # Instructions
        ttk.Label(self, text="Check the cities you want to create separate files for:", font=("Helvetica", 9)).pack(anchor="w", padx=15, pady=(10,5))
        
        # Search box
        search_frame = ttk.Frame(self, padding=(15,5))
        search_frame.pack(fill="x")
        ttk.Label(search_frame, text="Search:").pack(side="left")
        self.search_var = StringVar()
        self.search_var.trace('w', self._filter_cities)
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="left", padx=(5,10))
        
        # Quick actions
        ttk.Button(search_frame, text="Select All", command=self._select_all, width=12).pack(side="left", padx=2)
        ttk.Button(search_frame, text="Clear All", command=self._clear_all, width=12).pack(side="left", padx=2)
        
        # Scrollable city list
        list_frame = ttk.Frame(self, padding=10)
        list_frame.pack(fill="both", expand=True)
        
        canvas = tk.Canvas(list_frame, highlightthickness=0)
        vsb = ttk.Scrollbar(list_frame, orient="vertical", command=canvas.yview)
        self.cities_inner = ttk.Frame(canvas)
        
        self.cities_inner.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=self.cities_inner, anchor="nw")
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
        
        # Create checkboxes for each city
        self.city_vars = {}
        self.city_widgets = []
        
        for city, count in cities_with_counts:
            var = BooleanVar(value=False)
            frame = ttk.Frame(self.cities_inner)
            frame.pack(fill="x", pady=2, padx=5)
            
            cb = ttk.Checkbutton(frame, text=f"{city} ({count:,} records)", variable=var)
            cb.pack(side="left", anchor="w")
            
            self.city_vars[city] = var
            self.city_widgets.append({'frame': frame, 'city': city, 'count': count, 'var': var, 'checkbox': cb})
        
        # "Include all other cities" option
        separator = ttk.Separator(self, orient="horizontal")
        separator.pack(fill="x", pady=10)
        
        others_frame = ttk.Frame(self, padding=(15,5))
        others_frame.pack(fill="x")
        
        self.others_var = BooleanVar(value=False)
        ttk.Checkbutton(others_frame, text="Include all remaining cities in one file (named 'Other Cities')", 
                       variable=self.others_var).pack(side="left")
        
        # Action buttons
        action_frame = ttk.Frame(self, padding=15)
        action_frame.pack(fill="x")
        
        ttk.Button(action_frame, text="✓ Split Files", command=self.on_split, width=15).pack(side="left", padx=5)
        ttk.Button(action_frame, text="✖ Cancel", command=self.on_cancel, width=15).pack(side="left", padx=5)
        
        self.wait_window(self)
    
    def _filter_cities(self, *args):
        """Filter city list based on search text"""
        search_text = self.search_var.get().lower()
        
        for widget_info in self.city_widgets:
            city = widget_info['city'].lower()
            if search_text in city:
                widget_info['frame'].pack(fill="x", pady=2, padx=5)
            else:
                widget_info['frame'].pack_forget()
    
    def _select_all(self):
        """Select all visible cities"""
        for city, var in self.city_vars.items():
            var.set(True)
    
    def _clear_all(self):
        """Clear all selections"""
        for city, var in self.city_vars.items():
            var.set(False)
    
    def on_split(self):
        """Confirm selection and proceed"""
        selected = []
        for city, var in self.city_vars.items():
            if var.get():
                selected.append(city)
        
        if not selected and not self.others_var.get():
            messagebox.showwarning("No Selection", "Please select at least one city or enable 'Include all remaining cities'.")
            return
        
        self.selected_cities = selected
        self.include_others = self.others_var.get()
        self.result = 'split'
        self.destroy()
    
    def on_cancel(self):
        """Cancel the operation"""
        self.result = 'cancel'
        self.destroy()


class SplitByCityApp(tk.Tk):
    def __init__(self):
        super().__init__()
        
        if TTKBOOTSTRAP_AVAILABLE:
            self.style = Style(theme='flatly')
        
        self.title("Basel Data Tools - Split by City")
        self.geometry("520x440")
        self.resizable(False, False)
        
        # Header
        header = ttk.Label(self, text="Split by City", font=("Helvetica", 18, "bold"))
        header.pack(pady=(18,6))
        
        subtitle = ttk.Label(self, text="Split your CSV file into separate files by city", 
                            font=("Helvetica", 10))
        subtitle.pack(pady=(0,12))
        
        # Buttons
        btn_frame = ttk.Frame(self, padding=12)
        btn_frame.pack(fill="x")
        
        ttk.Button(btn_frame, text="📁 Select File to Split", 
                  command=self.select_file, width=36).pack(pady=8)
        
        ttk.Button(btn_frame, text="❌ Exit", command=self.quit, 
                  width=36).pack(pady=(12,8))
        
        # Status
        status_frame = ttk.Frame(self, padding=(12,8))
        status_frame.pack(fill="x", pady=(6,12))
        self.status_var = StringVar(value="Ready to split file by city")
        ttk.Label(status_frame, textvariable=self.status_var).pack(anchor="w")
        self.progress = ttk.Progressbar(status_frame, mode='indeterminate')
        self.progress.pack(fill="x", pady=(6,0))
        
        # Footer
        footer = ttk.Label(self, text="© 2025 Basel Hassan", 
                          font=("Helvetica", 8), foreground="gray")
        footer.pack(pady=(10,15))
    
    def select_file(self):
        input_file = filedialog.askopenfilename(
            title="Select CSV file to split",
            filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
        )
        if not input_file:
            return
        
        self.split_file(input_file)
    
    def split_file(self, input_file):
        try:
            self.status_var.set("Reading file...")
            self.progress.start(10)
            self.update_idletasks()
            
            # Read file
            df = pd.read_csv(input_file, dtype=str)
            file_name = os.path.splitext(os.path.basename(input_file))[0]
            
            # Map columns to standard format
            standard_cols = ['First Name', 'Last Name', 'Address', 'City', 'State', 'Zip', 'Phone', 'List Name']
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
            
            # Check if City column exists
            if 'City' not in df.columns or df['City'].dropna().empty:
                messagebox.showerror("Error", "The file does not contain a valid 'City' column!")
                self.progress.stop()
                self.status_var.set("Ready to split file by city")
                return
            
            # Get unique cities with counts
            self.status_var.set("Analyzing cities...")
            self.update_idletasks()
            
            city_counts = df['City'].value_counts()
            # Filter out empty/null cities and the header word itself
            city_counts = city_counts[city_counts.index.notna()]
            city_counts = city_counts[city_counts.index.str.lower() != 'city']
            
            if len(city_counts) == 0:
                messagebox.showwarning("No Data", "No valid cities found in the file!")
                self.progress.stop()
                self.status_var.set("Ready to split file by city")
                return
            
            # Show city selection dialog
            self.progress.stop()
            cities_list = [(city, count) for city, count in city_counts.items()]
            
            selection_dialog = CitySelectionDialog(self, cities_list, file_name)
            
            if selection_dialog.result != 'split':
                self.status_var.set("Ready to split file by city")
                return
            
            selected_cities = selection_dialog.selected_cities
            include_others = selection_dialog.include_others
            
            if not selected_cities and not include_others:
                self.status_var.set("Ready to split file by city")
                return
            
            # Create output folder
            self.progress.start(10)
            output_folder = os.path.join(os.path.dirname(input_file), "Split_by_City")
            os.makedirs(output_folder, exist_ok=True)
            
            # Split and save selected cities
            files_created = 0
            processed_cities = set()
            
            for city in selected_cities:
                self.status_var.set(f"Processing: {city}")
                self.update_idletasks()
                
                city_df = df[df['City'] == city]
                
                # Use original list name if available, otherwise use file name
                list_name_col = city_df['List Name'].dropna()
                if len(list_name_col) > 0 and list_name_col.iloc[0]:
                    base_name = str(list_name_col.iloc[0])
                else:
                    base_name = file_name
                
                safe_city = str(city).replace('/', '-').replace('\\', '-')
                filename = f"{base_name} - {safe_city}"
                output_file = os.path.join(output_folder, f"{filename}.csv")
                
                city_df.to_csv(output_file, index=False)
                files_created += 1
                processed_cities.add(city)
            
            # Handle "Other Cities" if selected
            if include_others:
                self.status_var.set("Processing other cities...")
                self.update_idletasks()
                
                # Get all cities not in selected list
                other_cities_df = df[~df['City'].isin(processed_cities)]
                
                if len(other_cities_df) > 0:
                    # Use original list name if available
                    list_name_col = other_cities_df['List Name'].dropna()
                    if len(list_name_col) > 0 and list_name_col.iloc[0]:
                        base_name = str(list_name_col.iloc[0])
                    else:
                        base_name = file_name
                    
                    filename = f"{base_name} - Other Cities"
                    output_file = os.path.join(output_folder, f"{filename}.csv")
                    
                    other_cities_df.to_csv(output_file, index=False)
                    files_created += 1
            
            self.progress.stop()
            self.status_var.set("Split complete!")
            
            messagebox.showinfo(
                "Split Complete",
                f"Successfully split into {files_created} files by City!\n\n"
                f"Selected cities: {len(selected_cities)}\n"
                f"Other cities file: {'Yes' if include_others else 'No'}\n\n"
                f"Saved in:\n{output_folder}"
            )
            
            self.status_var.set("Ready to split file by city")
            
        except Exception as e:
            import traceback
            self.progress.stop()
            messagebox.showerror("Error", f"Error processing file:\n{str(e)}\n\n{traceback.format_exc()}")
            self.status_var.set("Ready to split file by city")

if __name__ == "__main__":
    app = SplitByCityApp()
    app.mainloop()