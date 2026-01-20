import os
import asyncio
from playwright.async_api import async_playwright

async def convert_single_html_to_pdf(html_path, output_pdf):
    if not os.path.exists(html_path):
        print(f"Error: File '{html_path}' does not exist.")
        return

    async with async_playwright() as p:
        print("Launching browser...")
        browser = await p.chromium.launch()
        context = await browser.new_context(
            viewport={"width": 1280, "height": 720},
            device_scale_factor=1
        )
        page = await context.new_page()
        await page.emulate_media(media="screen")
        
        file_path = os.path.abspath(html_path)
        print(f"Processing {file_path}...")
        
        # Navigate to the file
        await page.goto(f"file://{file_path}", wait_until="networkidle")
        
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
            .ppt-slide, .slide {
                position: fixed !important;
                top: 0 !important;
                left: 0 !important;
                width: 1280px !important;
                height: 720px !important;
                margin: 0 !important;
                padding: 0 !important;
                box-sizing: border-box !important;
            }
            * {
                -webkit-print-color-adjust: exact !important;
                print-color-adjust: exact !important;
            }
        """)
        
        # Wait for Tailwind and fonts to load
        print("Waiting for assets to load...")
        await page.wait_for_timeout(3000)
        
        # Generate PDF
        await page.pdf(
            path=output_pdf,
            width="1280px",
            height="720px",
            print_background=True,
            prefer_css_page_size=True,
            margin={"top": "0px", "right": "0px", "bottom": "0px", "left": "0px"}
        )
        
        print(f"Success: PDF saved to {output_pdf}")
        await browser.close()

if __name__ == "__main__":
    html_input = "/Users/souljoy/Documents/trae_projects/html2ppt/output/test_chinese_cover.html"
    pdf_output = "/Users/souljoy/Documents/trae_projects/html2ppt/output/test_chinese_cover.pdf"
    asyncio.run(convert_single_html_to_pdf(html_input, pdf_output))
