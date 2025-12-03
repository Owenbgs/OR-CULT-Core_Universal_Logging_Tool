# -*- coding: utf-8 -*-
"""
Created on Mon Mar  3 16:07:02 2025

@author: bgscsf
"""

import os
import pandas as pd
from PIL import Image
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import re
from matplotlib import font_manager  # Import for font management

# File paths
image_dir = r'W:\SciFac\CSF\CSF staff\OR\OR-Python\Core Logger\LineScans'
geochem_data_path = r'W:\SciFac\CSF\CSF staff\OR\OR-Python\Core Logger\Geochemistry\Geochemistry.csv'
output_dir = r'W:\SciFac\CSF\CSF staff\OR\OR-Python\Core Logger\Plots'

# Read the geochemical data
geochem_data = pd.read_csv(geochem_data_path, skiprows=0)
geochem_depths = geochem_data.iloc[:, 5]  # Depth column
rh_values = geochem_data.iloc[:, 67]  # Rh column

# Define available datasets
selected_columns = [21, 19, 25, 37]  # Example: choosing specific columns
selected_legends = [geochem_data.columns[i] for i in selected_columns]  # Column names

Resolution = 200  # Resolution of image (pixels per cm)

# Get all .jpg files in the directory
image_files = [f for f in os.listdir(image_dir) if f.lower().endswith('.jpg')]
image_files.sort()

if not image_files:
    print("No JPG files found in the directory.")
    exit()

# Regex pattern to extract the start and end depths from filenames
depth_pattern = re.compile(r'(\d{6})-(\d{6})')

# Determine global min and max for normalization
global_min, global_max = float('inf'), float('-inf')

for image_file in image_files:
    match = depth_pattern.search(image_file)
    if match:
        start_depth_cm = int(match.group(1))
        end_depth_cm = int(match.group(2)) if match.group(2) else None

        # Restrict geochemical data to core depth range
        mask = (geochem_depths >= start_depth_cm) & (geochem_depths <= end_depth_cm)
        for col_index in selected_columns:
            values = geochem_data.iloc[:, col_index][mask] / rh_values[mask]
            if values.notna().any():
                global_min = min(global_min, values.min())
                global_max = max(global_max, values.max())

# Ensure min starts at 0
global_min = 0

# Process images in batches
batch_size = 5
batches = [image_files[i:i + batch_size] for i in range(0, len(image_files), batch_size)]

# FontProperties for bold text
font_props = font_manager.FontProperties(weight='bold', size=22)  # Increased font size

