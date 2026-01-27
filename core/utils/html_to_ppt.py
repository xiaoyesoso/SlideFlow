import os
import asyncio
import json
from playwright.async_api import async_playwright
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from PIL import Image
import io

async def extract_dom_elements(page):
    """
    Extracts text, images, and icons from the page with precise coordinates and styles.
    """
    script = r"""
    async () => {
        const elements = [];
        
        // Wait for fonts to be loaded
        await document.fonts.ready;
        
        // Helper to check if element is visible
        const isVisible = (el) => {
            const style = window.getComputedStyle(el);
            return style.display !== 'none' && style.visibility !== 'hidden' && style.opacity !== '0';
        };

        // 1. Extract Text
        const allElements = document.querySelectorAll('body *:not(script):not(style)');
        allElements.forEach(el => {
            if (!isVisible(el)) return;
            // Skip material icons in text extraction, they are handled separately
            if (el.classList.contains('material-icons') || 
                el.classList.contains('material-symbols-outlined') ||
                el.getAttribute('family') === 'Material Icons') return;
            if (el.tagName === 'IMG') return;

            const childNodes = Array.from(el.childNodes);
            const hasDirectText = childNodes.some(node => node.nodeType === Node.TEXT_NODE && node.textContent.trim().length > 0);
            
            if (hasDirectText) {
                const style = window.getComputedStyle(el);
                if (style.color === 'rgba(0, 0, 0, 0)' || style.color === 'transparent') return;

                const colorMatch = style.color.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
                const rgb = colorMatch ? [parseInt(colorMatch[1]), parseInt(colorMatch[2]), parseInt(colorMatch[3])] : [0, 0, 0];

                childNodes.forEach(node => {
                    if (node.nodeType === Node.TEXT_NODE && node.textContent.trim().length > 0) {
                        const text = node.textContent;
                        const range = document.createRange();
                        
                        let lineStart = 0;
                        let lastRect = null;
                        
                        for (let i = 0; i <= text.length; i++) {
                            range.setStart(node, lineStart);
                            range.setEnd(node, i);
                            const rects = range.getClientRects();
                            
                            if (rects.length > 1) {
                                const lineText = text.slice(lineStart, i - 1).trim();
                                if (lineText) {
                                    const r = lastRect || rects[0];
                                    elements.push({
                                        type: 'text',
                                        text: lineText,
                                        x: r.left,
                                        y: r.top,
                                        width: r.width,
                                        height: r.height,
                                        fontSize: parseFloat(style.fontSize),
                                        fontWeight: style.fontWeight,
                                        fontFamily: style.fontFamily,
                                        color: rgb,
                                        textAlign: style.textAlign
                                    });
                                }
                                lineStart = i - 1;
                            }
                            if (rects.length > 0) {
                                lastRect = rects[rects.length - 1];
                            }
                        }
                        
                        const lastLineText = text.slice(lineStart).trim();
                        if (lastLineText) {
                            range.setStart(node, lineStart);
                            range.setEnd(node, text.length);
                            const lastRects = range.getClientRects();
                            if (lastRects.length > 0) {
                                const r = lastRects[0];
                                elements.push({
                                    type: 'text',
                                    text: lastLineText,
                                    x: r.left,
                                    y: r.top,
                                    width: r.width,
                                    height: r.height,
                                    fontSize: parseFloat(style.fontSize),
                                    fontWeight: style.fontWeight,
                                    fontFamily: style.fontFamily,
                                    color: rgb,
                                    textAlign: style.textAlign
                                });
                            }
                        }
                    }
                });
            }
        });

        // 2. Extract Images
        document.querySelectorAll('img').forEach(img => {
            if (!isVisible(img)) return;
            const rect = img.getBoundingClientRect();
            elements.push({
                type: 'image',
                src: img.src,
                x: rect.left,
                y: rect.top,
                width: rect.width,
                height: rect.height
            });
        });

        // 3. Extract Icons (Material Icons)
        document.querySelectorAll('.material-icons, [class^="material-icons"], .material-symbols-outlined').forEach(icon => {
            if (!isVisible(icon)) return;
            const rect = icon.getBoundingClientRect();
            const style = window.getComputedStyle(icon);
            const colorMatch = style.color.match(/rgb\((\d+),\s*(\d+),\s*(\d+)\)/);
            const color = colorMatch ? [parseInt(colorMatch[1]), parseInt(colorMatch[2]), parseInt(colorMatch[3])] : [0, 0, 0];

            elements.push({
                type: 'icon',
                text: icon.textContent,
                x: rect.left,
                y: rect.top,
                width: rect.width,
                height: rect.height,
                fontSize: parseFloat(style.fontSize),
                color: color
            });
        });

        return elements;
    }
    """
    return await page.evaluate(script)

# Font Mapping Table: Web Font -> [Windows Font, macOS Font, Fallback]
FONT_MAPPING = {
    "Noto Sans SC": ["微软雅黑", "PingFang SC", "SimSun"],
    "Noto Serif SC": ["方正小标宋简体", "Songti SC", "SimSun"],
    "Poppins": ["Impact", "Arial Black", "Arial Black"],
    "Inter": ["Segoe UI Semibold", "PingFang SC Semibold", "Arial Bold"],
    "Roboto": ["Arial", "Helvetica", "sans-serif"],
    "sans-serif": ["微软雅黑", "PingFang SC", "Arial"],
    "serif": ["宋体", "Songti SC", "Times New Roman"],
    "ui-sans-serif": ["微软雅黑", "PingFang SC", "Arial"],
    "system-ui": ["微软雅黑", "PingFang SC", "Arial"],
    "Material Icons": ["Arial", "Arial", "Arial"], # Icons are images anyway
}

