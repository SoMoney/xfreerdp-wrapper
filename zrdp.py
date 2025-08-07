#!/usr/bin/env python3
"""
ZRDP, an XFreeRDP GUI Wrapper with Color Preferences and Smartcard Support.
Package: zrdp
Version: 1.0.1.1
Author: Michael Zietlow
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import json
import os
import subprocess
import threading
import time
import base64
from typing import Dict, Any, List, Tuple
import tkinter.font as tkfont
from tkinter import Canvas
import re

class GradientFrame(tk.Canvas):
    """Custom widget for gradient background"""
    def __init__(self, parent, color1="#25273A", color2="#1A1A2E", **kwargs):
        super().__init__(parent, **kwargs)
        self.color1 = color1
        self.color2 = color2
        self.bind("<Configure>", self._draw_gradient)

    def _draw_gradient(self, event=None):
        self.delete("gradient")
        width = self.winfo_width()
        height = self.winfo_height()
        for i in range(height):
            r1, g1, b1 = self.winfo_rgb(self.color1)
            r2, g2, b2 = self.winfo_rgb(self.color2)
            r = int(r1 + (r2 - r1) * i / height) >> 8
            g = int(g1 + (g2 - g1) * i / height) >> 8
            b = int(b1 + (b2 - b1) * i / height) >> 8
            color = f"#{r:02x}{g:02x}{b:02x}"
            self.create_line(0, i, width, i, fill=color, tags="gradient")

class SmartcardManager:
    """Handles smartcard detection and parsing"""
    
    @staticmethod
    def detect_smartcards() -> List[Dict[str, str]]:
        """Detect available smartcards using xfreerdp /list:smartcard"""
        try:
            result = subprocess.run(['/usr/local/bin/xfreerdp', '/list:smartcard'], 
                                  capture_output=True, text=True, timeout=10)
            if result.returncode != 0:
                return []
            
            return SmartcardManager.parse_smartcard_output(result.stdout)
        except (subprocess.TimeoutExpired, subprocess.SubprocessError, FileNotFoundError):
            return []
    
    @staticmethod
    def parse_smartcard_output(output: str) -> List[Dict[str, str]]:
        """Parse xfreerdp smartcard output into structured data"""
        cards = []
        lines = output.strip().split('\n')
        
        current_card = {}
        for line in lines:
            line = line.strip()
            
            # Skip header lines
            if 'smartcard reader detected' in line or not line:
                continue
            
            # New certificate entry (starts with number)
            if re.match(r'^\d+:', line):
                # Save previous card if exists
                if current_card:
                    cards.append(current_card)
                
                # Parse certificate DN
                dn_part = line.split(':', 1)[1].strip()
                current_card = {'dn': dn_part}
                
                # Extract CN (Common Name) for display
                cn_match = re.search(r'CN\s*=\s*([^,]+)', dn_part)
                current_card['cn'] = cn_match.group(1).strip() if cn_match else 'Unknown'
                
            # Parse additional fields
            elif line.startswith('* reader:'):
                reader = line.split(':', 1)[1].strip()
                current_card['reader'] = reader
                # Extract first word for xfreerdp parameter
                current_card['reader_name'] = reader.split()[0] if reader else ''
                
            elif line.startswith('* CSP:'):
                current_card['csp'] = line.split(':', 1)[1].strip()
                
            elif line.startswith('* slotId:'):
                current_card['slot_id'] = line.split(':', 1)[1].strip()
                
            elif line.startswith('* pkinitArgs:'):
                current_card['pkinit_args'] = line.split(':', 1)[1].strip()
                
            elif line.startswith('* containerName:'):
                current_card['container_name'] = line.split(':', 1)[1].strip()
                
            elif line.startswith('* UPN:'):
                current_card['upn'] = line.split(':', 1)[1].strip()
        
        # Don't forget the last card
        if current_card:
            cards.append(current_card)
        
        return cards

class XFreeRDPWrapper:
    def __init__(self, root):
        self.root = root
        self.root.title("XfreeRDP Wrapper:FIPS-MODE(v1.0.1")
        self.root.geometry("900x850")  # Increased height for smartcard section
        
        # Color profiles - Updated with Remmina-inspired themes
        self.color_profiles = {
            "Remmina Classic": {
                "background": "#2E3440",
                "secondary_background": "#3B4252",
                "accent": "#4C566A",
                "text": "#ECEFF4",
                "highlight": "#5E81AC",
                "gradient_start": "#3B4252",
                "gradient_end": "#2E3440"
            },
            "Remmina Dark": {
                "background": "#1E1E1E",
                "secondary_background": "#2D2D30",
                "accent": "#3E3E42",
                "text": "#F1F1F1",
                "highlight": "#007ACC",
                "gradient_start": "#2D2D30",
                "gradient_end": "#1E1E1E"
            },
            "Remmina Blue": {
                "background": "#263238",
                "secondary_background": "#37474F",
                "accent": "#455A64",
                "text": "#FFFFFF",
                "highlight": "#00BCD4",
                "gradient_start": "#37474F",
                "gradient_end": "#263238"
            },
            "Ubuntu Style": {
                "background": "#2C001E",
                "secondary_background": "#3D0029",
                "accent": "#5E2750",
                "text": "#FFFFFF",
                "highlight": "#E95420",
                "gradient_start": "#3D0029",
                "gradient_end": "#2C001E"
            },
            "Professional Dark": {
                "background": "#212529",
                "secondary_background": "#343A40",
                "accent": "#495057",
                "text": "#F8F9FA",
                "highlight": "#0D6EFD",
                "gradient_start": "#343A40",
                "gradient_end": "#212529"
            },
            "Arctic Blue": {
                "background": "#1B2951",
                "secondary_background": "#2C3E50",
                "accent": "#34495E",
                "text": "#ECF0F1",
                "highlight": "#3498DB",
                "gradient_start": "#2C3E50",
                "gradient_end": "#1B2951"
            },
            "Midnight Blue": {
                "background": "#1E1E2F",
                "secondary_background": "#2C2C3B",
                "accent": "#4A4A5D",
                "text": "#D3D3D3",
                "highlight": "#4682B4",
                "gradient_start": "#2C2C3B",
                "gradient_end": "#1E1E2F"
            }
        }
        
        # Spacing profiles - Enhanced for better visual hierarchy
        self.spacing_profiles = {
            "Compact": {"frame_pad": 8, "widget_pad": 4, "notebook_pad": 8},
            "Standard": {"frame_pad": 12, "widget_pad": 6, "notebook_pad": 15},
            "Spacious": {"frame_pad": 18, "widget_pad": 10, "notebook_pad": 22}
        }
        
        # Configuration file path
        self.config_file = os.path.expanduser("~/.xfreerdp_profiles.json")
        self.profiles = self.load_profiles()
        self.connection_processes = []  # Track multiple connections
        
        # Smartcard data
        self.smartcards = []
        
        # Load default preferences
        saved_color_profile = self.profiles.get("preferences", {}).get("color_profile", "Remmina Classic")
        saved_spacing_profile = self.profiles.get("preferences", {}).get("spacing_profile", "Standard")
        self.current_color_profile = saved_color_profile if saved_color_profile in self.color_profiles else "Remmina Classic"
        self.current_spacing_profile = saved_spacing_profile if saved_spacing_profile in self.spacing_profiles else "Standard"
        self.apply_color_profile(self.current_color_profile)
        self.apply_spacing_profile(self.current_spacing_profile)
        
        self.create_widgets()
        self.load_profile_list()
        self.refresh_smartcards()

    def apply_color_profile(self, profile_name: str):
        """Apply the selected color profile to the GUI"""
        colors = self.color_profiles.get(profile_name, self.color_profiles["Remmina Classic"])
        self.root.configure(bg=colors["background"])
        
        self.style = ttk.Style()
        self.style.theme_use("clam")
        
        # Enhanced styling for better visual distinction
        self.style.configure("TFrame", 
                           background=colors["background"],
                           borderwidth=0)
        
        self.style.configure("TLabel", 
                           background=colors["background"], 
                           foreground=colors["text"], 
                           font=("Segoe UI", 10))
        
        self.style.configure("TLabelFrame", 
                           background=colors["background"], 
                           foreground=colors["text"], 
                           font=("Segoe UI", 11, "bold"),
                           borderwidth=2,
                           relief="groove")
        
        self.style.configure("TButton", 
                           background=colors["accent"], 
                           foreground=colors["text"], 
                           font=("Segoe UI", 10), 
                           padding=(8, 4),
                           borderwidth=1,
                           focuscolor="none")
        self.style.map("TButton", 
                      background=[("active", colors["highlight"]), ("pressed", colors["highlight"])],
                      foreground=[("active", "#FFFFFF")])
        
        self.style.configure("TEntry", 
                           fieldbackground=colors["secondary_background"], 
                           foreground=colors["text"], 
                           insertcolor=colors["text"],
                           borderwidth=2,
                           relief="solid")
        self.style.map("TEntry", 
                      focuscolor=[("focus", colors["highlight"])])
        
        self.style.configure("TCombobox", 
                           fieldbackground=colors["secondary_background"], 
                           foreground=colors["text"],
                           borderwidth=2,
                           arrowcolor=colors["text"])
        self.style.map("TCombobox", 
                      focuscolor=[("focus", colors["highlight"])],
                      selectbackground=[("focus", colors["highlight"])])
# Special styling for smartcard combobox - white background with black text
        self.style.configure("Smartcard.TCombobox",
                        fieldbackground="white",
                        foreground="black",
                        borderwidth=2,
                        arrowcolor="black")
        self.style.map("Smartcard.TCombobox",
                        focuscolor=[("focus", colors["highlight"])],
                        selectbackground=[("focus", colors["highlight"])],
                        foreground=[("readonly", "black")])

        
        self.style.configure("TCheckbutton", 
                           background=colors["background"], 
                           foreground=colors["text"], 
                           font=("Segoe UI", 10),
                           focuscolor="none")
        self.style.map("TCheckbutton",
                      background=[("active", colors["background"])],
                      foreground=[("active", colors["highlight"])])
        
        self.style.configure("TNotebook", 
                           background=colors["background"], 
                           tabmargins=[2, 5, 2, 0],
                           borderwidth=0)
        
        self.style.configure("TNotebook.Tab", 
                           background=colors["secondary_background"], 
                           foreground=colors["text"],
                           padding=[20, 8],
                           font=("Segoe UI", 10, "bold"))
        self.style.map("TNotebook.Tab", 
                      background=[("selected", colors["highlight"]), ("active", colors["accent"])],
                      foreground=[("selected", "#FFFFFF"), ("active", colors["text"])])
        
        # Treeview styling for connection list
        self.style.configure("Treeview",
                           background=colors["secondary_background"],
                           foreground=colors["text"],
                           fieldbackground=colors["secondary_background"],
                           borderwidth=1)
        self.style.map("Treeview",
                      background=[("selected", colors["highlight"])],
                      foreground=[("selected", "#FFFFFF")])
        
        # Scrollbar styling
        self.style.configure("Vertical.TScrollbar",
                           background=colors["accent"],
                           troughcolor=colors["secondary_background"],
                           arrowcolor=colors["text"])
        
        # Update existing widgets
        if hasattr(self, "profile_listbox"):
            self.profile_listbox.configure(
                bg=colors["secondary_background"], 
                fg=colors["text"], 
                selectbackground=colors["highlight"], 
                selectforeground="#FFFFFF",
                borderwidth=2,
                relief="solid",
                font=("Segoe UI", 10))
        
        if hasattr(self, "notes_text_widget"):
            self.notes_text_widget.configure(
                bg=colors["secondary_background"], 
                fg=colors["text"],
                borderwidth=2,
                relief="solid")
        
        if hasattr(self, "status_bar"):
            self.status_bar.configure(
                background=colors["secondary_background"], 
                foreground=colors["text"],
                font=("Segoe UI", 9, "italic"))
        
        if hasattr(self, "header"):
            self.header.configure(bg=colors["background"])
            self.header.color1 = colors["gradient_start"]
            self.header.color2 = colors["gradient_end"]
            self.header._draw_gradient()

    def apply_spacing_profile(self, profile_name: str):
        """Apply the selected spacing profile to the GUI"""
        spacing = self.spacing_profiles.get(profile_name, self.spacing_profiles["Standard"])
        self.current_spacing = spacing
        
        # Update existing widgets if they exist
        if hasattr(self, "notebook"):
            self.notebook.pack_configure(padx=spacing["notebook_pad"], pady=(spacing["notebook_pad"], spacing["notebook_pad"]))
        if hasattr(self, "profile_frame"):
            self.profile_frame.pack_configure(pady=(0, spacing["frame_pad"]))
            for widget in self.profile_frame.winfo_children():
                if isinstance(widget, (ttk.Label, tk.Listbox, ttk.Button)):
                    widget.grid_configure(padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        if hasattr(self, "settings_frame"):
            self.settings_frame.pack_configure(pady=spacing["frame_pad"])
            for widget in self.settings_frame.winfo_children():
                if isinstance(widget, (ttk.Label, ttk.Entry, ttk.Combobox)):
                    widget.grid_configure(padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        if hasattr(self, "security_frame"):
            self.security_frame.grid_configure(pady=(spacing["frame_pad"], 0))
            for widget in self.security_frame.winfo_children():
                widget.grid_configure(padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        if hasattr(self, "smartcard_frame"):
            self.smartcard_frame.grid_configure(pady=(spacing["frame_pad"], 0))
            for widget in self.smartcard_frame.winfo_children():
                widget.grid_configure(padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        if hasattr(self, "display_frame"):
            self.display_frame.grid_configure(pady=(spacing["frame_pad"], 0))
            for widget in self.display_frame.winfo_children():
                widget.grid_configure(padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        if hasattr(self, "notes_frame"):
            self.notes_frame.grid_configure(pady=(spacing["frame_pad"], 0))
            for widget in self.notes_frame.winfo_children():
                widget.grid_configure(padx=spacing["widget_pad"], pady=spacing["widget_pad"])
        if hasattr(self, "button_frame"):
            self.button_frame.pack_configure(pady=(spacing["frame_pad"], 0))
            for widget in self.button_frame.winfo_children():
                widget.pack_configure(padx=(0, spacing["widget_pad"]))
        if hasattr(self, "pref_settings_frame"):
            self.pref_settings_frame.pack_configure(padx=spacing["frame_pad"], pady=spacing["frame_pad"])
            for widget in self.pref_settings_frame.winfo_children():
                widget.grid_configure(padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])

    def create_widgets(self):
        """Create GUI widgets with dynamic spacing"""
        spacing = self.current_spacing
        
        # Header with gradient
        self.header = GradientFrame(self.root, height=50)
        self.header.pack(fill=tk.X)
        header_label = tk.Label(self.header, text="XfreeRDP Wrapper:FIPS-MODE(v1.0.1)", font=("Segoe UI", 14, "bold"), 
                              bg=self.color_profiles[self.current_color_profile]["background"], 
                              fg=self.color_profiles[self.current_color_profile]["text"])
        header_label.place(relx=0.5, rely=0.5, anchor=tk.CENTER)
        
        # Main notebook
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=spacing["notebook_pad"], pady=(spacing["notebook_pad"], spacing["notebook_pad"]))
        
        # Connection tab
        conn_frame = ttk.Frame(self.notebook)
        self.notebook.add(conn_frame, text="Connection")
        
        # Preferences tab
        pref_frame = ttk.Frame(self.notebook)
        self.notebook.add(pref_frame, text="Preferences")
        
        # Profile management frame
        self.profile_frame = ttk.LabelFrame(conn_frame, text="Profile Management", padding=spacing["frame_pad"])
        self.profile_frame.pack(fill=tk.X, pady=(0, spacing["frame_pad"]))
        
        ttk.Label(self.profile_frame, text="Profiles:").grid(row=0, column=0, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.profile_listbox = tk.Listbox(self.profile_frame, height=5, width=30, 
                                         font=("Segoe UI", 10), selectbackground=self.color_profiles[self.current_color_profile]["highlight"])
        self.profile_listbox.grid(row=0, column=1, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.profile_listbox.bind('<<ListboxSelect>>', self.on_profile_selected)
        
        # Profile buttons
        button_style = {"padding": 5}
        self.connect_btn = ttk.Button(self.profile_frame, text="Connect", command=self.connect)
        self.connect_btn.grid(row=0, column=2, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        ttk.Button(self.profile_frame, text="Load", command=self.load_selected_profile, **button_style).grid(row=0, column=3, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        ttk.Button(self.profile_frame, text="Save", command=self.save_current_profile, **button_style).grid(row=0, column=4, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        ttk.Button(self.profile_frame, text="Delete", command=self.delete_profile, **button_style).grid(row=0, column=5, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        ttk.Button(self.profile_frame, text="New", command=self.new_profile, **button_style).grid(row=0, column=6, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        
        # Connection settings frame
        self.settings_frame = ttk.LabelFrame(conn_frame, text="Connection Settings", padding=spacing["frame_pad"])
        self.settings_frame.pack(fill=tk.BOTH, expand=True)
        
        # Basic connection settings
        ttk.Label(self.settings_frame, text="Server:").grid(row=0, column=0, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.server_var = tk.StringVar()
        ttk.Entry(self.settings_frame, textvariable=self.server_var, width=40).grid(row=0, column=1, sticky=tk.EW, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.add_tooltip(self.settings_frame, "Enter the RDP server address", 0, 1)
        
        ttk.Label(self.settings_frame, text="   Port   :").grid(row=0, column=2, sticky=tk.W, padx=(spacing["widget_pad"], spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.port_var = tk.StringVar(value="3389")
        ttk.Entry(self.settings_frame, textvariable=self.port_var, width=10).grid(row=0, column=3, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        
        ttk.Label(self.settings_frame, text="Username:").grid(row=1, column=0, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.username_var = tk.StringVar()
        ttk.Entry(self.settings_frame, textvariable=self.username_var, width=40).grid(row=1, column=1, sticky=tk.EW, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        
        ttk.Label(self.settings_frame, text="Domain :").grid(row=1, column=2, sticky=tk.W, padx=(spacing["widget_pad"], spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.domain_var = tk.StringVar(value="moesol.local")
        ttk.Entry(self.settings_frame, textvariable=self.domain_var, width=15).grid(row=1, column=3, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        
        # Security settings
        self.security_frame = ttk.LabelFrame(self.settings_frame, text="Security Settings", padding=spacing["frame_pad"])
        self.security_frame.grid(row=2, column=0, columnspan=4, sticky=tk.EW, pady=(spacing["frame_pad"], 0))
        
        self.sec_nla_var = tk.BooleanVar(value=True)
        self.sec_tls_var = tk.BooleanVar(value=True)
        self.sec_ext_var = tk.BooleanVar(value=True)
        self.cert_ignore_var = tk.BooleanVar(value=True)
        self.fips_var = tk.BooleanVar(value=False)
        self.session_timeout_var = tk.StringVar(value="30")
        
        ttk.Checkbutton(self.security_frame, text="NLA (Network Level Authentication)", variable=self.sec_nla_var).grid(row=0, column=0, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        ttk.Checkbutton(self.security_frame, text="TLS", variable=self.sec_tls_var).grid(row=0, column=1, sticky=tk.W, padx=(spacing["widget_pad"], 0), pady=spacing["widget_pad"])
        ttk.Checkbutton(self.security_frame, text="EXT", variable=self.sec_ext_var).grid(row=1, column=0, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        ttk.Checkbutton(self.security_frame, text="Ignore Certificate", variable=self.cert_ignore_var).grid(row=1, column=1, sticky=tk.W, padx=(spacing["widget_pad"], 0), pady=spacing["widget_pad"])
        ttk.Checkbutton(self.security_frame, text="FIPS Mode", variable=self.fips_var).grid(row=2, column=0, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        ttk.Label(self.security_frame, text="Session Timeout (min):").grid(row=2, column=1, sticky=tk.W, padx=(spacing["widget_pad"], spacing["widget_pad"]), pady=spacing["widget_pad"])
        ttk.Entry(self.security_frame, textvariable=self.session_timeout_var, width=10).grid(row=2, column=2, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        
        # Smartcard settings
        self.smartcard_frame = ttk.LabelFrame(self.settings_frame, text="Smartcard Settings", padding=spacing["frame_pad"])
        self.smartcard_frame.grid(row=3, column=0, columnspan=4, sticky=tk.EW, pady=(spacing["frame_pad"], 0))
        
        ttk.Label(self.smartcard_frame, text="SmartCard:").grid(row=0, column=0, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.smartcard_var = tk.StringVar(value="None")
        self.smartcard_combo = ttk.Combobox(self.smartcard_frame, textvariable=self.smartcard_var, 
                                          values=["None"], width=50, state="readonly",
                                          style="Smartcard.TCombobox")
        self.smartcard_combo.grid(row=0, column=1, sticky=tk.EW, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.add_tooltip(self.smartcard_frame, "Select a smartcard for authentication", 0, 1)
        
        ttk.Button(self.smartcard_frame, text="Refresh", command=self.refresh_smartcards).grid(row=0, column=2, padx=(spacing["widget_pad"], 0), pady=spacing["widget_pad"])
        
        # Display settings
        self.display_frame = ttk.LabelFrame(self.settings_frame, text="Display Settings", padding=spacing["frame_pad"])
        self.display_frame.grid(row=4, column=0, columnspan=4, sticky=tk.EW, pady=(spacing["frame_pad"], 0))
        
        ttk.Label(self.display_frame, text="Screen Size:").grid(row=0, column=0, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.size_var = tk.StringVar(value="1920x1080")
        ttk.Entry(self.display_frame, textvariable=self.size_var, width=15).grid(row=0, column=1, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        
        self.fullscreen_var = tk.BooleanVar()
        ttk.Checkbutton(self.display_frame, text="Fullscreen", variable=self.fullscreen_var).grid(row=1, column=0, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        
        ttk.Label(self.display_frame, text="Color Depth:").grid(row=1, column=1, sticky=tk.W, padx=(spacing["widget_pad"], spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.bpp_var = tk.StringVar(value="32")
        ttk.Combobox(self.display_frame, textvariable=self.bpp_var, values=["8", "16", "24", "32"], width=10).grid(row=1, column=2, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        
        # Notes section
        self.notes_frame = ttk.LabelFrame(self.settings_frame, text="FIPS Configuration Notes", padding=spacing["frame_pad"])
        self.notes_frame.grid(row=5, column=0, columnspan=4, sticky=tk.EW, pady=(spacing["frame_pad"], 0))
        
        notes_text = """For RDP to work over FIPS, servers must be registered with Kerberos using setspn.

