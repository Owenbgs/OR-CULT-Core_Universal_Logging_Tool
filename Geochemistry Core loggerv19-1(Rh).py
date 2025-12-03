# -*- coding: utf-8 -*-
"""
Created on Fri Mar 28 15:37:40 2025

@author: orathbone
"""

import os
import pandas as pd
from PIL import Image
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import re
from matplotlib import font_manager  # Import for font management
import sys  # Add sys module for exiting the script
from matplotlib.patches import Rectangle

# File paths
image_dir = r'W:\SciFac\CSF\CSF staff\OR\OR-Python\Core Logger\LineScans'
geochem_data_path = r'W:\SciFac\CSF\CSF staff\OR\OR-Python\Core Logger\Geochemistry\Geochemistry.csv'
output_dir = r'W:\SciFac\CSF\CSF staff\OR\OR-Python\Core Logger\Plots'

# Read the geochemical data
geochem_data = pd.read_csv(geochem_data_path, skiprows=0)
geochem_depths = geochem_data.iloc[:, 5]  # Depth column

# Strip spaces from all column names to avoid issues with leading/trailing spaces
geochem_data.columns = geochem_data.columns.str.strip()

# Print all column names to verify the available columns
print("Available columns:", geochem_data.columns)

# Find the column index for "Rh-Ka-Inc Area" (dynamically)
rh_column_name = "Rh-Ka-Inc Area"
if rh_column_name in geochem_data.columns:
    rh_column_index = geochem_data.columns.get_loc(rh_column_name)
    # Extract the Rh values using the identified column index
    rh_values = geochem_data.iloc[:, rh_column_index]
else:
    print(f"Column '{rh_column_name}' not found in the data.")
    sys.exit()  # Use sys.exit() to stop execution

# Define the elements to analyze (e.g., "Ca", "Si", "S")
selected_elements = ["Mn","Zn","Al","Pb","Cr","Cu", "Mo","Ni"]  # User-defined elements 5 elements at a time to fit on the data correctly

# Create a dictionary for atomic numbers of elements
atomic_numbers = {
    "H": 1, "He": 2, "Li": 3, "Be": 4, "B": 5, "C": 6, "N": 7, "O": 8, "F": 9, "Ne": 10,
    "Na": 11, "Mg": 12, "Al": 13, "Si": 14, "P": 15, "S": 16, "Cl": 17, "Ar": 18, "K": 19,
    "Ca": 20, "Sc": 21, "Ti": 22, "V": 23, "Cr": 24, "Mn": 25, "Fe": 26, "Co": 27, "Ni": 28,
    "Cu": 29, "Zn": 30, "Ga": 31, "Ge": 32, "As": 33, "Se": 34, "Br": 35, "Kr": 36, "Rb": 37,
    "Sr": 38, "Y": 39, "Zr": 40, "Nb": 41, "Mo": 42, "Tc": 43, "Ru": 44, "Rh": 45, "Pd": 46,
    "Ag": 47, "Cd": 48, "In": 49, "Sn": 50, "Sb": 51, "I": 53, "Xe": 54, "Cs": 55, "Ba": 56,
    "La": 57, "Ce": 58, "Pr": 59, "Nd": 60, "Pm": 61, "Sm": 62, "Eu": 63, "Gd": 64, "Tb": 65,
    "Dy": 66, "Ho": 67, "Er": 68, "Tm": 69, "Yb": 70, "Lu": 71, "Hf": 72, "Ta": 73, "W": 74,
    "Re": 75, "Os": 76, "Ir": 77, "Pt": 78, "Au": 79, "Hg": 80, "Tl": 81, "Pb": 82, "Bi": 83,
    "Th": 90, "Pa": 91, "U": 92, "Np": 93, "Pu": 94, "Am": 95, "Cm": 96, "Bk": 97, "Cf": 98,
    "Es": 99, "Fm": 100, "Md": 101, "No": 102, "Lr": 103, "Rf": 104, "Db": 105, "Sg": 106,
    "Bh": 107, "Hs": 108, "Mt": 109, "Ds": 110, "Rg": 111, "Cn": 112, "Nh": 113, "Fl": 114,
    "Mc": 115, "Lv": 116, "Ts": 117, "Og": 118
}

