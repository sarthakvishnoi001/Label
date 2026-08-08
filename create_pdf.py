from pathlib import Path
from playwright.sync_api import sync_playwright
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.lib.utils import ImageReader

# ==========================================================
# SETTINGS
# ==========================================================

HTML_FILE = "label.html"
LABEL_IMAGE = "label.png"
SHEET_IMAGE = "sheet.png"
OUTPUT_PDF = "labels.pdf"

ROWS = 4
COLS = 2

DPI = 600

A4_WIDTH_MM = 210
A4_HEIGHT_MM = 297

MARGIN_MM = 3
H_GAP_MM = 6      # Distance between left & right columns
V_GAP_MM = 2      # Distance between rows

MM_TO_INCH = 1 / 25.4

A4_WIDTH = int(A4_WIDTH_MM * MM_TO_INCH * DPI)
A4_HEIGHT = int(A4_HEIGHT_MM * MM_TO_INCH * DPI)

margin = int(MARGIN_MM * MM_TO_INCH * DPI)
h_gap = int(H_GAP_MM * MM_TO_INCH * DPI)
v_gap = int(V_GAP_MM * MM_TO_INCH * DPI)

usable_width = A4_WIDTH - margin * 2 - h_gap * (COLS - 1)
usable_height = A4_HEIGHT - margin * 2 - v_gap * (ROWS - 1)

cell_width = usable_width // COLS
cell_height = usable_height // ROWS

print("=" * 50)
print("A4 :", A4_WIDTH, "x", A4_HEIGHT)
print("Cell:", cell_width, "x", cell_height)
print("=" * 50)

# ==========================================================
# RENDER HTML -> PNG
# ==========================================================

with sync_playwright() as p:

    browser = p.chromium.launch(
        headless=True,
        args=["--disable-web-security"]
    )

    page = browser.new_page(
        viewport={
            "width": 900,
            "height": 1200
        },
        device_scale_factor=8
    )

    page.goto(
        Path(HTML_FILE).resolve().as_uri(),
        wait_until="networkidle"
    )

    page.wait_for_timeout(500)

    # Capture ONLY the label
    locator = page.locator("main.sheet")

    locator.screenshot(
        path=LABEL_IMAGE
    )

    browser.close()

print("Label PNG created.")

# ==========================================================
# LOAD LABEL IMAGE
# ==========================================================

label = Image.open(LABEL_IMAGE).convert("RGB")

label_width = label.width
label_height = label.height

print("Original:", label_width, "x", label_height)

aspect = label_width / label_height

# ==========================================================
# CALCULATE BIGGEST SIZE
# ==========================================================

FILL = 0.92

max_width = int(cell_width * FILL)
max_height = int(cell_height * FILL)

new_width = max_width
new_height = int(new_width / aspect)

if new_height > max_height:

    new_height = max_height
    new_width = int(new_height * aspect)

print("Scaled:", new_width, "x", new_height)

label = label.resize(
    (new_width, new_height),
    Image.LANCZOS
)

# ==========================================================
# CREATE A4 CANVAS
# ==========================================================

sheet = Image.new(
    "RGB",
    (A4_WIDTH, A4_HEIGHT),
    "white"
)

offset_x = (cell_width - new_width) // 2
offset_y = (cell_height - new_height) // 2

print("Canvas ready.")
# ==========================================================
# PASTE LABELS ON A4
# ==========================================================

for row in range(ROWS):

    for col in range(COLS):

        x = margin + col * (cell_width + h_gap) + offset_x
        y = margin + row * (cell_height + v_gap) + offset_y

        sheet.paste(label, (x, y))

print("8 labels placed successfully.")

# ==========================================================
# SAVE HIGH RESOLUTION IMAGE
# ==========================================================

sheet.save(
    SHEET_IMAGE,
    dpi=(DPI, DPI),
    quality=100
)

print("Saved:", SHEET_IMAGE)

# ==========================================================
# CREATE PDF
# ==========================================================

page_width = A4_WIDTH_MM / 25.4 * 72
page_height = A4_HEIGHT_MM / 25.4 * 72

pdf = canvas.Canvas(
    OUTPUT_PDF,
    pagesize=(page_width, page_height)
)

pdf.drawImage(
    ImageReader(SHEET_IMAGE),
    0,
    0,
    width=page_width,
    height=page_height,
    preserveAspectRatio=False,
    mask='auto'
)

pdf.showPage()
pdf.save()

print("=" * 60)
print("PDF CREATED SUCCESSFULLY")
print("Output :", OUTPUT_PDF)
print("=" * 60)

# ==========================================================
# OPTIONAL CLEANUP
# ==========================================================

# Uncomment if you don't want to keep the PNGs

# try:
#     Path(LABEL_IMAGE).unlink()
# except:
#     pass

# try:
#     Path(SHEET_IMAGE).unlink()
# except:
#     pass