def get_system_font(font_family):
    """
    Maps a web font family string to the best available system font.
    """
    # Clean the input: "Noto Sans SC", sans-serif -> Noto Sans SC
    primary_font = font_family.split(',')[0].strip('"').strip("'")
    
    if primary_font in FONT_MAPPING:
        # For now, we'll try to guess based on platform or just return the most common one
        # Ideally we'd use a platform-specific check here, but returning the primary system font
        # for that family is a good start.
        # On macOS (this env), we'll prefer the second item if available.
        return FONT_MAPPING[primary_font][1] # macOS preference
    
    return primary_font

async def html_to_ppt(html_dir, ppt_path):
    """
    Converts HTML files to a PPTX by directly extracting DOM information.
    """
    if not os.path.exists(html_dir):
        print(f"Error: Directory '{html_dir}' does not exist.")
        return False

    files = [f for f in os.listdir(html_dir) if f.endswith('.html')]
    def get_num(filename):
        import re
        match = re.search(r'(\d+)', filename)
        return int(match.group(1)) if match else float('inf')
    files.sort(key=get_num)

    prs = Presentation()
    # 1280x720 pixels @ 96dpi -> 13.333x7.5 inches
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    async with async_playwright() as p:
        browser = await p.chromium.launch()
        # Use high device_scale_factor for sharper captures
        context = await browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=2)
        page = await context.new_page()

        for i, file in enumerate(files):
            file_path = os.path.abspath(os.path.join(html_dir, file))
            print(f"Converting {file} to PPT slide...")
            
            await page.goto(f"file://{file_path}", wait_until="load")
            # Wait for fonts and network to be idle
            await page.evaluate("document.fonts.ready")
            await page.wait_for_timeout(500) # Extra buffer for animations or late loads
            
            # 1. Capture Clean Background
            # We hide ONLY text and icons, keeping images and all container styles (borders, gradients, blur)
            hide_style = await page.add_style_tag(content="""
                * { 
                    color: transparent !important; 
                    text-shadow: none !important;
                    -webkit-text-stroke: 0 !important;
                }
                .material-icons, [class^="material-icons"], .material-symbols-outlined { 
                    opacity: 0 !important; 
                }
            """)
            bg_path = f"temp_bg_{i}.png"
            await page.screenshot(path=bg_path)
            
            # 2. Restore visibility and extract elements
            await hide_style.evaluate("el => el.remove()")
            # Wait a bit for visibility to restore
            await page.wait_for_timeout(100)
            elements = await extract_dom_elements(page)
            
            # 3. Build Slide
            slide = prs.slides.add_slide(prs.slide_layouts[6])
            
            # Add Background
            slide.shapes.add_picture(bg_path, 0, 0, width=prs.slide_width, height=prs.slide_height)
            os.remove(bg_path)

            # Add Elements
            for el in elements:
                # Convert pixels to Points (1px = 0.75pt at 96dpi)
                x, y = el['x'] * 0.75, el['y'] * 0.75
                w, h = el['width'] * 0.75, el['height'] * 0.75
                
                if el['type'] == 'text':
                    if not el['text'].strip(): continue
                    
                    tx_box = slide.shapes.add_textbox(Pt(x), Pt(y), Pt(w), Pt(h))
                    tf = tx_box.text_frame
                    tf.word_wrap = False
                    # Remove all margins and padding to match HTML precise positioning
                    tf.margin_top = tf.margin_bottom = tf.margin_left = tf.margin_right = 0
                    
                    p = tf.paragraphs[0]
                    # Apply text alignment
                    if el['textAlign'] == 'center':
                        p.alignment = PP_ALIGN.CENTER
                    elif el['textAlign'] == 'right':
                        p.alignment = PP_ALIGN.RIGHT
                    else:
                        p.alignment = PP_ALIGN.LEFT
                        
                    run = p.add_run()
                    run.text = el['text'].strip()
                    run.font.size = Pt(el['fontSize'] * 0.75)
                    run.font.color.rgb = RGBColor(*el['color'])
                    run.font.name = get_system_font(el['fontFamily'])
                    
                    if el['fontWeight'] == 'bold' or (el['fontWeight'].isdigit() and int(el['fontWeight']) >= 600):
                        run.font.bold = True
                    elif el['fontWeight'].isdigit() and int(el['fontWeight']) >= 600:
                        run.font.bold = True
                
                elif el['type'] == 'image':
                    continue
                
                elif el['type'] == 'icon':
                    # Capture icon with high-res
                    icon_rect = {"x": el['x'], "y": el['y'], "width": el['width'], "height": el['height']}
                    if icon_rect['width'] <= 1 or icon_rect['height'] <= 1: continue
                    
                    icon_path = f"temp_icon_{i}_{elements.index(el)}.png"
                    try:
                        # Ensure icon is visible before screenshot (redundant but safe)
                        await page.screenshot(path=icon_path, clip=icon_rect)
                        slide.shapes.add_picture(icon_path, Pt(x), Pt(y), Pt(w), Pt(h))
                        if os.path.exists(icon_path):
                            os.remove(icon_path)
                    except Exception as e:
                        print(f"Warning: Failed to capture icon at {icon_rect}: {e}")
                        if os.path.exists(icon_path):
                            os.remove(icon_path)

        await browser.close()

    prs.save(ppt_path)
    print(f"Successfully saved PPT to {ppt_path}")
    return True

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2:
        asyncio.run(html_to_ppt(sys.argv[1], sys.argv[2]))