# Sort the selected elements based on their atomic numbers in descending order (heaviest to lightest)
selected_elements_sorted = sorted(selected_elements, key=lambda x: atomic_numbers[x], reverse=True)

# Now adjust the columns for the sorted elements
selected_columns_sorted = []
selected_legends_sorted = []
for element in selected_elements_sorted:
    # Modify column name to match the exact format in the data (e.g., "Ca-Ka Area", "Si-Ka Area")
    column_name = f"{element}-Ka Area".strip()  # Remove extra spaces around element name
    # If the column name with or without space matches, add it
    column_name_no_space = f"{element}-Ka Area".strip()  # Considering space after element
    if column_name in geochem_data.columns:
        selected_columns_sorted.append(geochem_data.columns.get_loc(column_name))
        selected_legends_sorted.append(column_name)
    elif column_name_no_space in geochem_data.columns:
        selected_columns_sorted.append(geochem_data.columns.get_loc(column_name_no_space))
        selected_legends_sorted.append(column_name_no_space)
    else:
        print(f"Element '{element}' not found in the data.")
        sys.exit()  # Stop execution if the element is not found

# Update the `selected_elements`, `selected_columns`, and `selected_legends` variables
selected_elements = selected_elements_sorted
selected_columns = selected_columns_sorted
selected_legends = selected_legends_sorted

Resolution = 200  # Pixels per cm

# Get all .jpg files
image_files = sorted([f for f in os.listdir(image_dir) if f.lower().endswith('.jpg')])
if not image_files:
    print("No JPG files found in the directory.")
    sys.exit()  # Use sys.exit() to stop execution

# Regex pattern to extract start and end depths from filenames
depth_pattern = re.compile(r'(\d{6})-(\d{6})')

# Process images in batches
batch_size = 5
batches = [image_files[i:i + batch_size] for i in range(0, len(image_files), batch_size)]
font_props = font_manager.FontProperties(weight='bold', size=22)

# Precompute min and max for each element across all batches
element_min_max = {element: (float('inf'), float('-inf')) for element in selected_elements}

# First pass: Compute the global min and max for each element across all images
for batch_idx, batch in enumerate(batches):
    for idx, image_file in enumerate(batch):
        match = depth_pattern.search(image_file)
        if not match:
            print(f"Could not extract depth range from filename: {image_file}")
            continue

        start_depth_cm = int(match.group(1))
        end_depth_cm = int(match.group(2)) if match.group(2) else None
        image_path = os.path.join(image_dir, image_file)

        # Read and process the image
        image = Image.open(image_path).convert('L')
        image_array = np.array(image)
        if end_depth_cm is None:
            end_depth_cm = (image_array.shape[0] / Resolution) + start_depth_cm

        mask = (geochem_depths >= start_depth_cm) & (geochem_depths <= end_depth_cm)
        restricted_depths = geochem_depths[mask]
        restricted_rh_values = rh_values[mask]

        # Compute min/max for each element across this batch
        for i, col_index in enumerate(selected_columns):
            restricted_values = geochem_data.iloc[:, col_index][mask]
            normalized_values = restricted_values / restricted_rh_values
            element_min_max[selected_elements[i]] = (
                min(element_min_max[selected_elements[i]][0], normalized_values.min()),
                max(element_min_max[selected_elements[i]][1], normalized_values.max())
            )