# Process each batch
for batch_idx, batch in enumerate(batches):
    fig = plt.figure(figsize=(16 * len(batch) + 4, 16))  # Extra space for legend on the left
    gs = gridspec.GridSpec(2, len(batch) + 1, width_ratios=[0.2] + [1] * len(batch), height_ratios=[1, 0.5])

    legend_handles = []  # Store legend handles for first graph

    # Add "Depth" label on the far left with an offset of 600px down and 500px right
    ax_depth_label = fig.add_subplot(gs[0, 0])  # Empty subplot for label
    ax_depth_label.axis('off')  # Hide axes

    # Adjust text position for Depth
    fig_width, fig_height = fig.get_size_inches() * fig.dpi  # Get figure size in pixels
    offset_x = 2000 / fig_width  # Convert pixel offset to figure-relative units
    offset_y = 700 / fig_height  # Convert pixel offset to figure-relative units

    ax_depth_label.text(0.5 + offset_x, 0.5 - offset_y, 'Depth', ha='center', va='center', fontproperties=font_props, fontsize=22, rotation=90)

    for idx, image_file in enumerate(batch):
        match = depth_pattern.search(image_file)
        if not match:
            print(f"Could not extract depth range from filename: {image_file}")
            continue

        start_depth_cm = int(match.group(1))
        end_depth_cm = int(match.group(2)) if match.group(2) else None

        image_path = os.path.join(image_dir, image_file)
        print(f"Processing: {image_path} from {start_depth_cm}cm", end="")

        # Read and process the image
        image = Image.open(image_path).convert('L')
        image_array = np.array(image)

        if end_depth_cm is None:
            end_depth_cm = (image_array.shape[0] / Resolution) + start_depth_cm
            print(f" to estimated {end_depth_cm:.1f}cm")
        else:
            print(f" to {end_depth_cm}cm (from filename)")

        # Restrict geochemical data to core depth range
        mask = (geochem_depths >= start_depth_cm) & (geochem_depths <= end_depth_cm)
        restricted_depths = geochem_depths[mask]
        restricted_rh_values = rh_values[mask]

        # Plot normalized geochemical data
        ax_scatter = fig.add_subplot(gs[0, idx + 1])
        colors = ['red', 'blue', 'green', 'orange']

        for i, col_index in enumerate(selected_columns):
            restricted_values = geochem_data.iloc[:, col_index][mask]
            normalized_values = restricted_values / restricted_rh_values

            # Keep both scatter (dots) and lines
            line, = ax_scatter.plot(restricted_depths, normalized_values, color=colors[i], linewidth=2, alpha=0.7)  # Increase line width
            dots = ax_scatter.scatter(restricted_depths, normalized_values, color=colors[i], s=30)  # Increase dot size

            # Store only the first graph's legend items
            if idx == 0:
                legend_handles.append(dots)

        # Set y-axis label only for the first graph in the batch
        if idx == 0:
            ax_scatter.set_ylabel('Value / Rh', fontproperties=font_props)  # Set bold font
        else:
            ax_scatter.set_yticklabels([])  # Remove y-axis labels for other graphs

        ax_scatter.set_title(f'{image_file} (Normalized by Rh)', fontproperties=font_props)  # Set bold title
        ax_scatter.grid(True)
        ax_scatter.set_xlim(start_depth_cm, end_depth_cm)
        ax_scatter.set_ylim(global_min, global_max)  # Apply consistent y-axis

        # Rotate tick labels and apply bold font
        ax_scatter.tick_params(axis='x', rotation=90, labelsize=14, labelcolor='black', width=2)
        ax_scatter.tick_params(axis='y', rotation=90, labelsize=14, labelcolor='black', width=2)

        # Apply bold font to axis numbers (tick labels)
        for label in ax_scatter.get_xticklabels() + ax_scatter.get_yticklabels():
            label.set_fontproperties(font_props)

        # Display the core image
        ax_image = fig.add_subplot(gs[1, idx + 1])
        ax_image.imshow(np.transpose(image_array), cmap='gray', origin='lower')
        ax_image.axis('off')
        ax_image.set_title(f'Core Image: {image_file}', fontproperties=font_props)  # Set bold title

        # **KEEP DOTS ON CORE IMAGE**
        adjustment = 1600  # Adjust vertical position
        top_y_position = adjustment
        dot_x_positions = []
        dot_y_positions = []

        for i, depth in enumerate(restricted_depths):
            if pd.notna(restricted_values.iloc[i]):
                row_idx = int((depth - start_depth_cm) * Resolution)
                dot_x_positions.append(row_idx)
                dot_y_positions.append(top_y_position)

        ax_image.scatter(dot_x_positions, dot_y_positions, color='red', s=15)  # **THIS WAS NOT REMOVED**

    # Add the legend outside the first graph (left side)
    if legend_handles:
        legend_ax = fig.add_subplot(gs[0, 0])  # Empty subplot for legend
        legend_ax.axis('off')  # Hide axes

        # Get the figure size in pixels
        fig_width, fig_height = fig.get_size_inches() * fig.dpi  # Get figure size in pixels

        # Move legend 150px to the left
        offset_x = -150 / fig_width  # Convert pixel offset to figure-relative units

        # Create the legend with bold text
        legend = legend_ax.legend(handles=legend_handles,
                                  labels=[f"{selected_legends[i]}/Rh" for i in range(len(selected_columns))],
                                  loc='center', markerscale=6, frameon=True, prop=font_props, bbox_to_anchor=(0.5 + offset_x, 0.5))  # Adjusted position

        # Rotate legend text
        for text in legend.get_texts():
            text.set_rotation(45)

    # Adjust layout to remove space between subplots
    plt.subplots_adjust(wspace=0, hspace=0.1)  # Set horizontal and vertical spacing to 0

    # Save the plot
    plot_filename = os.path.join(output_dir, f'Geochem-1(Rh)_batch_{batch_idx + 1}.jpg')
    plt.savefig(plot_filename, format='jpg', dpi=300, bbox_inches='tight')
    print(f"Graph saved as {plot_filename}")
    plt.show()
