# WGM
# A simple script to arrange images and PDFs onto a grid in a new PDF.
# The final PDF will be saved with a custom name in the current directory.
# This script is for the modern 'pypdf' library (v3.0.0+).

import os
import io
from pypdf import PdfReader, PdfWriter, PageObject, Transformation
from PIL import Image

# --- Helper functions (No changes here) ---

def is_pdf(filename):
    """Check if a file is a PDF."""
    return filename.lower().endswith(PDF_EXTENSION)

def image_to_pdf_bytes(filename, dpi=300):
    """Convert an image file to PDF data in memory."""
    try:
        with Image.open(filename) as img:
            if img.mode == 'RGBA':
                img = img.convert('RGB')
            buf = io.BytesIO()
            img.save(buf, format="PDF", resolution=dpi)
            buf.seek(0)
            return buf
    except Exception as e:
        print(f"Warning: Could not process image '{filename}'. Error: {e}")
        return None

def place_item(target_page, src_page, x, y, cell_width, cell_height):
    """
    Scales and places src_page onto target_page using the modern
    'merge_transformed_page' method.
    """
    src_width = float(src_page.mediabox.width)
    src_height = float(src_page.mediabox.height)
    if src_width == 0 or src_height == 0: return

    scale = min(cell_width / src_width, cell_height / src_height)
    scaled_w, scaled_h = src_width * scale, src_height * scale
    tx = x + (cell_width - scaled_w) / 2
    ty = y + (cell_height - scaled_h) / 2
    
    transform = Transformation().scale(scale).translate(tx, ty)
    target_page.merge_transformed_page(src_page, transform)

def get_integer_input(prompt, default=None):
    while True:
        try:
            value = input(prompt).strip()
            if default is not None and not value: return default
            return int(value)
        except ValueError: print("Please enter a valid integer.")

def get_float_input(prompt, default=None):
    while True:
        try:
            value = input(prompt).strip()
            if default is not None and not value: return default
            return float(value)
        except ValueError: print("Please enter a valid number.")

def get_layout_input():
    while True:
        try:
            chosen_layout = input("Choose layout (rows x cols, e.g., 3x2): ").strip()
            rows, cols = map(int, chosen_layout.lower().split('x'))
            return rows, cols
        except (ValueError, IndexError): print("Invalid layout format. Please use format like '3x2'.")

def get_page_layout():
    while True:
        layout = input("Page layout (portrait/landscape) [portrait]: ").strip().lower()
        if not layout: return 'portrait'
        if layout in ['portrait', 'landscape']: return layout
        print("Please enter 'portrait' or 'landscape'.")

def get_output_filename():
    while True:
        output_filename = input("\nEnter output filename (e.g., my_document.pdf): ").strip()
        if not output_filename: output_filename = "output.pdf"
        if not output_filename.lower().endswith('.pdf'): output_filename += '.pdf'
        if os.path.exists(output_filename):
            overwrite = input(f"File '{output_filename}' already exists. Overwrite? (y/n): ").strip().lower()
            if overwrite in ('y', 'yes'): return output_filename
            else: print("Please choose a different filename.")
        else: return output_filename


# --- Main script ---

# 1. Detect available files
IMAGE_EXTENSIONS = ('.png', '.jpg', '.jpeg', '.bmp', '.gif', '.tiff')
PDF_EXTENSION = ('.pdf',)
try:
    all_files = sorted([f for f in os.listdir('.') if f.lower().endswith(IMAGE_EXTENSIONS + PDF_EXTENSION)])
except FileNotFoundError:
    print("Error: The current directory does not exist."); exit()
if not all_files:
    print("No usable image or PDF files found."); exit()

print("Available files:")
for i, f in enumerate(all_files): print(f"  {i}: {f}")

# --- NEW SECTION: File Selection ---
selected_files = []
while True:
    try:
        file_input = input("\nEnter the numbers of the files to include (e.g., 1,2,3,4,5,6), or 'all': \n").strip().lower()
        print("Note that the selected files will be reordered from 0 to N-1 for grouping purposes.")
        if file_input == 'all':
            selected_files = all_files
            break

        indices = [int(x.strip()) for x in file_input.split(',')]
        # Validate indices
        if all(0 <= idx < len(all_files) for idx in indices):
            selected_files = [all_files[i] for i in indices]
            print(f"Selected {len(selected_files)} files.")
            break
        else:
            print(f"Error: Please enter numbers between 0 and {len(all_files) - 1}.")
    except ValueError:
        print("Invalid input. Please enter numbers separated by commas.")
