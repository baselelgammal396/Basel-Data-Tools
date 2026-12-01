import tkinter as tk
from tkinter import messagebox, ttk
import subprocess
import sys
import os

try:
    from ttkbootstrap import Style
    TTKBOOTSTRAP_AVAILABLE = True
except ImportError:
    TTKBOOTSTRAP_AVAILABLE = False

# --- Added run_script helper for PyInstaller compatibility ---
def run_script(script_name):
    """Run a bundled script whether running from source or a PyInstaller EXE.
    Use this helper when launching internal tools so they work after packaging.
    """
    base_path = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    script_path = os.path.join(base_path, script_name)
    try:
        subprocess.Popen([sys.executable, script_path])
    except Exception:
        # Fallback: try running with plain script path (older environments)
        subprocess.Popen([script_path])

class SplitOptionsDialog(tk.Toplevel):
    """Dialog to choose split method"""
    def __init__(self, parent):
        super().__init__(parent)
        self.result = None
        
        self.title("Split Options")
        self.geometry("550x650")
        self.resizable(False, False)
        self.transient(parent)
        self.grab_set()
        
        # Configure background
        self.configure(bg='#f5f6fa')
        
        # Main frame
        main_frame = tk.Frame(self, bg='#f5f6fa')
        main_frame.pack(fill="both", expand=True, padx=30, pady=25)
        
        # Header
        header_frame = tk.Frame(main_frame, bg='#f5f6fa')
        header_frame.pack(pady=(0, 25))
        
        icon_label = tk.Label(header_frame, text="✂️", font=("Segoe UI", 42), bg='#f5f6fa')
        icon_label.pack()
        
        header = tk.Label(header_frame, text="Split Files", 
                          font=("Segoe UI", 20, "bold"), bg='#f5f6fa')
        header.pack(pady=(8, 0))
        
        subtitle = tk.Label(header_frame, 
                            text="Choose your preferred splitting method", 
                            font=("Segoe UI", 10),
                            bg='#f5f6fa', fg='#7f8c8d')
        subtitle.pack(pady=(5, 0))
        
        # Options
        self.create_option_card(main_frame, 
                               "🗺️", "Split by State",
                               "Organize and separate files by state abbreviations",
                               lambda: self.select_option('state'),
                               "#3498db")
        
        self.create_option_card(main_frame,
                               "🏙️", "Split by City", 
                               "Extract and split data for specific cities",
                               lambda: self.select_option('city'),
                               "#e74c3c")
        
        self.create_option_card(main_frame,
                               "📋", "Split by List Name",
                               "Separate files based on list name column values",
                               lambda: self.select_option('list'),
                               "#9b59b6")
        
        self.create_option_card(main_frame,
                               "🔢", "Split by Record Count",
                               "Divide data into chunks with custom formatting",
                               lambda: self.select_option('records'),
                               "#f39c12")
        
        # Cancel button
        cancel_btn = tk.Button(main_frame, text="✕  Cancel", command=self.destroy,
                              font=("Segoe UI", 10), bg='#95a5a6', fg='#ffffff',
                              relief="flat", padx=25, pady=8, cursor="hand2",
                              activebackground='#7f8c8d', activeforeground='#ffffff')
        cancel_btn.pack(pady=(15, 0))
        
        # Center window
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (self.winfo_width() // 2)
        y = (self.winfo_screenheight() // 2) - (self.winfo_height() // 2)
        self.geometry(f"+{x}+{y}")
        
        self.wait_window(self)
    
    def create_option_card(self, parent, icon, title, description, command, color):
        """Create a modern card-style option"""
        card = tk.Frame(parent, bg='#ffffff', relief="solid", borderwidth=1, 
                       highlightbackground="#e0e0e0", highlightthickness=0)
        card.pack(fill="x", pady=8, ipady=12, ipadx=15)
        
        # Icon
        icon_label = tk.Label(card, text=icon, font=("Segoe UI", 32), 
                             bg='#ffffff', fg=color)
        icon_label.pack(side="left", padx=(10, 15))
        
        # Text content
        text_frame = tk.Frame(card, bg='#ffffff')
        text_frame.pack(side="left", fill="both", expand=True)
        
        title_label = tk.Label(text_frame, text=title, 
                              font=("Segoe UI", 13, "bold"),
                              bg='#ffffff', fg='#2c3e50', anchor="w")
        title_label.pack(fill="x")
        
        desc_label = tk.Label(text_frame, text=description,
                             font=("Segoe UI", 9),
                             bg='#ffffff', fg='#7f8c8d', anchor="w")
        desc_label.pack(fill="x", pady=(4, 0))
        
        # Make entire card clickable
        def on_click(e):
            command()
        
        def on_enter(e):
            card.configure(bg='#f8f9fa', relief="solid", borderwidth=2)
            icon_label.configure(bg='#f8f9fa')
            text_frame.configure(bg='#f8f9fa')
            title_label.configure(bg='#f8f9fa')
            desc_label.configure(bg='#f8f9fa')
            card.configure(cursor="hand2")
        
        def on_leave(e):
            card.configure(bg='#ffffff', relief="solid", borderwidth=1)
            icon_label.configure(bg='#ffffff')
            text_frame.configure(bg='#ffffff')
            title_label.configure(bg='#ffffff')
            desc_label.configure(bg='#ffffff')
        
        for widget in [card, icon_label, text_frame, title_label, desc_label]:
            widget.bind("<Button-1>", on_click)
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
    
    def select_option(self, option):
        self.result = option
        self.destroy()

class CallgeeksLauncher(tk.Tk):
    def __init__(self):
        super().__init__()
        
        if TTKBOOTSTRAP_AVAILABLE:
            self.style = Style(theme='flatly')
        
        self.title("Basel Data Tools — Real Estate Lead Management Suite")
        
        # Set window size
        self.geometry("900x900")
        self.resizable(True, True)
        
        # Configure window background
        self.configure(bg='#f5f6fa')
        
        # Script configuration
        self.format_script = "format_clean.pyw"
        self.compile_script = "compile_files.pyw"
        self.split_state_script = "split_by_state.pyw"
        self.split_city_script = "split_by_city.pyw"
        self.split_list_script = "split_by_list.pyw"
        self.split_records_script = "split_by_records.pyw"
        self.area_code_script = "area_code_analysis.pyw"
        self.dids_calculator_script = "DIDs_Calculator.pyw"
        self.exclusion_script = "advanced_exclusion_tool.pyw"
        
        # Center window on screen
        self.update_idletasks()
        x = (self.winfo_screenwidth() // 2) - (400)
        y = (self.winfo_screenheight() // 2) - (400)
        self.geometry(f"900x900+{x}+{y}")
        
        # Bind F11 for fullscreen toggle
        self.bind('<F11>', self.toggle_fullscreen)
        self.bind('<Escape>', self.exit_fullscreen)
        self.is_fullscreen = False
        
        self.create_ui()
    
    def toggle_fullscreen(self, event=None):
        """Toggle fullscreen mode"""
        self.is_fullscreen = not self.is_fullscreen
        self.attributes('-fullscreen', self.is_fullscreen)
        return "break"
    
    def exit_fullscreen(self, event=None):
        """Exit fullscreen mode"""
        if self.is_fullscreen:
            self.is_fullscreen = False
            self.attributes('-fullscreen', False)
        return "break"
    
    def create_ui(self):
        """Create the main UI"""
        # Main container
        main_container = tk.Frame(self, bg='#f5f6fa')
        main_container.pack(fill="both", expand=True, padx=40, pady=20)
        
        # Header section - more compact
        header_frame = tk.Frame(main_container, bg='#f5f6fa')
        header_frame.pack(pady=(0, 20))
        
        # App icon
        app_icon = tk.Label(header_frame, text="🏠", font=("Segoe UI", 40), 
                           bg='#f5f6fa')
        app_icon.pack()
        
        # Title
        title = tk.Label(header_frame, 
                        text="Basel Data Tools", 
                        font=("Segoe UI", 20, "bold"),
                        bg='#f5f6fa')
        title.pack(pady=(6, 0))
        
        # Subtitle
        subtitle = tk.Label(header_frame, 
                           text="Real Estate Lead Management & Property Data Solutions", 
                           font=("Segoe UI", 10),
                           bg='#f5f6fa', fg='#7f8c8d')
        subtitle.pack(pady=(4, 0))
        
        # Tools section
        tools_frame = tk.Frame(main_container, bg='#f5f6fa')
        tools_frame.pack(fill="both", expand=False, pady=(0, 12))
        
        # Create tool cards matching split options style
        tools = [
            ("⚙️", "Format & Clean", "Clean and standardize property owner lead data", 
             self.run_format_script, "#3498db"),
            ("🔗", "Compile Files", "Merge multiple property lead lists into one master database", 
             self.run_compile_script, "#2ecc71"),
            ("📍", "Split Files", "Segment leads by state, city, list source, or record count", 
             self.show_split_options, "#e74c3c"),
            ("🔍", "Advanced Exclusion", "Remove records based on exclusion lists with detailed tracking", 
             self.run_exclusion_script, "#c0392b"),
            ("📊", "Area Code Analysis", "Analyze geographic distribution of property leads", 
             self.run_area_code_script, "#f39c12"),
            ("📞", "DIDs Calculator", "Calculate phone number allocations for calling campaigns", 
             self.run_dids_calculator_script, "#9b59b6"),
        ]
        
        for i, (icon, title_text, desc, cmd, color) in enumerate(tools):
            self.create_option_card(tools_frame, icon, title_text, desc, cmd, color)
        
        # Bottom section
        bottom_frame = tk.Frame(main_container, bg='#f5f6fa')
        bottom_frame.pack(pady=(8, 0))
        
        # Exit button
        exit_btn = tk.Button(bottom_frame, 
                            text="❌  Exit Application",
                            command=self.quit,
                            font=("Segoe UI", 10),
                            bg='#95a5a6', fg='#ffffff',
                            relief="flat", borderwidth=0,
                            padx=30, pady=8,
                            cursor="hand2",
                            activebackground='#7f8c8d',
                            activeforeground='#ffffff')
        exit_btn.pack(pady=(8, 10))
        
        # Footer with copyright
        footer = tk.Label(bottom_frame, 
                         text="© 2025 Basel Hassan", 
                         font=("Segoe UI", 9),
                         bg='#f5f6fa', fg='#95a5a6')
        footer.pack(pady=(0, 8))
    
    def create_option_card(self, parent, icon, title, description, command, color):
        """Create a modern card-style option matching split dialog"""
        card = tk.Frame(parent, bg='#ffffff', relief="solid", borderwidth=1, 
                       highlightbackground="#e0e0e0", highlightthickness=0)
        card.pack(fill="x", pady=6, ipady=10, ipadx=16)
        
        # Icon
        icon_label = tk.Label(card, text=icon, font=("Segoe UI", 30), 
                             bg='#ffffff', fg=color)
        icon_label.pack(side="left", padx=(8, 16))
        
        # Text content
        text_frame = tk.Frame(card, bg='#ffffff')
        text_frame.pack(side="left", fill="both", expand=True)
        
        title_label = tk.Label(text_frame, text=title, 
                              font=("Segoe UI", 12, "bold"),
                              bg='#ffffff', fg='#2c3e50', anchor="w")
        title_label.pack(fill="x")
        
        desc_label = tk.Label(text_frame, text=description,
                             font=("Segoe UI", 9),
                             bg='#ffffff', fg='#7f8c8d', anchor="w")
        desc_label.pack(fill="x", pady=(3, 0))
        
        # Make entire card clickable
        def on_click(e):
            command()
        
        def on_enter(e):
            card.configure(bg='#f8f9fa', relief="solid", borderwidth=2, highlightthickness=0)
            icon_label.configure(bg='#f8f9fa')
            text_frame.configure(bg='#f8f9fa')
            title_label.configure(bg='#f8f9fa')
            desc_label.configure(bg='#f8f9fa')
            card.configure(cursor="hand2")
        
        def on_leave(e):
            card.configure(bg='#ffffff', relief="solid", borderwidth=1)
            icon_label.configure(bg='#ffffff')
            text_frame.configure(bg='#ffffff')
            title_label.configure(bg='#ffffff')
            desc_label.configure(bg='#ffffff')
        
        for widget in [card, icon_label, text_frame, title_label, desc_label]:
            widget.bind("<Button-1>", on_click)
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
    
    def create_tool_card(self, parent, icon, title, description, command, color):
        """Legacy method - redirects to create_option_card"""
        self.create_option_card(parent, icon, title, description, command, color)
    
    def darken_color(self, hex_color):
        """Darken a hex color by 20%"""
        hex_color = hex_color.lstrip('#')
        r, g, b = tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))
        r, g, b = int(r * 0.8), int(g * 0.8), int(b * 0.8)
        return f'#{r:02x}{g:02x}{b:02x}'
    
    def get_script_path(self, script_name):
        """Get the correct path for scripts whether running as EXE or Python"""
        if getattr(sys, 'frozen', False):
            base_path = os.path.dirname(sys.executable)
        else:
            base_path = os.path.dirname(os.path.abspath(__file__))
        
        return os.path.join(base_path, script_name)
    
    def run_script(self, script_name, tool_name):
        """Generic script runner with error handling"""
        script_path = self.get_script_path(script_name)
        
        if os.path.exists(script_path):
            try:
                if script_name.endswith('.pyw'):
                    if getattr(sys, 'frozen', False):
                        python_exe = sys.executable
                    else:
                        python_dir = os.path.dirname(sys.executable)
                        pythonw_exe = os.path.join(python_dir, 'pythonw.exe')
                        python_exe = pythonw_exe if os.path.exists(pythonw_exe) else sys.executable
                    
                    subprocess.Popen([python_exe, script_path])
                else:
                    subprocess.Popen([sys.executable, script_path])
            except Exception as e:
                messagebox.showerror("Error", f"Could not run {tool_name}:\n{e}")
        else:
            messagebox.showerror(
                "Script Not Found", 
                f"Script not found at:\n{script_path}\n\n"
                f"Please ensure the script is in the same folder as this launcher.\n\n"
                f"Expected: {script_name}\n"
                f"Location: {os.path.dirname(script_path)}"
            )
    
    def show_split_options(self):
        """Show dialog to choose split method"""
        dialog = SplitOptionsDialog(self)
        
        if dialog.result == 'state':
            self.run_split_by_state()
        elif dialog.result == 'city':
            self.run_split_by_city()
        elif dialog.result == 'list':
            self.run_split_by_list()
        elif dialog.result == 'records':
            self.run_split_by_records()
    
    def run_format_script(self):
        self.run_script(self.format_script, "Format & Clean")
    
    def run_compile_script(self):
        self.run_script(self.compile_script, "Compile Files")
    
    def run_split_by_state(self):
        self.run_script(self.split_state_script, "Split by State")
    
    def run_split_by_city(self):
        self.run_script(self.split_city_script, "Split by City")
    
    def run_split_by_list(self):
        self.run_script(self.split_list_script, "Split by List")
    
    def run_split_by_records(self):
        self.run_script(self.split_records_script, "Split by Records")
    
    def run_area_code_script(self):
        self.run_script(self.area_code_script, "Area Code Analysis")
    
    def run_dids_calculator_script(self):
        self.run_script(self.dids_calculator_script, "DIDs Calculator")
    
    def run_exclusion_script(self):
        self.run_script(self.exclusion_script, "Advanced Exclusion Tool")

if __name__ == "__main__":
    app = CallgeeksLauncher()
    app.mainloop()