# Second pass: Plot the graphs with consistent axis limits
for batch_idx, batch in enumerate(batches):
    fig = plt.figure(figsize=(16 * len(batch) + 4, 16))
    gs = gridspec.GridSpec(len(selected_columns) + 1, len(batch) + 1, width_ratios=[0.2] + [1] * len(batch))

    # Depth Label
    ax_depth_label = fig.add_subplot(gs[:, 0])
    ax_depth_label.axis('off')
    ax_depth_label.text(0.5, 0.5, 'Humphry Alloys', ha='center', va='center', fontproperties=font_props, rotation=90)

    # Initialize variables for start and end depth for the batch
    batch_start_depth = float('inf')
    batch_end_depth = float('-inf')

    for idx, image_file in enumerate(batch):
        match = depth_pattern.search(image_file)
        if not match:
            print(f"Could not extract depth range from filename: {image_file}")
            continue

        start_depth_cm = int(match.group(1))
        end_depth_cm = int(match.group(2)) if match.group(2) else None

        # Update batch start and end depth
        batch_start_depth = min(batch_start_depth, start_depth_cm)
        if end_depth_cm:
            batch_end_depth = max(batch_end_depth, end_depth_cm)

        image_path = os.path.join(image_dir, image_file)

        # Read and process the image
        image = Image.open(image_path).convert('L')
        image_array = np.array(image)
        if end_depth_cm is None:
            end_depth_cm = (image_array.shape[0] / Resolution) + start_depth_cm

        mask = (geochem_depths >= start_depth_cm) & (geochem_depths <= end_depth_cm)
        restricted_depths = geochem_depths[mask]
        restricted_rh_values = rh_values[mask]

        # Process each geochemical dataset separately
        for i, col_index in enumerate(selected_columns):
            ax_scatter = fig.add_subplot(gs[i, idx + 1])
            restricted_values = geochem_data.iloc[:, col_index][mask]
            normalized_values = restricted_values / restricted_rh_values

            # Use precomputed global min and max for consistent axis limits
            min_val, max_val = element_min_max[selected_elements[i]]

            ax_scatter.plot(restricted_depths, normalized_values, color='C' + str(i), linewidth=2)
            ax_scatter.scatter(restricted_depths, normalized_values, color='C' + str(i), s=30)
            ax_scatter.set_xlim(start_depth_cm, end_depth_cm)
            ax_scatter.set_ylim(min_val, max_val)
            ax_scatter.grid(True)
            if idx == 0:
                ax_scatter.set_ylabel(f'{selected_legends[i]} / Rh', fontproperties=font_manager.FontProperties(weight='bold', size=15))
            else:
                ax_scatter.set_yticklabels([])

            # Remove x-axis tick labels for all subplots except the last row (bottom row)
            if i != len(selected_columns) - 1:
                ax_scatter.set_xticklabels([])

        # Core Image
        ax_image = fig.add_subplot(gs[len(selected_columns), idx + 1])
        ax_image.imshow(np.transpose(image_array), cmap='gray', origin='lower')
        ax_image.axis('off')
        ax_image.set_title(f'Core: {image_file}', fontproperties=font_manager.FontProperties(weight='bold', size=10))

        # Keep dots on core image
        adjustment = 1400  # Adjust vertical position of dots
        top_y_position = adjustment
        dot_x_positions = []
        dot_y_positions = []

        # Define XRF head size in pixels
        square_width = int((10 / 10) * Resolution)  # 10mm → pixels
        square_height = int((15 / 10) * Resolution)  # 15mm → pixels

        for i, depth in enumerate(restricted_depths):
            if pd.notna(restricted_values.iloc[i]):
                row_idx = int((depth - start_depth_cm) * Resolution)
                rect = Rectangle((row_idx - square_width // 2, top_y_position - square_height // 2),
                                 square_width, square_height, edgecolor='red', facecolor='none', linewidth=2)
                ax_image.add_patch(rect)
                
                ax_image.scatter(dot_x_positions, dot_y_positions, color='red', s=15)  # Place dots on the core image

    plt.subplots_adjust(wspace=0, hspace=0.1)

    # Create filename including the start and end depth of the batch
    plot_filename = os.path.join(output_dir, f'Geochem_Split_Batch_{batch_idx + 1}_Depth_{batch_start_depth}-{batch_end_depth}-cm.jpg')

    plt.savefig(plot_filename, format='jpg', dpi=300, bbox_inches='tight')
    print(f"Graph saved as {plot_filename}")
    plt.show()
