# -*- coding: utf-8 -*-
"""
Created on Fri Jul 25 13:13:45 2025

@author: orathbone
"""

import os
import pandas as pd
from PIL import Image
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import re
from matplotlib import font_manager
import sys
from matplotlib.patches import Rectangle
import tkinter as tk
from tkinter import filedialog, messagebox

class GeochemPlotterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Geochemistry LineScan Plotter")

        # Initialize paths and data containers
        self.image_dir = None
        self.geochem_csv = None
        self.output_dir = None
        self.geochem_data = None
        self.selected_columns = []
        self.selected_legends = []

        # UI Elements
        tk.Button(root, text="Select LineScan Image Folder", command=self.select_image_dir).pack(fill='x')
        tk.Button(root, text="Select Geochemistry CSV", command=self.select_csv).pack(fill='x')
        tk.Button(root, text="Select Output Folder", command=self.select_output_dir).pack(fill='x')

        tk.Label(root, text="Select elements (columns) to plot:").pack()
        self.listbox = tk.Listbox(root, selectmode='multiple', width=60, height=15)
        self.listbox.pack()

        self.run_button = tk.Button(root, text="Run Plotting", command=self.run_plotting)
        self.run_button.pack(fill='x')
        self.run_button.config(state='disabled')  # Disabled until CSV is loaded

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
            self.geochem_data.columns = self.geochem_data.columns.str.strip()  # clean headers

            self.listbox.delete(0, tk.END)
            # Populate listbox with column names (excluding first few columns like depths)
            for col in self.geochem_data.columns:
                self.listbox.insert(tk.END, col)
            
            self.run_button.config(state='normal')
        except Exception as e:
            messagebox.showerror("Error", f"Failed to load CSV: {e}")
            self.run_button.config(state='disabled')

    def run_plotting(self):
        # Validate all paths and selections
        if not self.image_dir or not self.geochem_csv or not self.output_dir:
            messagebox.showerror("Error", "Please select image directory, CSV file, and output directory.")
            return

        selected_indices = self.listbox.curselection()
        if not selected_indices:
            messagebox.showerror("Error", "Please select at least one element column to plot.")
            return

        # Columns selected by user
        self.selected_legends = [self.listbox.get(i) for i in selected_indices]

        # For your code, we'll get the indices of these columns in the dataframe
        self.selected_columns = [self.geochem_data.columns.get_loc(c) for c in self.selected_legends]

        # Now run the main plotting code with these selections

        # For brevity, only relevant parts of your code are adapted here:

        geochem_data = self.geochem_data
        geochem_depths = geochem_data.iloc[:, 5]  # Assuming depth is still at col 5, else adapt

        # Find Rh column index and values
        rh_column_name = "Rh-Ka-Inc Area"
        if rh_column_name not in geochem_data.columns:
            messagebox.showerror("Error", f"'{rh_column_name}' column not found in CSV.")
            return
        rh_column_index = geochem_data.columns.get_loc(rh_column_name)
        rh_values = geochem_data.iloc[:, rh_column_index]

        Resolution = 200  # pixels per cm
        image_files = sorted([f for f in os.listdir(self.image_dir) if f.lower().endswith('.jpg')])
        if not image_files:
            messagebox.showerror("Error", "No JPG files found in the selected image directory.")
            return

        depth_pattern = re.compile(r'(\d{6})-(\d{6})')

        batch_size = 5
        batches = [image_files[i:i + batch_size] for i in range(0, len(image_files), batch_size)]
        font_props = font_manager.FontProperties(weight='bold', size=22)

        element_min_max = {col: (float('inf'), float('-inf')) for col in self.selected_legends}

        # First pass to find global min/max
        for batch in batches:
            for image_file in batch:
                match = depth_pattern.search(image_file)
                if not match:
                    print(f"Could not extract depth range from filename: {image_file}")
                    continue
                start_depth_cm = int(match.group(1))
                end_depth_cm = int(match.group(2)) if match.group(2) else None
                image_path = os.path.join(self.image_dir, image_file)

                image = Image.open(image_path).convert('L')
                image_array = np.array(image)
                if end_depth_cm is None:
                    end_depth_cm = (image_array.shape[0] / Resolution) + start_depth_cm

                mask = (geochem_depths >= start_depth_cm) & (geochem_depths <= end_depth_cm)
                restricted_rh_values = rh_values[mask]

                for i, col_index in enumerate(self.selected_columns):
                    restricted_values = geochem_data.iloc[:, col_index][mask]
                    normalized_values = restricted_values / restricted_rh_values
                    col_name = self.selected_legends[i]
                    current_min, current_max = element_min_max[col_name]
                    element_min_max[col_name] = (min(current_min, normalized_values.min()), max(current_max, normalized_values.max()))

        # Second pass: plot
        for batch_idx, batch in enumerate(batches):
            fig = plt.figure(figsize=(16 * len(batch) + 4, 16))
            gs = gridspec.GridSpec(len(self.selected_columns) + 1, len(batch) + 1, width_ratios=[0.2] + [1] * len(batch))

            ax_depth_label = fig.add_subplot(gs[:, 0])
            ax_depth_label.axis('off')
            ax_depth_label.text(0.5, 0.5, 'Humphry Alloys', ha='center', va='center', fontproperties=font_props, rotation=90)

            batch_start_depth = float('inf')
            batch_end_depth = float('-inf')

            for idx, image_file in enumerate(batch):
                match = depth_pattern.search(image_file)
                if not match:
                    print(f"Could not extract depth range from filename: {image_file}")
                    continue
                start_depth_cm = int(match.group(1))
                end_depth_cm = int(match.group(2)) if match.group(2) else None
                batch_start_depth = min(batch_start_depth, start_depth_cm)
                if end_depth_cm:
                    batch_end_depth = max(batch_end_depth, end_depth_cm)

                image_path = os.path.join(self.image_dir, image_file)
                image = Image.open(image_path).convert('L')
                image_array = np.array(image)
                if end_depth_cm is None:
                    end_depth_cm = (image_array.shape[0] / Resolution) + start_depth_cm

                mask = (geochem_depths >= start_depth_cm) & (geochem_depths <= end_depth_cm)
                restricted_depths = geochem_depths[mask]
                restricted_rh_values = rh_values[mask]

                for i, col_index in enumerate(self.selected_columns):
                    ax_scatter = fig.add_subplot(gs[i, idx + 1])
                    restricted_values = geochem_data.iloc[:, col_index][mask]
                    normalized_values = restricted_values / restricted_rh_values
                    col_name = self.selected_legends[i]
                    min_val, max_val = element_min_max[col_name]

                    ax_scatter.plot(restricted_depths, normalized_values, color='C' + str(i), linewidth=2)
                    ax_scatter.scatter(restricted_depths, normalized_values, color='C' + str(i), s=30)
                    ax_scatter.set_xlim(start_depth_cm, end_depth_cm)
                    ax_scatter.set_ylim(min_val, max_val)
                    ax_scatter.grid(True)
                    if idx == 0:
                        ax_scatter.set_ylabel(f'{col_name} / Rh', fontproperties=font_manager.FontProperties(weight='bold', size=15))
                    else:
                        ax_scatter.set_yticklabels([])

                    if i != len(self.selected_columns) - 1:
                        ax_scatter.set_xticklabels([])

                # Core image
                ax_image = fig.add_subplot(gs[len(self.selected_columns), idx + 1])
                ax_image.imshow(np.transpose(image_array), cmap='gray', origin='lower')
                ax_image.axis('off')
                ax_image.set_title(f'Core: {image_file}', fontproperties=font_manager.FontProperties(weight='bold', size=10))

                adjustment = 1400
                square_width = int((10 / 10) * Resolution)
                square_height = int((15 / 10) * Resolution)

                for i, depth in enumerate(restricted_depths):
                    if pd.notna(restricted_values.iloc[i]):
                        row_idx = int((depth - start_depth_cm) * Resolution)
                        rect = Rectangle((row_idx - square_width // 2, adjustment - square_height // 2),
                                         square_width, square_height, edgecolor='red', facecolor='none', linewidth=2)
                        ax_image.add_patch(rect)

            plt.subplots_adjust(wspace=0, hspace=0.1)
            plot_filename = os.path.join(self.output_dir, f'Geochem_Split_Batch_{batch_idx + 1}_Depth_{batch_start_depth}-{batch_end_depth}-cm.jpg')
            plt.savefig(plot_filename, format='jpg', dpi=300, bbox_inches='tight')
            print(f"Graph saved as {plot_filename}")
            plt.show()

if __name__ == "__main__":
    root = tk.Tk()
    app = GeochemPlotterApp(root)
    root.mainloop()