# --- END OF NEW SECTION ---


# 2. Get User Inputs
print("\n--- Page Configuration ---")
while True:
    images_per_page = get_integer_input("How many items per page? ")
    page_layout = get_page_layout()
    rows, cols = get_layout_input()
    if rows * cols == images_per_page: break
    else:
        print(f"Error: Layout {rows}x{cols} != {images_per_page} items per page. They must be equal.")

margins_cm = get_float_input("Margins in cm [1.0]: ", 1.0)
spacing_cm = get_float_input("Space between items in cm [0.5]: ", 0.5)

# 3. Handle Grouping (Now uses the 'selected_files' list)
print("\n--- File Grouping ---")
groups, used_indices_in_selection = [], set()
while True:
    group_input = input("Enter a group of the SELECTED file numbers (or press Enter to finish): ").strip()
    if not group_input: break
    try:
        # User enters indices relative to the selected list
        relative_indices = [int(x.strip()) for x in group_input.split(',')]
        valid_group = True
        for idx in relative_indices:
            if not (0 <= idx < len(selected_files)):
                print(f"Error: Index {idx} is out of range for your selection (0-{len(selected_files)-1}).")
                valid_group = False; break
            if idx in used_indices_in_selection:
                print(f"Error: Index {idx} has already been used."); valid_group = False; break
        if valid_group:
            groups.append([selected_files[i] for i in relative_indices])
            used_indices_in_selection.update(relative_indices)
    except ValueError: print("Invalid input.")

# 4. Create the final ordered list of files
ordered_files = []
for group in groups: ordered_files.extend(group)
ordered_files.extend([f for i, f in enumerate(selected_files) if i not in used_indices_in_selection])
print(f"\nProcessing {len(ordered_files)} files in order...")

# 5. Calculate Page Geometry
PAGE_WIDTH_PT, PAGE_HEIGHT_PT = (595, 842)
if page_layout == 'landscape': PAGE_WIDTH_PT, PAGE_HEIGHT_PT = PAGE_HEIGHT_PT, PAGE_WIDTH_PT
margin_pts, spacing_pts = margins_cm * 28.35, spacing_cm * 28.35
content_width, content_height = PAGE_WIDTH_PT - (2 * margin_pts), PAGE_HEIGHT_PT - (2 * margin_pts)
cell_width = (content_width - (cols - 1) * spacing_pts) / cols
cell_height = (content_height - (rows - 1) * spacing_pts) / rows

# 6. Build the PDF
print("\n--- Creating PDF ---")
output_writer = PdfWriter()
def process_page_files(files_for_page):
    new_page = PageObject.create_blank_page(width=PAGE_WIDTH_PT, height=PAGE_HEIGHT_PT)
    for idx, item_file in enumerate(files_for_page):
        row, col = idx // cols, idx % cols
        x = margin_pts + col * (cell_width + spacing_pts)
        y = PAGE_HEIGHT_PT - margin_pts - (row + 1) * cell_height - (row * spacing_pts)
        try:
            reader = PdfReader(item_file) if is_pdf(item_file) else PdfReader(image_to_pdf_bytes(item_file))
            if reader and reader.pages:
                place_item(new_page, reader.pages[0], x, y, cell_width, cell_height)
        except Exception as e: print(f"Error processing file '{item_file}': {e}")
    return new_page

page_file_list = []
for filename in ordered_files:
    page_file_list.append(filename)
    if len(page_file_list) == images_per_page:
        output_writer.add_page(process_page_files(page_file_list))
        page_file_list = []
if page_file_list: 
    output_writer.add_page(process_page_files(page_file_list))
print(f"Created {len(output_writer.pages)} page(s).")

# 7. Get output filename and save the final PDF
output_filename = get_output_filename()
try:
    with open(output_filename, "wb") as f: output_writer.write(f)
    print(f"\nSuccessfully created '{output_filename}'")
    print(f"   - Total pages: {len(output_writer.pages)}")
    print(f"   - Layout: {rows}x{cols} per page")
    print(f"   - Processed {len(ordered_files)} files")
except Exception as e: print(f"\nAn error occurred while saving: {e}")