import fitz  # PyMuPDF
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
import os
import io
import json
from PIL import Image

def get_precise_color(page, span):
    """
    Try to get the precise color of a span by checking both text trace and drawings.
    PyMuPDF's get_text("dict") sometimes returns 0 for color in Type 3 fonts.
    """
    try:
        # 1. Try texttrace (usually for regular fonts)
        traces = page.get_texttrace()
        bbox = span["bbox"]
        for trace in traces:
            t_bbox = trace["bbox"]
            if abs(t_bbox[0] - bbox[0]) < 1 and abs(t_bbox[1] - bbox[1]) < 1:
                color = trace["color"]
                if isinstance(color, (list, tuple)):
                    if len(color) == 3:
                        return int(color[0] * 255), int(color[1] * 255), int(color[2] * 255)
                    elif len(color) == 1: # Gray
                        return int(color[0] * 255), int(color[0] * 255), int(color[0] * 255)
        
        # 2. Try drawings (Type 3 characters are often drawn as vector shapes)
        drawings = page.get_drawings()
        # Find drawings that fall within the span's bbox
        for dw in drawings:
            d_rect = dw["rect"]
            # Check if the drawing rect is inside or significantly overlaps the span bbox
            if (d_rect[0] >= bbox[0] - 2 and d_rect[1] >= bbox[1] - 2 and 
                d_rect[2] <= bbox[2] + 2 and d_rect[3] <= bbox[3] + 2):
                if dw.get("fill"):
                    color = dw["fill"]
                    return int(color[0] * 255), int(color[1] * 255), int(color[2] * 255)
                elif dw.get("color"):
                    color = dw["color"]
                    return int(color[0] * 255), int(color[1] * 255), int(color[2] * 255)
        return None
    except Exception:
        return None

