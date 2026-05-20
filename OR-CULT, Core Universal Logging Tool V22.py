# -*- coding: utf-8 -*-
"""
Created on Fri Oct 10 11:56:43 2025

@author: CSF Owen Rathbone
"""

import os
import json
import pandas as pd
from PIL import Image, ImageTk
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import re
from matplotlib import font_manager
from matplotlib.patches import Rectangle
import tkinter as tk
from tkinter import filedialog, messagebox

CONFIG_FILE = "last_paths.json"


class GeochemPlotterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Geochemistry LineScan Plotter")
        header = tk.Label(
    self.root,
    text="OR-CULT: Core_Universal_Logging_Tool",
        font=("Helvetica", 24, "bold"),
        fg="#003366"  # dark blue color
        )
        header.pack(pady=(10, 5))
        # --- Logo (optional) - you can set your own logo_path or leave None ---
     
        try:
            logo_path = "W:\SciFac\CSF\CSF staff\OR\OR-Python\~~OR_STOCK_IMAGES~~\Bat2.jpg"
            if logo_path:
                logo_image = Image.open(logo_path)
                logo_image = logo_image.resize((60, 60))
                self.logo_photo = ImageTk.PhotoImage(logo_image)
                logo_label = tk.Label(self.root, image=self.logo_photo)
                logo_label.place(relx=1.0, y=10, anchor='ne')
        except Exception:
            pass

        # Default paths
        self.image_dir = ""
        self.geochem_csv = ""
        self.geochem_csv_2 = ""
        self.geochem_csv_3 = ""
        self.output_dir = ""
        self.geochem_data = None
        self.geochem_data_2 = None
        self.geochem_data_3 = None

        # Selected columns per CSV
        self.selected_legends = []
        self.selected_legends_2 = []
        self.selected_legends_3 = []

        # Checkbox variables
        self.plot_vars = {}
        self.plot_vars_2 = {}
        self.plot_vars_3 = {}

        # Normalisation checkbox variables per CSV
        self.norm_vars = {}
        self.norm_vars_2 = {}
        self.norm_vars_3 = {}

        # Norm possible flags for CSVs (based on Rh column presence)
        self.norm_possible_1 = False
        self.norm_possible_2 = False
        self.norm_possible_3 = False

        # Default plotting parameters
        self.Resolution = 200
        self.default_square_width_cm = 10
        self.default_square_height_cm = 15
        self.default_adjustment = 1400
        self.default_batch_size = 5

        # Load last paths (fills self.image_dir, self.geochem_csv, etc.)
        self.load_last_paths()

        # GUI layout
        controls_frame = tk.Frame(self.root)
        controls_frame.pack(fill="x", padx=6, pady=6)

        # CSV1 frame - pastel blue
        csv1_bg = "#e8f4ff"
        self.csv1_frame = tk.LabelFrame(controls_frame, text="CSV 1 (Primary)", bg=csv1_bg, padx=6, pady=6)
        self.csv1_frame.pack(fill="x", padx=3, pady=3)

        # CSV2 frame - pastel green
        csv2_bg = "#eaf7ea"
        self.csv2_frame = tk.LabelFrame(controls_frame, text="CSV 2 (Comparison)", bg=csv2_bg, padx=6, pady=6)
        self.csv2_frame.pack(fill="x", padx=3, pady=3)

        # CSV3 frame - pastel pink
        csv3_bg = "#fff0f6"
        self.csv3_frame = tk.LabelFrame(controls_frame, text="CSV 3 (Optional)", bg=csv3_bg, padx=6, pady=6)
        self.csv3_frame.pack(fill="x", padx=3, pady=3)

        # Populate CSV blocks
        self._build_csv_block(self.csv1_frame, csv_index=1)
        self._build_csv_block(self.csv2_frame, csv_index=2)
        self._build_csv_block(self.csv3_frame, csv_index=3)

        # --- Image folder & Output folder widgets (EXPORT browse) ---
        io_frame = tk.Frame(self.root)
        io_frame.pack(fill='x', padx=6, pady=4)

        # Image folder row
        img_row = tk.Frame(io_frame)
        img_row.pack(fill='x', pady=2)
        tk.Label(img_row, text="LineScan Image Folder:").pack(side='left')
        self.image_entry = tk.Entry(img_row, width=50)
        self.image_entry.pack(side='left', padx=5, expand=True, fill='x')
        # pre-fill if load_last_paths populated self.image_dir
        if self.image_dir:
            self.image_entry.insert(0, self.image_dir)
        tk.Button(img_row, text="Browse", command=self.select_image_dir).pack(side='right')

        # Output folder row (export)
        out_row = tk.Frame(io_frame)
        out_row.pack(fill='x', pady=2)
        tk.Label(out_row, text="Output Folder:").pack(side='left')
        self.output_entry = tk.Entry(out_row, width=50)
        self.output_entry.pack(side='left', padx=5, expand=True, fill='x')
        if self.output_dir:
            self.output_entry.insert(0, self.output_dir)
        tk.Button(out_row, text="Browse", command=self.select_output_dir).pack(side='right')

        # Middle: selectable elements area (scrollable)
        tk.Label(self.root, text="Select elements and normalisation options:").pack()

        self.canvas = tk.Canvas(self.root, height=250)
        self.scrollable_frame = tk.Frame(self.canvas)
        self.scrollbar = tk.Scrollbar(self.root, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor='nw')
        self.scrollable_frame.bind(
            "<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        tk.Label(self.root, text="Plot Title (e.g., BGSCSF_BOREHOLE_YYYYMMDD):").pack()
        self.plot_title_entry = tk.Entry(self.root, width=60)
        self.plot_title_entry.pack()
        self.plot_title_entry.insert(0, "BGSCSF_BOREHOLE_YYYYMMDD")

        # Parameters (resolution, squares, etc.)
        self.create_parameter_widgets()

        # Additional options
        self.show_red_squares = tk.BooleanVar(value=True)
        tk.Checkbutton(self.root, text="Show Red Squares (only for XYZ)", variable=self.show_red_squares).pack()

        self.use_original_colour = tk.BooleanVar(value=False)
        tk.Checkbutton(self.root, text="Use Original JPEG Colour", variable=self.use_original_colour).pack()

        self.plot_global_elements = tk.BooleanVar(value=False)
        tk.Checkbutton(self.root, text="Plot Global Depth vs Element Graphs", variable=self.plot_global_elements).pack()

        self.apply_smoothing = tk.BooleanVar(value=False)
        smoothing_frame = tk.Frame(self.root)
        smoothing_frame.pack()
        tk.Checkbutton(smoothing_frame, text="Apply Rolling Average Smoothing", variable=self.apply_smoothing).pack(side='left')
        tk.Label(smoothing_frame, text="Window Size:").pack(side='left')
        self.smoothing_window_entry = tk.Entry(smoothing_frame, width=5)
        self.smoothing_window_entry.pack(side='left')
        self.smoothing_window_entry.insert(0, "5")

        # Run and About
        self.run_button = tk.Button(self.root, text="Run Plotting", command=self.run_plotting)
        self.run_button.pack(fill='x')
        self.run_button.config(state='disabled')

        tk.Button(self.root, text="About", command=self.show_about_info).pack(fill='x')

    # ------------------- Helper to build CSV block -------------------
    def _build_csv_block(self, parent_frame, csv_index=1):
        """
        Builds a CSV selection block inside parent_frame.
        csv_index: 1, 2, or 3
        """
        # File selection row
        row = tk.Frame(parent_frame, bg=parent_frame['bg'])
        row.pack(fill='x', pady=2)
        tk.Label(row, text=f"CSV {csv_index} file:", bg=parent_frame['bg']).pack(side='left')
        entry = tk.Entry(row, width=60)
        entry.pack(side='left', padx=5, expand=True, fill='x')
        if csv_index == 1:
            self.csv_entry = entry
            if self.geochem_csv:
                self.csv_entry.insert(0, self.geochem_csv)
        elif csv_index == 2:
            self.csv2_entry = entry
            if self.geochem_csv_2:
                self.csv2_entry.insert(0, self.geochem_csv_2)
        else:
            self.csv3_entry = entry
            if self.geochem_csv_3:
                self.csv3_entry.insert(0, self.geochem_csv_3)

        btn = tk.Button(row, text="Browse", command=(lambda idx=csv_index: self._select_csv(idx)))
        btn.pack(side='right')

        # Depth and Rh entries row
        row2 = tk.Frame(parent_frame, bg=parent_frame['bg'])
        row2.pack(fill='x', pady=2)
        tk.Label(row2, text="Depth Column Name:", bg=parent_frame['bg']).pack(side='left')
        depth_entry = tk.Entry(row2, width=20)
        depth_entry.pack(side='left', padx=(4, 10))
        if csv_index == 1:
            self.depth_col_entry = depth_entry
            self.depth_col_entry.insert(0, "Depth [cm]")
        elif csv_index == 2:
            self.depth_col_entry_2 = depth_entry
            self.depth_col_entry_2.insert(0, "Depth [cm]")
        else:
            self.depth_col_entry_3 = depth_entry
            self.depth_col_entry_3.insert(0, "Depth [cm]")

        tk.Label(row2, text="Rh Column Name:", bg=parent_frame['bg']).pack(side='left')
        rh_entry = tk.Entry(row2, width=20)
        rh_entry.pack(side='left', padx=(4, 10))
        if csv_index == 1:
            self.rh_col_entry = rh_entry
            self.rh_col_entry.insert(0, "Rh-Ka-Inc Area")
        elif csv_index == 2:
            self.rh_col_entry_2 = rh_entry
            self.rh_col_entry_2.insert(0, "Rh-Ka-Inc Area")
        else:
            self.rh_col_entry_3 = rh_entry
            self.rh_col_entry_3.insert(0, "Rh-Ka-Inc Area")

    def create_parameter_widgets(self):
        param_frame = tk.Frame(self.root)
        param_frame.pack(pady=6)

        tk.Label(param_frame, text="XRF Square Width (cm):").grid(row=0, column=0, sticky='e')
        self.square_width_entry = tk.Entry(param_frame, width=10)
        self.square_width_entry.grid(row=0, column=1)
        self.square_width_entry.insert(0, str(self.default_square_width_cm))

        tk.Label(param_frame, text="XRF Square Height (cm):").grid(row=1, column=0, sticky='e')
        self.square_height_entry = tk.Entry(param_frame, width=10)
        self.square_height_entry.grid(row=1, column=1)
        self.square_height_entry.insert(0, str(self.default_square_height_cm))

        tk.Label(param_frame, text="Vertical Adjustment (pixels):").grid(row=2, column=0, sticky='e')
        self.adjustment_entry = tk.Entry(param_frame, width=10)
        self.adjustment_entry.grid(row=2, column=1)
        self.adjustment_entry.insert(0, str(self.default_adjustment))

        tk.Label(param_frame, text="Batch Size (cores per image):").grid(row=3, column=0, sticky='e')
        self.batch_size_entry = tk.Entry(param_frame, width=10)
        self.batch_size_entry.grid(row=3, column=1)
        self.batch_size_entry.insert(0, str(self.default_batch_size))

        tk.Label(param_frame, text="Resolution (pixels/cm):").grid(row=4, column=0, sticky='e')
        self.resolution_entry = tk.Entry(param_frame, width=10)
        self.resolution_entry.grid(row=4, column=1)
        self.resolution_entry.insert(0, str(self.Resolution))

        # Colormap
        self.available_cmaps = [
            'gray', 'Greys', 'bone', 'pink', 'copper', 'viridis', 'plasma', 'inferno', 'magma', 'cividis',
            'hot', 'cool', 'spring', 'summer', 'autumn', 'winter', 'Wistia', 'coolwarm', 'bwr', 'seismic',
            'twilight', 'twilight_shifted', 'hsv', 'Pastel1', 'Pastel2', 'Paired', 'Accent', 'Dark2',
            'Set1', 'Set2', 'Set3', 'tab10', 'tab20', 'tab20b', 'tab20c', 'flag', 'prism', 'ocean',
            'gist_earth', 'terrain', 'gist_stern', 'gnuplot', 'gnuplot2', 'CMRmap', 'cubehelix', 'brg',
            'gist_rainbow', 'rainbow', 'jet', 'nipy_spectral', 'gist_ncar'
        ]
        tk.Label(param_frame, text="Select Image Colormap:").grid(row=5, column=0, sticky='e')
        self.cmap_var = tk.StringVar(value='gray')
        self.cmap_menu = tk.OptionMenu(param_frame, self.cmap_var, *self.available_cmaps)
        self.cmap_menu.grid(row=5, column=1, sticky='w')

    # ------------------- Path Management -------------------

    def load_last_paths(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r") as f:
                    data = json.load(f)
                    self.image_dir = data.get("image_dir", "")
                    self.geochem_csv = data.get("geochem_csv", "")
                    self.geochem_csv_2 = data.get("geochem_csv_2", "")
                    self.geochem_csv_3 = data.get("geochem_csv_3", "")
                    self.output_dir = data.get("output_dir", "")
            except Exception as e:
                print(f"Could not load last paths: {e}")

    def save_last_paths(self):
        data = {
            "image_dir": self.image_entry.get() if hasattr(self, 'image_entry') else self.image_dir,
            "geochem_csv": self.csv_entry.get() if hasattr(self, 'csv_entry') else self.geochem_csv,
            "geochem_csv_2": self.csv2_entry.get() if hasattr(self, 'csv2_entry') else self.geochem_csv_2,
            "geochem_csv_3": self.csv3_entry.get() if hasattr(self, 'csv3_entry') else self.geochem_csv_3,
            "output_dir": self.output_entry.get() if hasattr(self, 'output_entry') else self.output_dir,
        }
        with open(CONFIG_FILE, "w") as f:
            json.dump(data, f, indent=4)

    # ------------------- File selection handlers -------------------

    def _select_csv(self, idx):
        # initialdir tries to use CSV1's dir if present
        initial = os.path.dirname(self.csv_entry.get()) if hasattr(self, 'csv_entry') and self.csv_entry.get() else "."
        path = filedialog.askopenfilename(
            title=f"Select Geochemistry CSV {idx}",
            filetypes=[("CSV files", "*.csv")],
            initialdir=initial
        )
        if path:
            if idx == 1:
                self.csv_entry.delete(0, tk.END)
                self.csv_entry.insert(0, path)
                self.geochem_csv = path
                self.load_csv_and_populate_listbox()
            elif idx == 2:
                self.csv2_entry.delete(0, tk.END)
                self.csv2_entry.insert(0, path)
                self.geochem_csv_2 = path
                self.load_csv_2_and_populate_listbox()
            elif idx == 3:
                self.csv3_entry.delete(0, tk.END)
                self.csv3_entry.insert(0, path)
                self.geochem_csv_3 = path
                self.load_csv_3_and_populate_listbox()
            self.save_last_paths()

    def select_image_dir(self):
        path = filedialog.askdirectory(title="Select LineScan Image Directory", initialdir=self.image_entry.get() if hasattr(self, 'image_entry') and self.image_entry.get() else ".")
        if path:
            self.image_entry.delete(0, tk.END)
            self.image_entry.insert(0, path)
            self.image_dir = path
            self.save_last_paths()

    def select_output_dir(self):
        path = filedialog.askdirectory(title="Select Output Directory", initialdir=self.output_entry.get() if hasattr(self, 'output_entry') and self.output_entry.get() else ".")
        if path:
            self.output_entry.delete(0, tk.END)
            self.output_entry.insert(0, path)
            self.output_dir = path
            self.save_last_paths()

    # ------------------- CSV loading & UI population -------------------

    def load_csv_and_populate_listbox(self):
        try:
            self.geochem_data = pd.read_csv(self.csv_entry.get())
            self.geochem_data.columns = self.geochem_data.columns.str.strip()

            rh_col = self.rh_col_entry.get().strip() if hasattr(self, 'rh_col_entry') else ""
            self.norm_possible_1 = rh_col in self.geochem_data.columns

            # Clear the scrollable_frame and rebuild CSV1 section followed by CSV2/3 sections (if present)
            for widget in self.scrollable_frame.winfo_children():
                widget.destroy()
            self.plot_vars.clear()
            self.norm_vars.clear()
            self.plot_vars_2.clear()
            self.plot_vars_3.clear()
            self.norm_vars_2.clear()
            self.norm_vars_3.clear()

            # CSV1 checkboxes
            tk.Label(self.scrollable_frame, text="--- CSV 1 Columns ---", fg="black").pack(anchor='w', pady=3)
            for i, col in enumerate(self.geochem_data.columns):
                plot_var = tk.BooleanVar(value=False)
                norm_var = tk.BooleanVar(value=self.norm_possible_1)
                self.plot_vars[col] = plot_var
                self.norm_vars[col] = norm_var

                row = tk.Frame(self.scrollable_frame)
                row.pack(anchor='w', fill='x')
                tk.Checkbutton(row, text=col, variable=plot_var).pack(side='left', padx=(0, 10))
                norm_cb = tk.Checkbutton(row, text="Normalise by Rh (CSV1)", variable=norm_var)
                if not self.norm_possible_1:
                    norm_cb.config(state='disabled')
                norm_cb.pack(side='left')

            # CSV2/CSV3 sections will be appended if already loaded
            if self.geochem_csv_2:
                self.load_csv_2_and_populate_listbox(append_only=True)
            if self.geochem_csv_3:
                self.load_csv_3_and_populate_listbox(append_only=True)

            self.run_button.config(state='normal')
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load CSV1: {e}")
            self.run_button.config(state='disabled')

    def load_csv_2_and_populate_listbox(self, append_only=False):
        try:
            self.geochem_data_2 = pd.read_csv(self.csv2_entry.get())
            self.geochem_data_2.columns = self.geochem_data_2.columns.str.strip()

            rh_col_2 = self.rh_col_entry_2.get().strip() if hasattr(self, 'rh_col_entry_2') else ""
            self.norm_possible_2 = rh_col_2 in self.geochem_data_2.columns

            if not append_only:
                for widget in self.scrollable_frame.winfo_children():
                    widget.destroy()
                if self.geochem_data is not None:
                    tk.Label(self.scrollable_frame, text="--- CSV 1 Columns ---", fg="black").pack(anchor='w', pady=3)
                    for col in self.geochem_data.columns:
                        plot_var = self.plot_vars.get(col, tk.BooleanVar(value=False))
                        norm_var = self.norm_vars.get(col, tk.BooleanVar(value=False))
                        row = tk.Frame(self.scrollable_frame)
                        row.pack(anchor='w', fill='x')
                        tk.Checkbutton(row, text=col, variable=plot_var).pack(side='left', padx=(0, 10))
                        norm_cb = tk.Checkbutton(row, text="Normalise by Rh (CSV1)", variable=norm_var)
                        if not self.norm_possible_1:
                            norm_cb.config(state='disabled')
                        norm_cb.pack(side='left')

            tk.Label(self.scrollable_frame, text="--- CSV 2 Columns ---", fg="black").pack(anchor='w', pady=3)
            for col in self.geochem_data_2.columns:
                plot_var = tk.BooleanVar(value=False)
                norm_var = tk.BooleanVar(value=self.norm_possible_2)
                self.plot_vars_2[col] = plot_var
                self.norm_vars_2[col] = norm_var
                row = tk.Frame(self.scrollable_frame)
                row.pack(anchor='w', fill='x')
                tk.Checkbutton(row, text=f"(CSV2) {col}", variable=plot_var).pack(side='left', padx=(0, 10))
                norm_cb = tk.Checkbutton(row, text="Normalise by Rh (CSV2)", variable=norm_var)
                if not self.norm_possible_2:
                    norm_cb.config(state='disabled')
                norm_cb.pack(side='left')

            if self.geochem_csv_3:
                self.load_csv_3_and_populate_listbox(append_only=True)

            self.run_button.config(state='normal')
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load CSV2: {e}")

    def load_csv_3_and_populate_listbox(self, append_only=False):
        try:
            self.geochem_data_3 = pd.read_csv(self.csv3_entry.get())
            self.geochem_data_3.columns = self.geochem_data_3.columns.str.strip()

            rh_col_3 = self.rh_col_entry_3.get().strip() if hasattr(self, 'rh_col_entry_3') else ""
            self.norm_possible_3 = rh_col_3 in self.geochem_data_3.columns

            if not append_only:
                for widget in self.scrollable_frame.winfo_children():
                    widget.destroy()
                if self.geochem_data is not None:
                    tk.Label(self.scrollable_frame, text="--- CSV 1 Columns ---", fg="black").pack(anchor='w', pady=3)
                    for col in self.geochem_data.columns:
                        plot_var = self.plot_vars.get(col, tk.BooleanVar(value=False))
                        norm_var = self.norm_vars.get(col, tk.BooleanVar(value=False))
                        row = tk.Frame(self.scrollable_frame)
                        row.pack(anchor='w', fill='x')
                        tk.Checkbutton(row, text=col, variable=plot_var).pack(side='left', padx=(0, 10))
                        norm_cb = tk.Checkbutton(row, text="Normalise by Rh (CSV1)", variable=norm_var)
                        if not self.norm_possible_1:
                            norm_cb.config(state='disabled')
                        norm_cb.pack(side='left')
                if self.geochem_data_2 is not None:
                    tk.Label(self.scrollable_frame, text="--- CSV 2 Columns ---", fg="black").pack(anchor='w', pady=3)
                    for col in self.geochem_data_2.columns:
                        plot_var = self.plot_vars_2.get(col, tk.BooleanVar(value=False))
                        norm_var = self.norm_vars_2.get(col, tk.BooleanVar(value=False))
                        row = tk.Frame(self.scrollable_frame)
                        row.pack(anchor='w', fill='x')
                        tk.Checkbutton(row, text=f"(CSV2) {col}", variable=plot_var).pack(side='left', padx=(0, 10))
                        norm_cb = tk.Checkbutton(row, text="Normalise by Rh (CSV2)", variable=norm_var)
                        if not self.norm_possible_2:
                            norm_cb.config(state='disabled')
                        norm_cb.pack(side='left')

            tk.Label(self.scrollable_frame, text="--- CSV 3 Columns ---", fg="black").pack(anchor='w', pady=3)
            for col in self.geochem_data_3.columns:
                plot_var = tk.BooleanVar(value=False)
                norm_var = tk.BooleanVar(value=self.norm_possible_3)
                self.plot_vars_3[col] = plot_var
                self.norm_vars_3[col] = norm_var
                row = tk.Frame(self.scrollable_frame)
                row.pack(anchor='w', fill='x')
                tk.Checkbutton(row, text=f"(CSV3) {col}", variable=plot_var).pack(side='left', padx=(0, 10))
                norm_cb = tk.Checkbutton(row, text="Normalise by Rh (CSV3)", variable=norm_var)
                if not self.norm_possible_3:
                    norm_cb.config(state='disabled')
                norm_cb.pack(side='left')

            self.run_button.config(state='normal')
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load CSV3: {e}")

    def sanitize_filename(self, title):
        return re.sub(r'[\\/*?:"<>|]', "_", title.replace(" ", "_"))

    # ------------------- Plotting -------------------
    def run_plotting(self):
        # Basic checks
        if not hasattr(self, 'image_entry') or not self.image_entry.get() or not self.csv_entry.get() or not self.output_entry.get():
            messagebox.showerror("Error", "Please select image directory, CSV1 file, and output directory.")
            return

        # Populate paths and save
        self.image_dir = self.image_entry.get()
        self.geochem_csv = self.csv_entry.get()
        self.geochem_csv_2 = self.csv2_entry.get() if hasattr(self, 'csv2_entry') else ""
        self.geochem_csv_3 = self.csv3_entry.get() if hasattr(self, 'csv3_entry') else ""
        self.output_dir = self.output_entry.get()
        self.save_last_paths()

        # load CSV dataframes (if not already loaded)
        try:
            if self.geochem_data is None and os.path.exists(self.geochem_csv):
                self.geochem_data = pd.read_csv(self.geochem_csv)
                self.geochem_data.columns = self.geochem_data.columns.str.strip()
            if self.geochem_csv_2 and (self.geochem_data_2 is None):
                self.geochem_data_2 = pd.read_csv(self.geochem_csv_2)
                self.geochem_data_2.columns = self.geochem_data_2.columns.str.strip()
            if self.geochem_csv_3 and (self.geochem_data_3 is None):
                self.geochem_data_3 = pd.read_csv(self.geochem_csv_3)
                self.geochem_data_3.columns = self.geochem_data_3.columns.str.strip()
        except Exception as e:
            messagebox.showerror("Error", f"Failed to read CSV files: {e}")
            return

        # Selected columns per CSV from UI
        self.selected_legends = [col for col, var in self.plot_vars.items() if var.get()]
        self.selected_legends_2 = [col for col, var in self.plot_vars_2.items() if var.get()]
        self.selected_legends_3 = [col for col, var in self.plot_vars_3.items() if var.get()]

        if not (self.selected_legends or self.selected_legends_2 or self.selected_legends_3):
            messagebox.showerror("Error", "Please select at least one element column to plot from any CSV.")
            return

        # Map to indices for CSV1, CSV2, CSV3 where applicable
        self.selected_columns = [self.geochem_data.columns.get_loc(c) for c in self.selected_legends if c in self.geochem_data.columns]
        selected_columns_2 = [self.geochem_data_2.columns.get_loc(c) for c in self.selected_legends_2 if self.geochem_data_2 is not None and c in self.geochem_data_2.columns] if self.geochem_data_2 is not None else []
        selected_columns_3 = [self.geochem_data_3.columns.get_loc(c) for c in self.selected_legends_3 if self.geochem_data_3 is not None and c in self.geochem_data_3.columns] if self.geochem_data_3 is not None else []

        # Normalisation flags per CSV
        norm_flags_1 = {col: self.norm_vars.get(col, tk.BooleanVar(value=False)).get() for col in self.selected_legends}
        norm_flags_2 = {col: self.norm_vars_2.get(col, tk.BooleanVar(value=False)).get() for col in self.selected_legends_2}
        norm_flags_3 = {col: self.norm_vars_3.get(col, tk.BooleanVar(value=False)).get() for col in self.selected_legends_3}

        # Parameters
        try:
            square_width_cm = float(self.square_width_entry.get())
            square_height_cm = float(self.square_height_entry.get())
            adjustment = int(self.adjustment_entry.get())
            batch_size = int(self.batch_size_entry.get())
            resolution = int(self.resolution_entry.get())
            if batch_size <= 0 or resolution <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Error", "Please enter valid positive numbers for all parameters.")
            return

        square_width = int((square_width_cm / 10) * resolution)
        square_height = int((square_height_cm / 10) * resolution)

        # Depth & Rh column names
        depth_col = self.depth_col_entry.get().strip() if hasattr(self, 'depth_col_entry') else ""
        depth_col_2 = self.depth_col_entry_2.get().strip() if hasattr(self, 'depth_col_entry_2') else ""
        depth_col_3 = self.depth_col_entry_3.get().strip() if hasattr(self, 'depth_col_entry_3') else ""
        rh_col = self.rh_col_entry.get().strip() if hasattr(self, 'rh_col_entry') else ""
        rh_col_2 = self.rh_col_entry_2.get().strip() if hasattr(self, 'rh_col_entry_2') else ""
        rh_col_3 = self.rh_col_entry_3.get().strip() if hasattr(self, 'rh_col_entry_3') else ""

        # Validate depth columns
        if not (depth_col and depth_col in self.geochem_data.columns):
            messagebox.showerror("Error", f"Depth column '{depth_col}' not found in CSV1.")
            return
        geochem_depths = self.geochem_data[depth_col]

        geochem_depths_2 = None
        if self.geochem_data_2 is not None and self.selected_legends_2:
            if not (depth_col_2 and depth_col_2 in self.geochem_data_2.columns):
                messagebox.showerror("Error", f"Depth column '{depth_col_2}' not found in CSV2.")
                return
            geochem_depths_2 = self.geochem_data_2[depth_col_2]

        geochem_depths_3 = None
        if self.geochem_data_3 is not None and self.selected_legends_3:
            if not (depth_col_3 and depth_col_3 in self.geochem_data_3.columns):
                messagebox.showerror("Error", f"Depth column '{depth_col_3}' not found in CSV3.")
                return
            geochem_depths_3 = self.geochem_data_3[depth_col_3]

        # Rh values for normalization per CSV where applicable
        rh_values_1 = self.geochem_data[rh_col] if rh_col in self.geochem_data.columns else None
        rh_values_2 = self.geochem_data_2[rh_col_2] if (self.geochem_data_2 is not None and rh_col_2 in self.geochem_data_2.columns) else None
        rh_values_3 = self.geochem_data_3[rh_col_3] if (self.geochem_data_3 is not None and rh_col_3 in self.geochem_data_3.columns) else None

        # Image files
        image_files = sorted([f for f in os.listdir(self.image_dir) if f.lower().endswith('.jpg')])
        if not image_files:
            messagebox.showerror("Error", "No JPG files found in the selected image directory.")
            return

        # Batch plotting (keep your original depth matching by filename)
        depth_pattern = re.compile(r'(\d{6})-(\d{6})')
        batches = [image_files[i:i + batch_size] for i in range(0, len(image_files), batch_size)]
        font_props = font_manager.FontProperties(weight='bold', size=22)

        plot_title = self.plot_title_entry.get().strip() or "BGSCSF_BOREHOLE_YYYYMMDD"

        # Build master list of rows to plot
        rows = list(self.selected_legends)
        for col in self.selected_legends_2:
            if col not in rows:
                rows.append(col)
        for col in self.selected_legends_3:
            if col not in rows:
                rows.append(col)

        # Initialize element min/max across CSVs
        element_min_max = {col: (float('inf'), float('-inf')) for col in rows}

        # Compute min/max across batches and across CSVs
        for batch in batches:
            for image_file in batch:
                match = depth_pattern.search(image_file)
                if not match:
                    continue
                start_depth_cm = int(match.group(1))
                end_depth_cm = int(match.group(2))

                # CSV1 mask
                mask1 = (geochem_depths >= start_depth_cm) & (geochem_depths <= end_depth_cm)
                for row_name in rows:
                    if row_name in self.geochem_data.columns:
                        col_idx = self.geochem_data.columns.get_loc(row_name)
                        restricted_values = self.geochem_data.iloc[:, col_idx][mask1]
                        if (row_name in norm_flags_1) and norm_flags_1[row_name] and rh_values_1 is not None:
                            normalized = restricted_values / rh_values_1[mask1]
                        else:
                            normalized = restricted_values.copy()
                        normalized = normalized.dropna()
                        if not normalized.empty:
                            mn, mx = element_min_max[row_name]
                            element_min_max[row_name] = (min(mn, normalized.min()), max(mx, normalized.max()))

                # CSV2 mask
                if geochem_depths_2 is not None:
                    mask2 = (geochem_depths_2 >= start_depth_cm) & (geochem_depths_2 <= end_depth_cm)
                    for row_name in rows:
                        if row_name in self.geochem_data_2.columns:
                            col_idx2 = self.geochem_data_2.columns.get_loc(row_name)
                            restricted_values2 = self.geochem_data_2.iloc[:, col_idx2][mask2].dropna()
                            if not restricted_values2.empty:
                                mn, mx = element_min_max[row_name]
                                element_min_max[row_name] = (min(mn, restricted_values2.min()), max(mx, restricted_values2.max()))

                # CSV3 mask
                if geochem_depths_3 is not None:
                    mask3 = (geochem_depths_3 >= start_depth_cm) & (geochem_depths_3 <= end_depth_cm)
                    for row_name in rows:
                        if row_name in self.geochem_data_3.columns:
                            col_idx3 = self.geochem_data_3.columns.get_loc(row_name)
                            restricted_values3 = self.geochem_data_3.iloc[:, col_idx3][mask3].dropna()
                            if not restricted_values3.empty:
                                mn, mx = element_min_max[row_name]
                                element_min_max[row_name] = (min(mn, restricted_values3.min()), max(mx, restricted_values3.max()))

        # Fix missing ranges
        for k, (mn, mx) in element_min_max.items():
            if mn == float('inf') or mx == float('-inf'):
                element_min_max[k] = (0.0, 1.0)

        # ------------------- Batch plotting (preserve original layout) -------------------
        for batch_idx, batch in enumerate(batches):
        # Dynamic figure height: 3 inches per data row + 4 inches for image row/title
            height_per_row = 3
            image_row_height = 4
            fig_height = len(rows) * height_per_row + image_row_height

            fig = plt.figure(figsize=(16 * len(batch) + 4, fig_height))
            gs = gridspec.GridSpec(len(rows) + 1, len(batch) + 1, width_ratios=[0.2] + [1] * len(batch))

            # Label column on the left
            ax_label = fig.add_subplot(gs[:, 0])
            ax_label.axis('off')
            ax_label.text(0.5, 0.5, plot_title, ha='center', va='center', fontproperties=font_props, rotation=90)

            batch_start = float('inf')
            batch_end = float('-inf')

            for idx, image_file in enumerate(batch):
                match = depth_pattern.search(image_file)
                if not match:
                    continue
                start_depth_cm = int(match.group(1))
                end_depth_cm = int(match.group(2))
                batch_start = min(batch_start, start_depth_cm)
                batch_end = max(batch_end, end_depth_cm)

                image_path = os.path.join(self.image_dir, image_file)
                image = Image.open(image_path)
                if not self.use_original_colour.get():
                    image = image.convert('L')
                    image_array = np.array(image)
                else:
                    image = image.convert('RGB')
                    image_array = np.array(image)

                # CSV1 masks and restricted arrays
                mask1 = (geochem_depths >= start_depth_cm) & (geochem_depths <= end_depth_cm)
                restricted_depths = geochem_depths[mask1]
                restricted_rh_1 = rh_values_1[mask1] if rh_values_1 is not None else None

                # CSV2 restricted
                if geochem_depths_2 is not None:
                    mask2 = (geochem_depths_2 >= start_depth_cm) & (geochem_depths_2 <= end_depth_cm)
                    restricted_depths_2 = geochem_depths_2[mask2]
                    restricted_rh_2 = rh_values_2[mask2] if rh_values_2 is not None else None
                else:
                    mask2 = None
                    restricted_depths_2 = None
                    restricted_rh_2 = None

                # CSV3 restricted
                if geochem_depths_3 is not None:
                    mask3 = (geochem_depths_3 >= start_depth_cm) & (geochem_depths_3 <= end_depth_cm)
                    restricted_depths_3 = geochem_depths_3[mask3]
                    restricted_rh_3 = rh_values_3[mask3] if rh_values_3 is not None else None
                else:
                    mask3 = None
                    restricted_depths_3 = None
                    restricted_rh_3 = None

                # For each row name create subplot (rows arranged vertically)
                for i, row_name in enumerate(rows):
                    ax = fig.add_subplot(gs[i, idx + 1])
                    plotted_any = False

                    # CSV1 plotting (solid line + circle scatter) if selected
                    if row_name in self.geochem_data.columns and row_name in self.selected_legends:
                        col_idx = self.geochem_data.columns.get_loc(row_name)
                        restricted_values = self.geochem_data.iloc[:, col_idx][mask1]
                        if norm_flags_1.get(row_name, False) and restricted_rh_1 is not None:
                            normalized = restricted_values / restricted_rh_1
                        else:
                            normalized = restricted_values.copy()

                        valid_mask = normalized.notna() & restricted_depths.notna()
                        if valid_mask.any():
                            min_val, max_val = element_min_max[row_name]
                            ax.plot(restricted_depths[valid_mask], normalized[valid_mask], color=f'C{i}', linewidth=2)
                            ax.scatter(restricted_depths[valid_mask], normalized[valid_mask], color=f'C{i}', s=30, marker='o')
                            ax.set_xlim(start_depth_cm, end_depth_cm)
                            ax.set_ylim(min_val, max_val)
                            ax.grid(True)
                            plotted_any = True

                    # CSV2 plotting (overlay) if selected - triangle markers
                    if geochem_depths_2 is not None and row_name in self.geochem_data_2.columns and row_name in self.selected_legends_2:
                        col_idx2 = self.geochem_data_2.columns.get_loc(row_name)
                        restricted_values2 = self.geochem_data_2.iloc[:, col_idx2][mask2]
                        if norm_flags_2.get(row_name, False) and restricted_rh_2 is not None:
                            normalized2 = restricted_values2 / restricted_rh_2
                        else:
                            normalized2 = restricted_values2.copy()

                        valid_mask2 = normalized2.notna() & restricted_depths_2.notna()
                        if valid_mask2.any():
                            min_val, max_val = element_min_max[row_name]
                            ax.plot(restricted_depths_2[valid_mask2], normalized2[valid_mask2], color=f'C{i}', linewidth=2)
                            ax.scatter(restricted_depths_2[valid_mask2], normalized2[valid_mask2], color=f'C{i}', s=40, marker='^')  # triangle
                            ax.set_xlim(start_depth_cm, end_depth_cm)
                            ax.set_ylim(min_val, max_val)
                            ax.grid(True)
                            plotted_any = True

                    # CSV3 plotting (overlay) if selected - x markers
                    if geochem_depths_3 is not None and row_name in self.geochem_data_3.columns and row_name in self.selected_legends_3:
                        col_idx3 = self.geochem_data_3.columns.get_loc(row_name)
                        restricted_values3 = self.geochem_data_3.iloc[:, col_idx3][mask3]
                        if norm_flags_3.get(row_name, False) and restricted_rh_3 is not None:
                            normalized3 = restricted_values3 / restricted_rh_3
                        else:
                            normalized3 = restricted_values3.copy()

                        valid_mask3 = normalized3.notna() & restricted_depths_3.notna()
                        if valid_mask3.any():
                            min_val, max_val = element_min_max[row_name]
                            ax.plot(restricted_depths_3[valid_mask3], normalized3[valid_mask3], color=f'C{i}', linewidth=2)
                            ax.scatter(restricted_depths_3[valid_mask3], normalized3[valid_mask3], color=f'C{i}', s=30, marker='x')
                            ax.set_xlim(start_depth_cm, end_depth_cm)
                            ax.set_ylim(min_val, max_val)
                            ax.grid(True)
                            plotted_any = True

                    # y-labels and ticks handling to mimic original behaviour
                    if idx == 0:
                        # if CSV1 normalization applied for this row_name, show /Rh (only for CSV1 normalization)
                        label = row_name
                        if row_name in self.geochem_data.columns and norm_flags_1.get(row_name, False):
                            label = f"{row_name} / Rh"
                        ax.set_ylabel(label, fontproperties=font_manager.FontProperties(weight='bold', size=15))
                    else:
                        ax.set_yticklabels([])

                    if i != len(rows) - 1:
                        ax.set_xticklabels([])

                    # If overlays used and we are in the first column, add small legend distinguishing CSV sources
                    if idx == 0 and plotted_any:
                        handles = []
                        labels = []
                        if row_name in self.selected_legends:
                            handles.append(plt.Line2D([], [], color=f'C{i}', marker='o', linestyle='-'))
                            labels.append('CSV1')
                        if row_name in self.selected_legends_2:
                            handles.append(plt.Line2D([], [], color=f'C{i}', marker='^', linestyle='-'))
                            labels.append('CSV2')
                        if row_name in self.selected_legends_3:
                            handles.append(plt.Line2D([], [], color=f'C{i}', marker='x', linestyle='-'))
                            labels.append('CSV3')
                        if handles:
                            ax.legend(handles=handles, labels=labels, loc='upper right', fontsize='small')

                # image axis at bottom of column
                ax_img = fig.add_subplot(gs[len(rows), idx + 1])
                if self.use_original_colour.get():
                    try:
                        ax_img.imshow(np.transpose(image_array, (1, 0, 2)), origin='lower')
                    except Exception:
                        ax_img.imshow(image_array, origin='lower')
                else:
                    try:
                        ax_img.imshow(np.transpose(image_array), cmap=self.cmap_var.get(), origin='lower')
                    except Exception:
                        ax_img.imshow(image_array, cmap=self.cmap_var.get(), origin='lower')
                ax_img.axis('off')
                ax_img.set_title(f'Core: {image_file}', fontproperties=font_manager.FontProperties(weight='bold', size=5))

                # Red squares (unchanged behavior) — use first CSV1 selected column as marker if it exists
                if self.show_red_squares.get() and len(self.selected_columns) > 0:
                    try:
                        marker_col_idx = self.selected_columns[0]
                        restricted_values_for_marker = self.geochem_data.iloc[:, marker_col_idx][mask1]
                        for j, depth in enumerate(restricted_depths):
                            if pd.notna(restricted_values_for_marker.iloc[j]):
                                row_idx = int((depth - start_depth_cm) * resolution)
                                rect = Rectangle((row_idx - square_width // 2, self.default_adjustment - square_height // 2),
                                                 square_width, square_height, edgecolor='red', facecolor='none', linewidth=2)
                                ax_img.add_patch(rect)
                    except Exception:
                        pass

            plt.subplots_adjust(wspace=0, hspace=0.1)
            plot_filename = os.path.join(
                self.output_dir,
                f'{self.sanitize_filename(plot_title)}_Geochem_Batch_{batch_idx + 1}_Depth_{batch_start}-{batch_end}-cm.jpg'
            )
            plt.savefig(plot_filename, format='jpg', dpi=300, bbox_inches='tight')
            print(f"Graph saved as {plot_filename}")
            plt.show()

        # ------------------- Global Element Plots (CSV1-focused, with optional CSV2/CSV3 overlays) -------------------
        if self.plot_global_elements.get():
            try:
                smoothing_window = int(self.smoothing_window_entry.get())
                if smoothing_window < 1:
                    raise ValueError("Smoothing window must be >= 1.")
            except ValueError:
                messagebox.showerror("Error", "Enter a valid integer for smoothing window.")
                return

            fig, axes = plt.subplots(len(self.selected_columns), 1, figsize=(12, 4 * len(self.selected_columns)), sharex=True)
            if len(self.selected_columns) == 1:
                axes = [axes]

            for i, col_index in enumerate(self.selected_columns):
                col_name = self.selected_legends[i]
                values = self.geochem_data.iloc[:, col_index]
                depths = self.geochem_data[depth_col]
                if norm_flags_1.get(col_name, False) and rh_values_1 is not None:
                    values = values / rh_values_1
                axes[i].plot(depths, values, label="CSV1 Raw", color='blue', alpha=0.6)
                if self.apply_smoothing.get():
                    smoothed = values.rolling(window=smoothing_window, min_periods=1, center=True).mean()
                    axes[i].plot(depths, smoothed, label=f"Smoothed (Window={smoothing_window})", color='red', alpha=0.8)
                ylabel = f"{col_name} / Rh" if norm_flags_1.get(col_name, False) else col_name
                axes[i].set_ylabel(ylabel, fontproperties=font_manager.FontProperties(weight='bold', size=12))
                axes[i].grid(True)
                axes[i].legend()

                # Overlay CSV2 CSV3 global if same column names selected
                if self.geochem_data_2 is not None and col_name in self.geochem_data_2.columns and col_name in self.selected_legends_2:
                    vals2 = self.geochem_data_2[col_name]
                    deps2 = self.geochem_data_2[depth_col_2]
                    if norm_flags_2.get(col_name, False) and rh_values_2 is not None:
                        vals2 = vals2 / rh_values_2
                    axes[i].plot(deps2, vals2, label='CSV2', linestyle='-', marker='^', markersize=4)
                    axes[i].legend()
                if self.geochem_data_3 is not None and col_name in self.geochem_data_3.columns and col_name in self.selected_legends_3:
                    vals3 = self.geochem_data_3[col_name]
                    deps3 = self.geochem_data_3[depth_col_3]
                    if norm_flags_3.get(col_name, False) and rh_values_3 is not None:
                        vals3 = vals3 / rh_values_3
                    axes[i].plot(deps3, vals3, label='CSV3', linestyle='-', marker='x', markersize=4)
                    axes[i].legend()

            axes[-1].set_xlabel("Depth (cm)", fontproperties=font_manager.FontProperties(weight='bold', size=12))
            plt.suptitle(f"{plot_title} - Global Element Trends", fontsize=16, fontweight='bold')
            global_filename = os.path.join(self.output_dir, f"{self.sanitize_filename(plot_title)}_Global_Element_Trends.jpg")
            plt.tight_layout(rect=[0, 0, 1, 0.96])
            plt.savefig(global_filename, format='jpg', dpi=300)
            print(f"Global graph saved as {global_filename}")
            plt.show()
            
                        # ------------------- Continuous Rotated Log Output -------------------
            try:
                # Collect all batch plot images
                batch_image_paths = []
                for batch_idx, batch in enumerate(batches):
                    batch_start = float('inf')
                    batch_end = float('-inf')
                    for image_file in batch:
                        match = re.search(r'(\d{6})-(\d{6})', image_file)
                        if match:
                            batch_start = min(batch_start, int(match.group(1)))
                            batch_end = max(batch_end, int(match.group(2)))
                    plot_filename = os.path.join(
                        self.output_dir,
                        f'{self.sanitize_filename(plot_title)}_Geochem_Batch_{batch_idx + 1}_Depth_{batch_start}-{batch_end}-cm.jpg'
                    )
                    batch_image_paths.append(plot_filename)
            
                # --- Helper: create rotated, stacked image ---
                def create_vertical_strip(image_paths, output_path):
                    rotated_images = []
                    for i, path in enumerate(image_paths):
                        img = Image.open(path)
                        img_rot = img.rotate(-90, expand=True)  # rotate clockwise
                        if i > 0:
                            # Crop top 50px (remove title) for all but first image
                            img_rot = img_rot.crop((0, 50, img_rot.width, img_rot.height))
                        rotated_images.append(img_rot)
            
                    max_width = max(img.width for img in rotated_images)
                    total_height = sum(img.height for img in rotated_images)
            
                    stacked_image = Image.new("RGB", (max_width, total_height), color="white")
                    y_offset = 0
                    for img in rotated_images:
                        stacked_image.paste(img, (0, y_offset))
                        y_offset += img.height
            
                    stacked_image.save(output_path)
                    return output_path
            
                # --- Helper: generate simple HTML to view stacked log ---
                def generate_html_for_log(stacked_image_path, html_output_path):
                    html_content = f"""
                    <!DOCTYPE html>
                    <html lang="en">
                    <head>
                        <meta charset="UTF-8">
                        <title>Continuous Geochem Log</title>
                        <style>
                            body {{ margin:0; padding:0; }}
                            img {{ display:block; max-width:100%; height:auto; }}
                        </style>
                    </head>
                    <body>
                        <img src="{stacked_image_path}" alt="Continuous Geochem Log">
                    </body>
                    </html>
                    """
                    with open(html_output_path, "w") as f:
                        f.write(html_content)
            
                # Paths for stacked image and HTML
                stacked_image_path = os.path.join(self.output_dir, f"{self.sanitize_filename(plot_title)}_Continuous_Log.jpg")
                html_output_path = os.path.join(self.output_dir, f"{self.sanitize_filename(plot_title)}_Continuous_Log.html")
            
                # Create stacked image and HTML
                create_vertical_strip(batch_image_paths, stacked_image_path)
                generate_html_for_log(stacked_image_path, html_output_path)
            
                print(f"Continuous log saved as {stacked_image_path}")
                print(f"HTML page saved as {html_output_path}")
            
            except Exception as e:
                print(f"Error creating continuous log: {e}")


    # ------------------- About -------------------
    def show_about_info(self):
        messagebox.showinfo("About", "Made by Owen.Rathbone."
"""
Geochemistry LineScan Plotter (OR-CULT) - Overview

This application is a GUI tool for visualizing and plotting geochemical 
line scan data from XRF core images and associated CSV data files. 

Main Features:
1. CSV Management:
   - Supports up to three CSV files (Primary, Comparison, Optional) containing 
     geochemical measurements.
   - Allows selection of columns (elements) to plot.
   - Provides optional normalization of element values using a specified Rh column.

2. Image Handling:
   - Reads line scan images (JPG) from a specified folder.
   - Displays images aligned with depth information from the CSVs.
   - Supports batch plotting (multiple cores per figure).
   - Option to show red markers/squares on the images corresponding to selected CSV values.
   - Option to display images in original color or grayscale with selectable colormap.

3. Plotting:
   - Creates depth vs element plots for each selected element across batches.
   - Overlays data from CSV2 and CSV3 if provided.
   - Supports optional global plots of element trends across entire cores.
   - Provides optional smoothing with a rolling average.
""")

if __name__ == "__main__":
    root = tk.Tk()
    app = GeochemPlotterApp(root)
    root.mainloop()
