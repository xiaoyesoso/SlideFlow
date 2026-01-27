import os
import re
import asyncio
from playwright.async_api import async_playwright
import fitz  # PyMuPDF

async def convert_html_to_pdf(html_dir, output_pdf):
    """
    Converts all HTML files in a directory to a single PDF file by taking screenshots.
    This ensures the PDF looks exactly like the browser rendering and avoids offset issues.
    """
    if not os.path.exists(html_dir):
        print(f"Error: Directory '{html_dir}' does not exist.")
        return

    # Get all html files
    files = [f for f in os.listdir(html_dir) if f.endswith('.html')]
    
    if not files:
        print(f"No HTML files found in '{html_dir}'.")
        return

    # Sort files numerically based on the first number found in the filename
    def get_num(filename):
        match = re.search(r'(\d+)', filename)
        return int(match.group(1)) if match else float('inf')
    
    files.sort(key=get_num)
    
    print(f"Found {len(files)} HTML files. Sorting: {files}")

    pdf_doc = fitz.open()

    async with async_playwright() as p:
        print("Launching browser...")
        browser = await p.chromium.launch()
        # Use device_scale_factor=2 for high-quality screenshots
        context = await browser.new_context(
            viewport={"width": 1280, "height": 720},
            device_scale_factor=2
        )
        page = await context.new_page()
        # Emulate screen media to ensure PDF looks like browser rendering
        await page.emulate_media(media="screen")
        
        for i, file in enumerate(files):
            file_path = os.path.abspath(os.path.join(html_dir, file))
            print(f"Processing {file}...")
            
            # Navigate to the file
            try:
                await page.goto(f"file://{file_path}", wait_until="load", timeout=60000)
                # Wait for fonts to be ready
                await page.evaluate("document.fonts.ready")
            except Exception as e:
                print(f"Warning: Page load timed out for {file}, proceeding anyway: {e}")
            
            # Wait a bit for images
            await page.wait_for_timeout(1000)

            # --- Generate PDF (Normal view) ---
            # Add styles to fix layout and ensure selectable text
            await page.add_style_tag(content="""
                @page {
                    margin: 0 !important;
                    size: 1280px 720px !important;
                }
                body {
                    margin: 0 !important;
                    padding: 0 !important;
                    width: 1280px !important;
                    height: 720px !important;
                    overflow: hidden !important;
                }
                .slide, .ppt-slide {
                    position: fixed !important;
                    top: 0 !important;
                    left: 0 !important;
                    width: 1280px !important;
                    height: 720px !important;
                    margin: 0 !important;
                    padding: 0 !important;
                    box-sizing: border-box !important;
                    overflow: hidden !important;
                }
                * {
                    -webkit-print-color-adjust: exact !important;
                    print-color-adjust: exact !important;
                }
            """)
            
            # Wait a bit for any late-loading fonts or images
            await page.wait_for_timeout(1500)
            
            # Ensure viewport is correct before generating PDF
            await page.set_viewport_size({"width": 1280, "height": 720})
            
            # Generate PDF bytes instead of screenshot to preserve text
            pdf_page_bytes = await page.pdf(
                width="1280px",
                height="720px",
                scale=1.0,
                print_background=True,
                prefer_css_page_size=True,
                margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"}
            )
            
            # Add to main PDF
            temp_page = fitz.open("pdf", pdf_page_bytes)
            pdf_doc.insert_pdf(temp_page)
            temp_page.close()

        await browser.close()

    # Save final PDF
    print(f"Saving final PDF to {output_pdf}...")
    pdf_doc.save(output_pdf)
    pdf_doc.close()
    print("Done!")
    return True

async def save_htmls_to_pdf(html_contents: list, output_pdf: str):
    """
    Converts a list of HTML strings to a single PDF file.
    """
    pdf_doc = fitz.open()

    async with async_playwright() as p:
        print("Launching browser...")
        browser = await p.chromium.launch()
        context = await browser.new_context(
            viewport={"width": 1280, "height": 720},
            device_scale_factor=2
        )
        page = await context.new_page()
        await page.emulate_media(media="screen")
        
        for i, html in enumerate(html_contents):
            print(f"Processing slide {i+1}/{len(html_contents)}...")
            
            try:
                # Use a shorter timeout and 'load' instead of 'networkidle' for better stability
                await page.set_content(html, wait_until="load", timeout=15000)
                # Wait for fonts to be ready
                await page.evaluate("document.fonts.ready")
            except Exception as e:
                print(f"Warning: set_content timed out or failed for slide {i+1}, continuing anyway: {e}")
            
            # Wait a bit for images
            await page.wait_for_timeout(1000)

            # --- Generate PDF ---
            # Add styles to fix layout
            await page.add_style_tag(content="""
                @page {
                    margin: 0 !important;
                    size: 1280px 720px !important;
                }
                body {
                    margin: 0 !important;
                    padding: 0 !important;
                    width: 1280px !important;
                    height: 720px !important;
                    overflow: hidden !important;
                }
                .slide, .ppt-slide {
                    position: fixed !important;
                    top: 0 !important;
                    left: 0 !important;
                    width: 1280px !important;
                    height: 720px !important;
                    margin: 0 !important;
                    padding: 0 !important;
                    box-sizing: border-box !important;
                    overflow: hidden !important;
                }
            """)
            
            await page.wait_for_timeout(1500)
            await page.set_viewport_size({"width": 1280, "height": 720})
            
            pdf_page_bytes = await page.pdf(
                width="1280px",
                height="720px",
                scale=1.0,
                print_background=True,
                prefer_css_page_size=True,
                margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"}
            )
            
            temp_page = fitz.open("pdf", pdf_page_bytes)
            pdf_doc.insert_pdf(temp_page)
            temp_page.close()

        await browser.close()

    # Save final PDF
    print(f"Saving final PDF to {output_pdf}...")
    pdf_dir = os.path.dirname(output_pdf)
    if pdf_dir:
        os.makedirs(pdf_dir, exist_ok=True)
    pdf_doc.save(output_pdf)
    pdf_doc.close()
    print("Done!")
    return True

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 2:
        asyncio.run(convert_html_to_pdf(sys.argv[1], sys.argv[2]))
    else:
        HTML_FOLDER = 'html'
        OUTPUT_FILE = 'output.pdf'
        asyncio.run(convert_html_to_pdf(HTML_FOLDER, OUTPUT_FILE))