def get_background_brightness(img, bbox, page_width, page_height):
    """
    Calculate the average brightness of the background around the text box.
    """
    try:
        width, height = img.size
        # Sample points around and inside the bbox
        x0 = int(bbox[0] * width / page_width)
        y0 = int(bbox[1] * height / page_height)
        x1 = int(bbox[2] * width / page_width)
        y1 = int(bbox[3] * height / page_height)
        
        # Coordinates for sampling
        samples = [
            ((x0 + x1) // 2, (y0 + y1) // 2), # Center
            (max(0, x0-1), max(0, y0-1)),     # Top-left slightly outside
            (min(width-1, x1+1), min(height-1, y1+1)), # Bottom-right slightly outside
            (max(0, x0-1), min(height-1, y1+1)),
            (min(width-1, x1+1), max(0, y0-1))
        ]
        
        brightness_sum = 0
        count = 0
        for sx, sy in samples:
            pixel = img.getpixel((sx, sy))
            r, g, b = pixel[:3]
            brightness_sum += (0.299 * r + 0.587 * g + 0.114 * b)
            count += 1
            
        return brightness_sum / count
    except Exception:
        return 255

def get_text_color_from_image(img, bbox, page_width, page_height):
    """
    Estimate text color by looking at the original image in the bbox.
    Useful for Type 3 fonts where PDF color reporting is unreliable.
    """
    try:
        width, height = img.size
        # Use a very tight crop to focus on the characters
        x0 = int(bbox[0] * width / page_width)
        y0 = int(bbox[1] * height / page_height)
        x1 = int(bbox[2] * width / page_width)
        y1 = int(bbox[3] * height / page_height)
        
        if x1 <= x0 or y1 <= y0:
            return None
            
        crop = img.crop((x0, y0, x1, y1))
        # Reduce colors to find dominant ones
        # Increase color count to better distinguish text from background
        crop = crop.convert("P", palette=Image.ADAPTIVE, colors=16).convert("RGB")
        colors = crop.getcolors()
        if not colors:
            return None
            
        # Sort by frequency
        colors.sort(key=lambda x: x[0], reverse=True)
        
        # The background is likely the most frequent color
        bg_color = colors[0][1]
        bg_brightness = (0.299 * bg_color[0] + 0.587 * bg_color[1] + 0.114 * bg_color[2])
        
        # Look for the most frequent color that is significantly different from the background
        # AND has a high contrast with the background
        best_color = None
        max_dist = 0
        
        for count, color in colors[1:]:
            # RGB distance
            dist = sum((a - b) ** 2 for a, b in zip(color, bg_color)) ** 0.5
            
            # If the background is dark (like on Page 1), we strongly prefer lighter colors
            if bg_brightness < 100:
                color_brightness = (0.299 * color[0] + 0.587 * color[1] + 0.114 * color[2])
                if color_brightness > 150 and dist > max_dist:
                    max_dist = dist
                    best_color = color
            elif dist > 80 and dist > max_dist: # Light background, look for dark text
                max_dist = dist
                best_color = color
                
        return best_color
    except Exception:
        return None

def clean_font_name(font_name):
    """
    Cleans PDF font names (e.g., 'ABCDEF+PingFangSC-Regular' -> 'PingFangSC-Regular')
    """
    if "+" in font_name:
        return font_name.split("+")[-1]
    return font_name

def is_icon_font(font_name):
    """
    Check if a font name belongs to a known icon font family.
    """
    icon_fonts = ["MaterialIcons", "FontAwesome", "BootstrapIcons", "RemixIcon", "Ionicons", "TablerIcons"]
    return any(name in font_name for name in icon_fonts)

def pdf_to_ppt(pdf_path, ppt_path):
    """
    Converts a PDF file to a PPTX file with EDITABLE text.
    It extracts background (images/graphics) and text separately.
    """
    if not os.path.exists(pdf_path):
        print(f"Error: PDF file '{pdf_path}' not found.")
        return

    # Open the PDF
    pdf_doc = fitz.open(pdf_path)
    
    # Create a PPT presentation
    prs = Presentation()
    
    # PDF size is usually 960x540 points (at 72 dpi) for 1280x720 pixels
    # 960 points = 13.333 inches
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    print(f"Converting {pdf_path} to EDITABLE {ppt_path}...")

    for page_num in range(len(pdf_doc)):
        print(f"Processing page {page_num + 1}...")
        page = pdf_doc.load_page(page_num)
        
        # 1. Get detailed text information
        text_dict = page.get_text("dict")
        
        # 2. Capture original image (for precise color extraction)
        pix_orig = page.get_pixmap(matrix=fitz.Matrix(3, 3))
        bg_img_original = Image.open(io.BytesIO(pix_orig.tobytes("png")))

        # 3. Get background image
        # Check if we have a pre-captured clean background from html_to_pdf
        pdf_dir = os.path.dirname(pdf_path)
        pre_captured_bg = os.path.join(pdf_dir, "backgrounds", f"bg_{page_num}.png")
        
        bg_img_path = f"temp_bg_{page_num}.png"
        
        if os.path.exists(pre_captured_bg):
            print(f"  - Using pre-captured clean background: {pre_captured_bg}")
            # Use the pre-captured background directly
            bg_img = Image.open(pre_captured_bg)
            bg_img.save(bg_img_path)
        else:
            print("  - No pre-captured background, falling back to redaction logic...")
            # Fallback to the original redaction logic
            temp_doc = fitz.open()
            temp_doc.insert_pdf(pdf_doc, from_page=page_num, to_page=page_num)
            temp_page = temp_doc[0]
            
            for block in text_dict["blocks"]:
                if block["type"] == 0:  # text block
                    for line in block["lines"]:
                        for span in line["spans"]:
                            rect = fitz.Rect(span["bbox"])
                            rect.x0 -= 1; rect.y0 -= 1; rect.x1 += 1; rect.y1 += 1
                            temp_page.add_redact_annot(rect, fill=None)
                elif block["type"] == 1: # image block
                    rect = fitz.Rect(block["bbox"])
                    temp_page.add_redact_annot(rect, fill=None)
            
            temp_page.apply_redactions(images=fitz.PDF_REDACT_IMAGE_REMOVE) 
            pix = temp_page.get_pixmap(matrix=fitz.Matrix(3, 3))
            img_data = pix.tobytes("png")
            bg_img = Image.open(io.BytesIO(img_data))
            bg_img.save(bg_img_path)
            temp_doc.close()

        # 4. Add a blank slide
        slide_layout = prs.slide_layouts[6]
        slide = prs.slides.add_slide(slide_layout)
        
        # 5. Add the background image
        slide.shapes.add_picture(bg_img_path, 0, 0, width=prs.slide_width, height=prs.slide_height)
        
        # Collect icon spans for rendering
        icon_spans = []
        for block in text_dict["blocks"]:
            if block["type"] == 0:
                for line in block["lines"]:
                    line_icons = []
                    for span in line["spans"]:
                        if is_icon_font(span["font"]):
                            if line_icons and abs(span["bbox"][0] - line_icons[-1]["bbox"][2]) < 2:
                                prev = line_icons[-1]
                                prev["text"] += span["text"]
                                prev["bbox"] = (
                                    min(prev["bbox"][0], span["bbox"][0]),
                                    min(prev["bbox"][1], span["bbox"][1]),
                                    max(prev["bbox"][2], span["bbox"][2]),
                                    max(prev["bbox"][3], span["bbox"][3])
                                )
                            else:
                                line_icons.append(span.copy())
                    icon_spans.extend(line_icons)

        # 5.5 Add editable images
        # Collect all text bboxes to detect images that might be shadows
        text_bboxes = []
        for block in text_dict["blocks"]:
            if block["type"] == 0:
                text_bboxes.append(block["bbox"])

        for block in text_dict["blocks"]:
            if block["type"] == 1: # image block
                bbox = block["bbox"]
                img_bytes = block["image"]
                
                # SKIP images that cover the entire slide (they are already in the background)
                if (bbox[2] - bbox[0]) > prs.slide_width.pt * 0.95 and (bbox[3] - bbox[1]) > prs.slide_height.pt * 0.95:
                    print(f"  - Skipping full-slide image at {bbox} (likely background)")
                    continue

                # NEW: Skip images that are likely shadows or rendering artifacts
                # Heuristic: if an image is small and overlaps significantly with a text block, 
                # or is very close to it, it's likely a text-shadow bitmap or artifact.
                is_artifact = False
                for t_bbox in text_bboxes:
                    # Check for significant overlap or very close proximity
                    # Shadows are often slightly offset from the text
                    overlap_x = max(0, min(bbox[2], t_bbox[2]) - max(bbox[0], t_bbox[0]))
                    overlap_y = max(0, min(bbox[3], t_bbox[3]) - max(bbox[1], t_bbox[1]))
                    
                    if overlap_x > 0 and overlap_y > 0:
                        overlap_area = overlap_x * overlap_y
                        img_area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
                        txt_area = (t_bbox[2] - t_bbox[0]) * (t_bbox[3] - t_bbox[1])
                        
                        # If image is almost entirely covered by or covers the text area, skip it
                        if overlap_area / img_area > 0.5 or overlap_area / txt_area > 0.5:
                            is_artifact = True
                            break
                    
                    # Also skip if image is extremely small and very close to text
                    dist_x = max(0, max(bbox[0], t_bbox[0]) - min(bbox[2], t_bbox[2]))
                    dist_y = max(0, max(bbox[1], t_bbox[1]) - min(bbox[3], t_bbox[3]))
                    if dist_x < 5 and dist_y < 5:
                        img_area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
                        if img_area < 2000: # Small artifact
                            is_artifact = True
                            break
                
                if is_artifact:
                    print(f"  - Skipping suspected shadow/artifact image at {bbox}")
                    continue

                # Use BytesIO to avoid extra temp files
                image_stream = io.BytesIO(img_bytes)
                try:
                    # PyMuPDF uses points, PPTX uses Pt (which are the same: 1/72 inch)
                    # Coordinates and sizes match directly
                    slide.shapes.add_picture(
                        image_stream, 
                        Pt(bbox[0]), 
                        Pt(bbox[1]), 
                        Pt(bbox[2] - bbox[0]), 
                        Pt(bbox[3] - bbox[1])
                    )
                    print(f"  - Successfully added editable image at {bbox}")
                except Exception as e:
                    print(f"Warning: Failed to add image to slide: {e}")
        
        # 5.6 Add icons as images (for perfect styling)
        for span in icon_spans:
            bbox = span["bbox"]
            rect = fitz.Rect(bbox)
            
            # If the rect is too small, skip it
            if rect.width < 1 or rect.height < 1:
                print(f"  - Skipping tiny icon span: '{span['text']}' at {bbox}")
                continue
            
            # Render the icon from the ORIGINAL page at high resolution
            # Expand slightly to capture full glyph if needed
            render_rect = rect + (-2, -2, 2, 2)
            icon_pix = page.get_pixmap(matrix=fitz.Matrix(6, 6), clip=render_rect, alpha=True)
            icon_img_bytes = icon_pix.tobytes("png")
            
            image_stream = io.BytesIO(icon_img_bytes)
            try:
                slide.shapes.add_picture(
                    image_stream, 
                    Pt(render_rect.x0), 
                    Pt(render_rect.y0), 
                    Pt(render_rect.width), 
                    Pt(render_rect.height)
                )
                print(f"  - Successfully added icon as image: '{span['text'][:10]}' at {bbox}")
            except Exception as e:
                print(f"Warning: Failed to add icon image: {e}")
        
        # Clean up temp background image
        if os.path.exists(bg_img_path):
            os.remove(bg_img_path)
        
        # 6. Add editable text boxes on top
        for block in text_dict["blocks"]:
            if block["type"] == 0:  # text block
                for line in block["lines"]:
                    # Merge adjacent spans in a line that have the same font properties
                    merged_spans = []
                    if not line["spans"]:
                        continue
                        
                    current_merged = None
                    for span in line["spans"]:
                        span_font = clean_font_name(span["font"])
                        # Skip icon font spans from being added as editable text
                        if is_icon_font(span_font):
                            if current_merged:
                                merged_spans.append(current_merged)
                                current_merged = None
                            continue
                            
                        if current_merged is None:
                            current_merged = span.copy()
                            current_merged["font"] = span_font # Use cleaned font
                        else:
                            prev_bbox = current_merged["bbox"]
                            curr_bbox = span["bbox"]
                            gap = curr_bbox[0] - prev_bbox[2]
                            
                            # Merge if same font, size, color and close horizontally
                            if (span_font == current_merged["font"] and 
                                abs(span["size"] - current_merged["size"]) < 0.1 and 
                                span["color"] == current_merged["color"] and 
                                abs(gap) < 8): # Slightly larger gap allowance for merging
                                
                                current_merged["text"] += span["text"]
                                current_merged["bbox"] = (
                                    min(prev_bbox[0], curr_bbox[0]),
                                    min(prev_bbox[1], curr_bbox[1]),
                                    max(prev_bbox[2], curr_bbox[2]),
                                    max(prev_bbox[3], curr_bbox[3])
                                )
                            else:
                                merged_spans.append(current_merged)
                                current_merged = span.copy()
                                current_merged["font"] = span_font # Use cleaned font
                    if current_merged:
                        merged_spans.append(current_merged)

                    # Now process the merged spans
                    for span in merged_spans:
                        bbox = span["bbox"]
                        x0, y0, x1, y1 = bbox
                        
                        tx_box = slide.shapes.add_textbox(Pt(x0), Pt(y0), Pt(x1-x0), Pt(y1-y0))
                        tf = tx_box.text_frame
                        tf.word_wrap = False
                        tf.margin_top = tf.margin_bottom = tf.margin_left = tf.margin_right = 0
                        
                        p = tf.paragraphs[0]
                        run = p.add_run()
                        run.text = span["text"]
                        run.font.size = Pt(span["size"])
                        
                        # Color logic
                        color_int = span["color"]
                        r = (color_int >> 16) & 0xFF
                        g = (color_int >> 8) & 0xFF
                        b = color_int & 0xFF
                        
                        # If color is black/0, it might be a Type 3 font color reporting issue
                        if color_int == 0:
                            # 1. Fallback to brightness check FIRST for a more stable decision
                            # Use ORIGINAL image for accurate background brightness
                            brightness = get_background_brightness(bg_img_original, bbox, page.rect.width, page.rect.height)
                            
                            # Page 1 heuristic: if background is dark, it MUST be white text
                            if brightness < 150:
                                r = g = b = 255
                            else:
                                # 2. Try to get color from image (Original page) for non-white/black colors
                                img_color = get_text_color_from_image(bg_img_original, bbox, page.rect.width, page.rect.height)
                                if img_color:
                                    r, g, b = img_color
                                else:
                                    r = g = b = 0   # Black for light background
                        
                        run.font.color.rgb = RGBColor(r, g, b)
                        
                        # IMPORTANT: Ensure text box has NO fill (truly transparent)
                        tx_box.fill.background()
                        
                        # Styles and Fonts
                        flags = span["flags"]
                        run.font.bold = bool(flags & 2**4)
                        run.font.italic = bool(flags & 2**0)
                        
                        font_name = span["font"].split("+")[-1] if "+" in span["font"] else span["font"]
                        if "NotoSansSC" in font_name or "Unnamed" in font_name or "T3" in font_name:
                            run.font.name = "Noto Sans SC"
                        elif "Arial" in font_name:
                            run.font.name = "Arial"
                        elif "MicrosoftYaHei" in font_name or "微软雅黑" in font_name:
                            run.font.name = "Microsoft YaHei"
                        elif "SimSun" in font_name or "宋体" in font_name:
                            run.font.name = "SimSun"
                        else:
                            run.font.name = font_name.split("-")[0].replace("MT", "").strip()
                        
                        tf.vertical_anchor = 1


    # Save the PPT
    prs.save(ppt_path)
    pdf_doc.close()
    print(f"Successfully created {ppt_path}")

if __name__ == "__main__":
    INPUT_PDF = 'output.pdf'
    OUTPUT_PPT = 'output.pptx'
    
    pdf_to_ppt(INPUT_PDF, OUTPUT_PPT)
