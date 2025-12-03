# -*- coding: utf-8 -*-
"""
Created on Wed Sep  3 17:36:12 2025

@author: bgscsf
"""

import os
import pandas as pd
from PIL import Image
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import re
from matplotlib import font_manager
from matplotlib.patches import Rectangle
import tkinter as tk
from tkinter import filedialog, messagebox


class GeochemPlotterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Geochemistry LineScan Plotter")

        self.image_dir = None
        self.geochem_csv = None
        self.output_dir = None
        self.geochem_data = None
        self.selected_columns = []
        self.selected_legends = []
        self.norm_flags = {}
        self.norm_possible = False  # Track if normalization is possible

        self.Resolution = 200
        self.default_square_width_cm = 10
        self.default_square_height_cm = 15
        self.default_adjustment = 1400
        self.default_batch_size = 5

        self.show_red_squares = tk.BooleanVar(value=True)

        tk.Button(root, text="Select LineScan Image Folder", command=self.select_image_dir).pack(fill='x')
        tk.Button(root, text="Select Geochemistry CSV", command=self.select_csv).pack(fill='x')
        tk.Button(root, text="Select Output Folder", command=self.select_output_dir).pack(fill='x')

        tk.Label(root, text="Select elements and normalisation options:").pack()

        self.canvas = tk.Canvas(root, height=250)
        self.scrollable_frame = tk.Frame(self.canvas)
        self.scrollbar = tk.Scrollbar(root, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=self.scrollbar.set)

        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor='nw')
        self.scrollable_frame.bind(
            "<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )

        self.plot_vars = {}
        self.norm_vars = {}

        tk.Label(root, text="Plot Title (e.g., BGSCSF_BOREHOLE_YYYYMMDD):").pack()
        self.plot_title_entry = tk.Entry(root, width=60)
        self.plot_title_entry.pack()
        self.plot_title_entry.insert(0, "BGSCSF_BOREHOLE_YYYYMMDD")

        param_frame = tk.Frame(root)
        param_frame.pack(pady=10)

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

        tk.Checkbutton(root, text="Show Red Squares", variable=self.show_red_squares).pack()

        # Option to use original JPEG colour
        self.use_original_colour = tk.BooleanVar(value=False)
        tk.Checkbutton(root, text="Use Original JPEG Colour", variable=self.use_original_colour).pack()

        # Global Plotting & Smoothing Options
        self.plot_global_elements = tk.BooleanVar(value=False)
        tk.Checkbutton(root, text="Plot Global Depth vs Element Graphs", variable=self.plot_global_elements).pack()

        self.apply_smoothing = tk.BooleanVar(value=False)
        smoothing_frame = tk.Frame(root)
        smoothing_frame.pack()
        tk.Checkbutton(smoothing_frame, text="Apply Rolling Average Smoothing", variable=self.apply_smoothing).pack(side='left')
        tk.Label(smoothing_frame, text="Window Size:").pack(side='left')
        self.smoothing_window_entry = tk.Entry(smoothing_frame, width=5)
        self.smoothing_window_entry.pack(side='left')
        self.smoothing_window_entry.insert(0, "5")

        self.run_button = tk.Button(root, text="Run Plotting", command=self.run_plotting)
        self.run_button.pack(fill='x')
        self.run_button.config(state='disabled')

        tk.Button(root, text="About", command=self.show_about_info).pack(fill='x')

    def select_image_dir(self):
        self.image_dir = filedialog.askdirectory(title="Select LineScan Image Directory")
        if self.image_dir:
            print(f"Selected image directory: {self.image_dir}")

    def select_csv(self):
        path = filedialog.askopenfilename(title="Select Geochemistry CSV", filetypes=[("CSV files", "*.csv")])
        if path:
            self.geochem_csv = path
            print(f"Selected CSV: {self.geochem_csv}")
            self.load_csv_and_populate_listbox()

    def select_output_dir(self):
        self.output_dir = filedialog.askdirectory(title="Select Output Directory")
        if self.output_dir:
            print(f"Selected output directory: {self.output_dir}")

    def load_csv_and_populate_listbox(self):
        try:
            self.geochem_data = pd.read_csv(self.geochem_csv)
            self.geochem_data.columns = self.geochem_data.columns.str.strip()

            # Determine if normalization is possible
            self.norm_possible = "Rh-Ka-Inc Area" in self.geochem_data.columns

            for widget in self.scrollable_frame.winfo_children():
                widget.destroy()
            self.plot_vars.clear()
            self.norm_vars.clear()

            for i, col in enumerate(self.geochem_data.columns):
                plot_var = tk.BooleanVar(value=False)
                norm_var = tk.BooleanVar(value=self.norm_possible)

                self.plot_vars[col] = plot_var

                row = tk.Frame(self.scrollable_frame)
                row.pack(anchor='w', fill='x')

                tk.Checkbutton(row, text=col, variable=plot_var).pack(side='left', padx=(0, 10))
                norm_cb = tk.Checkbutton(row, text="Normalise by Rh", variable=norm_var)
                if not self.norm_possible:
                    norm_cb.config(state='disabled')  # disable checkbox if normalization not possible
                norm_cb.pack(side='left')
                self.norm_vars[col] = norm_var

            self.run_button.config(state='normal')
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load CSV: {e}")
            self.run_button.config(state='disabled')

    def sanitize_filename(self, title):
        return re.sub(r'[\\/*?:"<>|]', "_", title.replace(" ", "_"))

    def run_plotting(self):
        if not self.image_dir or not self.geochem_csv or not self.output_dir:
            messagebox.showerror("Error", "Please select image directory, CSV file, and output directory.")
            return

        self.selected_legends = [col for col, var in self.plot_vars.items() if var.get()]
        if not self.selected_legends:
            messagebox.showerror("Error", "Please select at least one element column to plot.")
            return

        self.selected_columns = [self.geochem_data.columns.get_loc(c) for c in self.selected_legends]
        self.norm_flags = {col: self.norm_vars[col].get() for col in self.selected_legends}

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

        geochem_data = self.geochem_data
        geochem_depths = geochem_data["Depth [cm]"]

        if self.norm_possible:
            rh_values = geochem_data["Rh-Ka-Inc Area"]
        else:
            rh_values = None

        image_files = sorted([f for f in os.listdir(self.image_dir) if f.lower().endswith('.jpg')])
        if not image_files:
            messagebox.showerror("Error", "No JPG files found in the selected image directory.")
            return

        depth_pattern = re.compile(r'(\d{6})-(\d{6})')
        batches = [image_files[i:i + batch_size] for i in range(0, len(image_files), batch_size)]
        font_props = font_manager.FontProperties(weight='bold', size=22)

        plot_title = self.plot_title_entry.get().strip() or "BGSCSF_BOREHOLE_YYYYMMDD"
        safe_title = self.sanitize_filename(plot_title)

        element_min_max = {col: (float('inf'), float('-inf')) for col in self.selected_legends}

        # Calculate min/max for all elements
        for batch in batches:
            for image_file in batch:
                match = depth_pattern.search(image_file)
                if not match:
                    continue
                start_depth_cm = int(match.group(1))
                end_depth_cm = int(match.group(2))
                mask = (geochem_depths >= start_depth_cm) & (geochem_depths <= end_depth_cm)

                for i, col_index in enumerate(self.selected_columns):
                    col_name = self.selected_legends[i]
                    restricted_values = geochem_data.iloc[:, col_index][mask]
                    if self.norm_possible and self.norm_flags[col_name]:
                        normalized = restricted_values / rh_values[mask]
                    else:
                        normalized = restricted_values.copy()
                    # Remove NaNs
                    normalized = normalized.dropna()
                    if not normalized.empty:
                        min_val, max_val = element_min_max[col_name]
                        element_min_max[col_name] = (min(min_val, normalized.min()), max(max_val, normalized.max()))

        # Plotting batches
        for batch_idx, batch in enumerate(batches):
            fig = plt.figure(figsize=(16 * len(batch) + 4, 16))
            gs = gridspec.GridSpec(len(self.selected_columns) + 1, len(batch) + 1, width_ratios=[0.2] + [1] * len(batch))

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

                mask = (geochem_depths >= start_depth_cm) & (geochem_depths <= end_depth_cm)
                restricted_depths = geochem_depths[mask]
                if self.norm_possible:
                    restricted_rh = rh_values[mask]
                else:
                    restricted_rh = None

                for i, col_index in enumerate(self.selected_columns):
                    col_name = self.selected_legends[i]
                    restricted_values = geochem_data.iloc[:, col_index][mask]
                    if self.norm_possible and self.norm_flags[col_name]:
                        normalized = restricted_values / restricted_rh
                    else:
                        normalized = restricted_values.copy()

                    # Remove NaNs
                    valid_mask = normalized.notna() & restricted_depths.notna()
                    ax = fig.add_subplot(gs[i, idx + 1])
                    min_val, max_val = element_min_max[col_name]
                    ax.plot(restricted_depths[valid_mask], normalized[valid_mask], color=f'C{i}', linewidth=2)
                    ax.scatter(restricted_depths[valid_mask], normalized[valid_mask], color=f'C{i}', s=30)
                    ax.set_xlim(start_depth_cm, end_depth_cm)
                    ax.set_ylim(min_val, max_val)
                    ax.grid(True)
                    if idx == 0:
                        label = f"{col_name} / Rh" if self.norm_possible and self.norm_flags[col_name] else col_name
                        ax.set_ylabel(label, fontproperties=font_manager.FontProperties(weight='bold', size=15))
                    else:
                        ax.set_yticklabels([])
                    if i != len(self.selected_columns) - 1:
                        ax.set_xticklabels([])

                ax_img = fig.add_subplot(gs[len(self.selected_columns), idx + 1])
                if self.use_original_colour.get():
                    ax_img.imshow(np.transpose(image_array, (1, 0, 2)), origin='lower')
                else:
                    ax_img.imshow(np.transpose(image_array), cmap=self.cmap_var.get(), origin='lower')
                ax_img.axis('off')
                ax_img.set_title(f'Core: {image_file}', fontproperties=font_manager.FontProperties(weight='bold', size=10))

                if self.show_red_squares.get() and len(self.selected_columns) > 0:
                    restricted_values = geochem_data.iloc[:, self.selected_columns[0]][mask]
                    for i, depth in enumerate(restricted_depths):
                        if pd.notna(restricted_values.iloc[i]):
                            row_idx = int((depth - start_depth_cm) * resolution)
                            rect = Rectangle((row_idx - square_width // 2, self.default_adjustment - square_height // 2),
                                             square_width, square_height, edgecolor='red', facecolor='none', linewidth=2)
                            ax_img.add_patch(rect)

            plt.subplots_adjust(wspace=0, hspace=0.1)
            plot_filename = os.path.join(
                self.output_dir,
                f'{self.sanitize_filename(plot_title)}_Geochem_Batch_{batch_idx + 1}_Depth_{batch_start}-{batch_end}-cm.jpg'
            )
            plt.savefig(plot_filename, format='jpg', dpi=300, bbox_inches='tight')
            print(f"Graph saved as {plot_filename}")
            plt.show()

        # Global Element Graphs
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
                values = geochem_data.iloc[:, col_index]
                depths = geochem_data.iloc[:, 5]
                if self.norm_possible and self.norm_flags[col_name]:
                    values = values / rh_values
                axes[i].plot(depths, values, label="Raw", color='blue', alpha=0.6)
                if self.apply_smoothing.get():
                    smoothed = values.rolling(window=smoothing_window, min_periods=1, center=True).mean()
                    axes[i].plot(depths, smoothed, label=f"Smoothed (Window={smoothing_window})", color='red', alpha=0.8)
                ylabel = f"{col_name} / Rh" if self.norm_possible and self.norm_flags[col_name] else col_name
                axes[i].set_ylabel(ylabel, fontproperties=font_manager.FontProperties(weight='bold', size=12))
                axes[i].grid(True)
                axes[i].legend()

            axes[-1].set_xlabel("Depth (cm)", fontproperties=font_manager.FontProperties(weight='bold', size=12))
            plt.suptitle(f"{plot_title} - Global Element Trends", fontsize=16, fontweight='bold')
            global_filename = os.path.join(self.output_dir, f"{self.sanitize_filename(plot_title)}_Global_Element_Trends.jpg")
            plt.tight_layout(rect=[0, 0, 1, 0.96])
            plt.savefig(global_filename, format='jpg', dpi=300)
            print(f"Global graph saved as {global_filename}")
            plt.show()

    def show_about_info(self):
        messagebox.showinfo("About", "Made by Owen.Rathbone.\n\nThis code provides exact locations of LineScan to scanned data from the XYZ.")


if __name__ == "__main__":
    root = tk.Tk()
    app = GeochemPlotterApp(root)
    root.mainloop()
