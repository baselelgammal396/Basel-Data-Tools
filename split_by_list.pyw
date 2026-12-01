import pandas as pd
import os
import tkinter as tk
from tkinter import messagebox, filedialog, ttk, StringVar
try:
    from ttkbootstrap import Style
    TTKBOOTSTRAP_AVAILABLE = True
except ImportError:
    TTKBOOTSTRAP_AVAILABLE = False

class SplitByListApp(tk.Tk):
    def __init__(self):
        super().__init__()
        
        if TTKBOOTSTRAP_AVAILABLE:
            self.style = Style(theme='flatly')
        
        self.title("Basel Data Tools - Split by List Name")
        self.geometry("520x420")
        self.resizable(False, False)
        
        # Header
        header = ttk.Label(self, text="Split by List Name", font=("Helvetica", 18, "bold"))
        header.pack(pady=(18,6))
        
        subtitle = ttk.Label(self, text="Split your CSV file into separate files by list name", 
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
        self.status_var = StringVar(value="Ready to split file by list name")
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
            
            # Check if List Name column exists
            if 'List Name' not in df.columns:
                messagebox.showerror("Error", "The file does not contain a 'List Name' column!")
                self.progress.stop()
                self.status_var.set("Ready to split file by list name")
                return
            
            # Get unique list names
            unique_lists = df['List Name'].dropna().unique()
            unique_lists = [x for x in unique_lists if str(x).lower() != 'list name']
            
            if len(unique_lists) == 0:
                messagebox.showwarning("No Data", "No list names found in the file!")
                self.progress.stop()
                self.status_var.set("Ready to split file by list name")
                return
            
            # Create output folder
            output_folder = os.path.join(os.path.dirname(input_file), "Split_Files")
            os.makedirs(output_folder, exist_ok=True)
            
            # Split and save
            files_created = 0
            for list_name in unique_lists:
                self.status_var.set(f"Processing: {list_name}")
                self.update_idletasks()
                
                list_df = df[df['List Name'] == list_name]
                
                safe_filename = str(list_name)
                output_file = os.path.join(output_folder, f"{safe_filename}.csv")
                
                list_df.to_csv(output_file, index=False)
                files_created += 1
            
            self.progress.stop()
            self.status_var.set("Split complete!")
            
            messagebox.showinfo(
                "Split Complete",
                f"Successfully split into {files_created} files!\n\n"
                f"Saved in:\n{output_folder}"
            )
            
            self.status_var.set("Ready to split file by list name")
            
        except Exception as e:
            self.progress.stop()
            messagebox.showerror("Error", f"Error processing file:\n{str(e)}")
            self.status_var.set("Ready to split file by list name")

if __name__ == "__main__":
    app = SplitByListApp()
    app.mainloop()