All Kerberos servers should be listed in TERMSRV/<SERVER_FQDN> <SERVER_SHORT_NAME>

Example:
C:> setspn -A TERMSRV/server3.domain.com SERVER3

This ensures proper Kerberos authentication in FIPS-compliant environments."""
        
        self.notes_text_widget = tk.Text(self.notes_frame, height=6, width=80, wrap=tk.WORD,
                                        bg=self.color_profiles[self.current_color_profile]["secondary_background"],
                                        fg=self.color_profiles[self.current_color_profile]["text"],
                                        font=("Consolas", 9), relief=tk.FLAT, borderwidth=1)
        self.notes_text_widget.grid(row=0, column=0, sticky=tk.EW, padx=spacing["widget_pad"], pady=spacing["widget_pad"])
        self.notes_text_widget.insert('1.0', notes_text)
        self.notes_text_widget.config(state=tk.DISABLED)  # Make it read-only
        
        # Add scrollbar for notes
        notes_scrollbar = ttk.Scrollbar(self.notes_frame, orient=tk.VERTICAL, command=self.notes_text_widget.yview)
        notes_scrollbar.grid(row=0, column=1, sticky=tk.NS, pady=spacing["widget_pad"])
        self.notes_text_widget.config(yscrollcommand=notes_scrollbar.set)
        
        # Configure column weight for proper resizing
        self.notes_frame.grid_columnconfigure(0, weight=1)
        
        # Connection buttons frame
        self.button_frame = ttk.Frame(conn_frame)
        self.button_frame.pack(fill=tk.X, pady=(spacing["frame_pad"], 0))
        
        self.disconnect_btn = ttk.Button(self.button_frame, text="Disconnect All", command=self.disconnect_all)
        self.disconnect_btn.pack(side=tk.LEFT, padx=(0, spacing["widget_pad"]))
        ttk.Button(self.button_frame, text="Show Active Connections", command=self.show_connections).pack(side=tk.LEFT, padx=(0, spacing["widget_pad"]))
        ttk.Button(self.button_frame, text="Test Connection", command=self.test_connection).pack(side=tk.LEFT, padx=(0, spacing["widget_pad"]))
        ttk.Button(self.button_frame, text="Show Command", command=self.show_command).pack(side=tk.LEFT, padx=(0, spacing["widget_pad"]))
        ttk.Button(self.button_frame, text="Clear Form", command=self.clear_form).pack(side=tk.LEFT, padx=(0, spacing["widget_pad"]))
        
        # Preferences frame
        self.pref_settings_frame = ttk.LabelFrame(pref_frame, text="Appearance Preferences", padding=spacing["frame_pad"])
        self.pref_settings_frame.pack(fill=tk.BOTH, expand=True, padx=spacing["frame_pad"], pady=spacing["frame_pad"])
        
        # Color profile selection
        ttk.Label(self.pref_settings_frame, text="Color Profile:").grid(row=0, column=0, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.color_profile_var = tk.StringVar(value=self.current_color_profile)
        color_profile_combo = ttk.Combobox(self.pref_settings_frame, textvariable=self.color_profile_var, 
                                         values=list(self.color_profiles.keys()), width=20, state="readonly")
        color_profile_combo.grid(row=0, column=1, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.add_tooltip(self.pref_settings_frame, "Select a color profile for the GUI", 0, 1)
        
        # Spacing profile selection
        ttk.Label(self.pref_settings_frame, text="Spacing Profile:").grid(row=1, column=0, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.spacing_profile_var = tk.StringVar(value=self.current_spacing_profile)
        spacing_profile_combo = ttk.Combobox(self.pref_settings_frame, textvariable=self.spacing_profile_var, 
                                           values=list(self.spacing_profiles.keys()), width=20, state="readonly")
        spacing_profile_combo.grid(row=1, column=1, sticky=tk.W, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        self.add_tooltip(self.pref_settings_frame, "Select a spacing profile for layout padding", 1, 1)
        
        ttk.Button(self.pref_settings_frame, text="Preview", command=self.preview_preferences).grid(row=0, column=2, rowspan=2, padx=(spacing["widget_pad"], spacing["widget_pad"]), pady=spacing["widget_pad"])
        ttk.Button(self.pref_settings_frame, text="Apply and Save", command=self.save_preferences).grid(row=0, column=3, rowspan=2, padx=(0, spacing["widget_pad"]), pady=spacing["widget_pad"])
        
        # Status bar
        self.status_var = tk.StringVar(value="Ready")
        self.status_bar = ttk.Label(self.root, textvariable=self.status_var, relief=tk.FLAT,
                                   background=self.color_profiles[self.current_color_profile]["secondary_background"], 
                                   foreground=self.color_profiles[self.current_color_profile]["text"], 
                                   font=("Segoe UI", 9))
        self.status_bar.pack(side=tk.BOTTOM, fill=tk.X)

    def add_tooltip(self, widget, text, row, col):
        """Add tooltip to a widget"""
        tooltip = tk.Toplevel(widget)
        tooltip.wm_overrideredirect(True)
        tooltip.wm_geometry(f"+{widget.winfo_rootx() + 20}+{widget.winfo_rooty() + 20}")
        label = tk.Label(tooltip, text=text, background="#25273A", foreground="#E0E0FF", relief=tk.FLAT, borderwidth=1, font=("Segoe UI", 8))
        label.pack()
        tooltip.withdraw()
        
        def show(event):
            tooltip.deiconify()
        def hide(event):
            tooltip.withdraw()
        
        widget.grid_slaves(row=row, column=col)[0].bind("<Enter>", show)
        widget.grid_slaves(row=row, column=col)[0].bind("<Leave>", hide)

    def refresh_smartcards(self):
        """Refresh the list of available smartcards"""
        def refresh_async():
            try:
                self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Scanning for smartcards...")
                self.smartcards = SmartcardManager.detect_smartcards()
                
                # Update the dropdown values
                dropdown_values = ["None"]
                for card in self.smartcards:
                    cn = card.get('cn', 'Unknown')
                    reader = card.get('reader', 'Unknown Reader')
                    display_name = f"{cn} ({reader})"
                    dropdown_values.append(display_name)
                
                # Update the combobox in the main thread
                self.root.after(0, self._update_smartcard_dropdown, dropdown_values)
                
                status_msg = f"[{time.strftime('%H:%M:%S')}] Found {len(self.smartcards)} smartcard(s)"
                self.root.after(0, lambda: self.status_var.set(status_msg))
                
            except Exception as e:
                error_msg = f"[{time.strftime('%H:%M:%S')}] Smartcard scan failed: {e}"
                self.root.after(0, lambda: self.status_var.set(error_msg))
        
        # Run in background thread to avoid GUI freezing
        threading.Thread(target=refresh_async, daemon=True).start()
    
    def _update_smartcard_dropdown(self, values):
        """Update smartcard dropdown values (called from main thread)"""
        current_selection = self.smartcard_var.get()
        self.smartcard_combo['values'] = values
        
        # Keep current selection if it's still valid, otherwise reset to "None"
        if current_selection not in values:
            self.smartcard_var.set("None")

    def get_selected_smartcard_reader(self) -> str:
        """Get the reader name for the selected smartcard"""
        selection = self.smartcard_var.get()
        if selection == "None":
            return ""
        
        # Find the matching smartcard
        for card in self.smartcards:
            cn = card.get('cn', 'Unknown')
            reader = card.get('reader', 'Unknown Reader')
            display_name = f"{cn} ({reader})"
            if display_name == selection:
                return card.get('reader_name', '')
        
        return ""

    def load_profiles(self) -> Dict[str, Any]:
        if os.path.exists(self.config_file):
            try:
                with open(self.config_file, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError) as e:
                messagebox.showerror("Error", f"Failed to load profiles: {e}")
                return {}
        return {}

    def save_profiles(self):
        try:
            with open(self.config_file, 'w') as f:
                json.dump(self.profiles, f, indent=2)
        except IOError as e:
            messagebox.showerror("Error", f"Failed to save profiles: {e}")

    def preview_preferences(self):
        """Preview the selected color and spacing profiles without saving"""
        color_profile = self.color_profile_var.get()
        spacing_profile = self.spacing_profile_var.get()
        self.apply_color_profile(color_profile)
        self.apply_spacing_profile(spacing_profile)
        self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Previewing color: {color_profile}, spacing: {spacing_profile}")

    def save_preferences(self):
        """Save the selected color and spacing profiles to the configuration"""
        color_profile = self.color_profile_var.get()
        spacing_profile = self.spacing_profile_var.get()
        self.current_color_profile = color_profile
        self.current_spacing_profile = spacing_profile
        self.profiles["preferences"] = self.profiles.get("preferences", {})
        self.profiles["preferences"]["color_profile"] = color_profile
        self.profiles["preferences"]["spacing_profile"] = spacing_profile
        self.save_profiles()
        self.apply_color_profile(color_profile)
        self.apply_spacing_profile(spacing_profile)
        self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Applied and saved color: {color_profile}, spacing: {spacing_profile}")

    def load_profile_list(self):
        self.profile_listbox.delete(0, tk.END)
        for profile_name in sorted(self.profiles.keys()):
            if profile_name != "preferences":
                self.profile_listbox.insert(tk.END, profile_name)

    def on_profile_selected(self, event=None):
        selected = self.profile_listbox.curselection()
        if selected:
            profile_name = self.profile_listbox.get(selected[0])
            self.set_settings(self.profiles[profile_name])

    def load_selected_profile(self):
        self.on_profile_selected()
        if self.profile_listbox.curselection():
            self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Loaded profile: {self.profile_listbox.get(tk.ACTIVE)}")

    def save_current_profile(self):
        profile_name = simpledialog.askstring("Save Profile", "Enter profile name:", parent=self.root)
        if not profile_name:
            return
        if profile_name in self.profiles and profile_name != "preferences":
            if not messagebox.askyesno("Overwrite", f"Profile '{profile_name}' exists. Overwrite?"):
                return
        self.profiles[profile_name] = self.get_current_settings()
        self.save_profiles()
        self.load_profile_list()
        self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Saved profile: {profile_name}")

    def delete_profile(self):
        selected = self.profile_listbox.curselection()
        if not selected:
            messagebox.showwarning("Warning", "No profile selected")
            return
        profile_name = self.profile_listbox.get(selected[0])
        if messagebox.askyesno("Confirm Delete", f"Delete profile '{profile_name}'?"):
            del self.profiles[profile_name]
            self.save_profiles()
            self.load_profile_list()
            self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Deleted profile: {profile_name}")

    def new_profile(self):
        self.set_settings({})
        self.status_var.set(f"[{time.strftime('%H:%M:%S')}] New profile ready")

    def clear_form(self):
        self.new_profile()
        self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Form cleared")

    def get_current_settings(self) -> Dict[str, Any]:
        return {
            'server': self.server_var.get(),
            'port': self.port_var.get(),
            'username': self.username_var.get(),
            'domain': self.domain_var.get(),
            'size': self.size_var.get(),
            'fullscreen': self.fullscreen_var.get(),
            'bpp': self.bpp_var.get(),
            'sec_nla': self.sec_nla_var.get(),
            'sec_tls': self.sec_tls_var.get(),
            'sec_ext': self.sec_ext_var.get(),
            'cert_ignore': self.cert_ignore_var.get(),
            'fips': self.fips_var.get(),
            'session_timeout': self.session_timeout_var.get(),
            'smartcard': self.smartcard_var.get()
        }

    def set_settings(self, settings: Dict[str, Any]):
        self.server_var.set(settings.get('server', ''))
        self.port_var.set(settings.get('port', '3389'))
        self.username_var.set(settings.get('username', ''))
        self.domain_var.set(settings.get('domain', ''))
        self.size_var.set(settings.get('size', '1920x1080'))
        self.fullscreen_var.set(settings.get('fullscreen', False))
        self.bpp_var.set(settings.get('bpp', '32'))
        self.sec_nla_var.set(settings.get('sec_nla', True))
        self.sec_tls_var.set(settings.get('sec_tls', True))
        self.sec_ext_var.set(settings.get('sec_ext', True))
        self.cert_ignore_var.set(settings.get('cert_ignore', True))
        self.fips_var.set(settings.get('fips', False))
        self.session_timeout_var.set(settings.get('session_timeout', '30'))
        
        # Set smartcard selection if it exists in current dropdown
        smartcard_setting = settings.get('smartcard', 'None')
        current_values = list(self.smartcard_combo['values'])
        if smartcard_setting in current_values:
            self.smartcard_var.set(smartcard_setting)
        else:
            self.smartcard_var.set('None')

    def validate_password(self, password: str) -> bool:
        """Basic password strength validation"""
        if len(password) < 8:
            return False
        has_upper = any(c.isupper() for c in password)
        has_lower = any(c.islower() for c in password)
        has_digit = any(c.isdigit() for c in password)
        has_special = any(c in "!@#$%^&*()_+" for c in password)
        return has_upper and has_lower and has_digit and has_special

    def build_command(self) -> list:
        cmd = ['/usr/local/bin/xfreerdp']
        if self.server_var.get():
            cmd.extend(['/v:' + self.server_var.get()])
        if self.port_var.get() and self.port_var.get() != '3389':
            cmd.extend(['/port:' + self.port_var.get()])
        if self.username_var.get():
            cmd.extend(['/u:' + self.username_var.get()])
        if self.domain_var.get():
            cmd.extend(['/d:' + self.domain_var.get()])
        if self.sec_nla_var.get():
            cmd.append('/sec:nla')
        if self.sec_tls_var.get():
            cmd.append('/sec:tls')
        if self.sec_ext_var.get():
            cmd.append('/sec:ext')
        if self.cert_ignore_var.get():
            cmd.append('/cert:ignore')
        if self.fips_var.get():
            cmd.append('+fipsmode')
        
        # Add smartcard parameter if a smartcard is selected
        smartcard_reader = self.get_selected_smartcard_reader()
        if smartcard_reader:
            cmd.append(f'/smartcard:{smartcard_reader}')
        
        if self.fullscreen_var.get():
            cmd.append('+f')
        else:
            cmd.extend(['/size:' + self.size_var.get()])
        if self.bpp_var.get():
            cmd.extend(['/bpp:' + self.bpp_var.get()])
        if self.session_timeout_var.get():
            try:
                timeout = int(self.session_timeout_var.get()) * 60
                cmd.extend([f'/timeout:{timeout}'])
            except ValueError:
                messagebox.showwarning("Warning", "Invalid session timeout value")
        return cmd

    def show_command(self):
        cmd = self.build_command()
        command_str = ' '.join(cmd)
        cmd_window = tk.Toplevel(self.root)
        cmd_window.title("Generated Command")
        cmd_window.geometry("800x200")
        cmd_window.configure(bg=self.color_profiles[self.current_color_profile]["background"])
        
        text_widget = tk.Text(cmd_window, wrap=tk.WORD, padx=10, pady=10, 
                             bg=self.color_profiles[self.current_color_profile]["secondary_background"], 
                             fg=self.color_profiles[self.current_color_profile]["text"], 
                             font=("Segoe UI", 10))
        text_widget.pack(fill=tk.BOTH, expand=True)
        text_widget.insert('1.0', command_str)
        text_widget.config(state=tk.DISABLED)
        
        def copy_command():
            cmd_window.clipboard_clear()
            cmd_window.clipboard_append(command_str)
            messagebox.showinfo("Copied", "Command copied to clipboard")
        
        ttk.Button(cmd_window, text="Copy to Clipboard", command=copy_command).pack(pady=10)

    def test_connection(self):
        if not self.server_var.get():
            messagebox.showerror("Error", "Server address is required")
            return

        def ping_test():
            try:
                result = subprocess.run(['ping', '-c', '1', '-W', '3', self.server_var.get()], 
                                      capture_output=True, text=True, timeout=10)
                status = f"[{time.strftime('%H:%M:%S')}] Server {self.server_var.get()} is "
                status += "reachable" if result.returncode == 0 else "not reachable"
                self.status_var.set(status)
                messagebox.showinfo("Test Result", status)
            except (subprocess.TimeoutExpired, subprocess.SubprocessError) as e:
                self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Connection test failed: {e}")
                messagebox.showerror("Test Error", f"Connection test failed: {e}")

        threading.Thread(target=ping_test, daemon=True).start()
        self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Testing connection...")

    def connect(self):
        if not self.server_var.get():
            messagebox.showerror("Error", "Server address is required")
            return
        if not self.username_var.get():
            messagebox.showerror("Error", "Username is required")
            return
        
        password = simpledialog.askstring("Password", "Enter your password:", show="*", parent=self.root)
        if not password:
            messagebox.showerror("Error", "Password is required")
            return
        if not self.validate_password(password):
            messagebox.showerror("Error", "Password must be at least 8 characters with uppercase, lowercase, digits, and special characters")
            return

        cmd = self.build_command()
        cmd.extend(['/p:' + password])
        server_name = self.server_var.get()
        
        def run_connection():
            try:
                connection_process = subprocess.Popen(cmd)
                self.connection_processes.append({
                    'process': connection_process,
                    'server': server_name,
                    'started': time.strftime('%H:%M:%S')
                })
                
                self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Connected to {server_name} (Total: {len(self.connection_processes)})")
                self.update_disconnect_button()
                
                # Wait for this specific connection to end
                connection_process.wait()
                
                # Remove from active connections
                self.connection_processes = [conn for conn in self.connection_processes 
                                           if conn['process'] != connection_process]
                
                self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Connection to {server_name} closed (Active: {len(self.connection_processes)})")
                self.update_disconnect_button()
                
            except Exception as e:
                self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Connection to {server_name} failed: {e}")
                messagebox.showerror("Connection Error", f"Failed to start connection to {server_name}: {e}")
                # Remove failed connection from list
                self.connection_processes = [conn for conn in self.connection_processes 
                                           if conn.get('process') != connection_process]
                self.update_disconnect_button()
        
        threading.Thread(target=run_connection, daemon=True).start()
        self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Connecting to {server_name}...")

    def update_disconnect_button(self):
        """Update disconnect button text and state based on active connections"""
        active_count = len(self.connection_processes)
        if active_count > 0:
            self.disconnect_btn.config(text=f"Disconnect All ({active_count})", state=tk.NORMAL)
        else:
            self.disconnect_btn.config(text="Disconnect All", state=tk.DISABLED)

    def disconnect_all(self):
        """Disconnect all active RDP connections"""
        if not self.connection_processes:
            messagebox.showinfo("Info", "No active connections to disconnect")
            return
            
        disconnected_count = 0
        for conn in self.connection_processes[:]:  # Create a copy to iterate over
            try:
                conn['process'].terminate()
                disconnected_count += 1
            except Exception as e:
                print(f"Error disconnecting from {conn['server']}: {e}")
        
        self.connection_processes.clear()
        self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Disconnected {disconnected_count} connection(s)")
        self.update_disconnect_button()

    def show_connections(self):
        """Show a window with all active connections"""
        if not self.connection_processes:
            messagebox.showinfo("Active Connections", "No active connections")
            return
            
        conn_window = tk.Toplevel(self.root)
        conn_window.title("Active RDP Connections")
        conn_window.geometry("600x300")
        conn_window.configure(bg=self.color_profiles[self.current_color_profile]["background"])
        
        # Create treeview for connection list
        columns = ('Server', 'Started', 'Status')
        tree = ttk.Treeview(conn_window, columns=columns, show='headings', height=10)
        
        # Define headings
        tree.heading('Server', text='Server')
        tree.heading('Started', text='Started')
        tree.heading('Status', text='Status')
        
        # Configure column widths
        tree.column('Server', width=200)
        tree.column('Started', width=100)
        tree.column('Status', width=100)
        
        # Populate with active connections
        for i, conn in enumerate(self.connection_processes):
            status = "Running" if conn['process'].poll() is None else "Closed"
            tree.insert('', 'end', values=(conn['server'], conn['started'], status))
        
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # Buttons frame
        btn_frame = ttk.Frame(conn_window)
        btn_frame.pack(fill=tk.X, padx=10, pady=(0, 10))
        
        def disconnect_selected():
            selection = tree.selection()
            if not selection:
                messagebox.showwarning("Warning", "Please select a connection to disconnect")
                return
                
            item = tree.item(selection[0])
            server_name = item['values'][0]
            
            # Find and disconnect the selected connection
            for conn in self.connection_processes[:]:
                if conn['server'] == server_name:
                    try:
                        conn['process'].terminate()
                        self.connection_processes.remove(conn)
                        tree.delete(selection[0])
                        self.update_disconnect_button()
                        self.status_var.set(f"[{time.strftime('%H:%M:%S')}] Disconnected from {server_name}")
                        break
                    except Exception as e:
                        messagebox.showerror("Error", f"Failed to disconnect from {server_name}: {e}")
        
        def refresh_list():
            # Clear and repopulate the tree
            for item in tree.get_children():
                tree.delete(item)
            for conn in self.connection_processes:
                status = "Running" if conn['process'].poll() is None else "Closed"
                tree.insert('', 'end', values=(conn['server'], conn['started'], status))
        
        ttk.Button(btn_frame, text="Disconnect Selected", command=disconnect_selected).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(btn_frame, text="Refresh", command=refresh_list).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(btn_frame, text="Close", command=conn_window.destroy).pack(side=tk.RIGHT)

def main():
    root = tk.Tk()
    app = XFreeRDPWrapper(root)
    root.mainloop()

if __name__ == "__main__":
    main()
