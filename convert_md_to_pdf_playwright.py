import os
import asyncio
import argparse
import sys
import markdown
from playwright.async_api import async_playwright

# GitHub Markdown CSS (simplified for embedding)
CSS = """
<style>
body {
    box-sizing: border-box;
    min-width: 200px;
    max-width: 980px;
    margin: 0 auto;
    padding: 45px;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif, "Apple Color Emoji", "Segoe UI Emoji";
    font-size: 16px;
    line-height: 1.5;
    word-wrap: break-word;
    color: #24292e;
}
h1, h2, h3, h4, h5, h6 {
    margin-top: 24px;
    margin-bottom: 16px;
    font-weight: 600;
    line-height: 1.25;
}
h1 { font-size: 2em; border-bottom: 1px solid #eaecef; padding-bottom: 0.3em; }
h2 { font-size: 1.5em; border-bottom: 1px solid #eaecef; padding-bottom: 0.3em; }
h3 { font-size: 1.25em; }
h4 { font-size: 1em; }
h5 { font-size: 0.875em; }
h6 { font-size: 0.85em; color: #6a737d; }
p { margin-top: 0; margin-bottom: 16px; }
blockquote {
    padding: 0 1em;
    color: #6a737d;
    border-left: 0.25em solid #dfe2e5;
    margin: 0 0 16px 0;
}
ul, ol { padding-left: 2em; margin-top: 0; margin-bottom: 16px; }
code {
    padding: 0.2em 0.4em;
    margin: 0;
    font-size: 85%;
    background-color: #f6f8fa;
    border-radius: 6px;
    font-family: SFMono-Regular, Consolas, "Liberation Mono", Menlo, monospace;
}
pre {
    padding: 16px;
    overflow: auto;
    font-size: 85%;
    line-height: 1.45;
    background-color: #f6f8fa;
    border-radius: 6px;
    margin-bottom: 16px;
}
pre code {
    display: inline;
    padding: 0;
    margin: 0;
    overflow: visible;
    line-height: inherit;
    word-wrap: normal;
    background-color: transparent;
    border: 0;
}
table {
    display: block;
    width: 100%;
    overflow: auto;
    margin-top: 0;
    margin-bottom: 16px;
    border-spacing: 0;
    border-collapse: collapse;
}
table tr {
    background-color: #fff;
    border-top: 1px solid #c6cbd1;
}
table tr:nth-child(2n) {
    background-color: #f6f8fa;
}
table th, table td {
    padding: 6px 13px;
    border: 1px solid #dfe2e5;
}
table th {
    font-weight: 600;
}
img {
    max-width: 100%;
    box-sizing: content-box;
    background-color: #fff;
}
hr {
    height: 0.25em;
    padding: 0;
    margin: 24px 0;
    background-color: #e1e4e8;
    border: 0;
}
</style>
"""

async def convert_md_to_pdf(playwright, input_file, output_file):
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            text = f.read()
        
        # Convert MD to HTML
        html_content = markdown.markdown(
            text, 
            extensions=['tables', 'fenced_code', 'codehilite', 'toc', 'sane_lists']
        )
        
        # Wrap in full HTML
        full_html = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <meta charset="utf-8">
            <title>Document</title>
            {CSS}
        </head>
        <body>
            {html_content}
        </body>
        </html>
        """
        
        # Save temp HTML in the same directory to resolve relative images
        temp_html_path = input_file + ".temp.html"
        with open(temp_html_path, 'w', encoding='utf-8') as f:
            f.write(full_html)
            
        # Convert to PDF using Playwright
        browser = await playwright.chromium.launch()
        page = await browser.new_page()
        
        # Open the local HTML file
        # We need absolute path for file:// protocol
        abs_path = os.path.abspath(temp_html_path)
        await page.goto(f"file://{abs_path}")
        
        # Wait for images to load (simple heuristic)
        await page.wait_for_load_state('networkidle')
        
        await page.pdf(path=output_file, format="A4", print_background=True, margin={"top": "2cm", "bottom": "2cm", "left": "2cm", "right": "2cm"})
        
        await browser.close()
        
        # Clean up
        os.remove(temp_html_path)
        
        print(f"转换成功: {input_file} -> {output_file}\nSuccessfully converted: {input_file} -> {output_file}")
        
    except Exception as e:
        print(f"转换失败 {input_file}: {e}\nFailed to convert {input_file}: {e}")

async def main():
    parser = argparse.ArgumentParser(
        description="使用 Playwright 将 Markdown 文件转换为 PDF。\nConvert Markdown files to PDF using Playwright.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser.add_argument("-i", "--input", help="输入 Markdown 文件路径\nInput Markdown file path")
    parser.add_argument("-o", "--output", help="输出 PDF 文件路径\nOutput PDF file path")
    
    args = parser.parse_args()
    
    # Check logic
    if args.input and not args.output:
        parser.error("指定 -i 时必须同时指定 -o。\n-i requires -o to be specified.")
    
    async with async_playwright() as p:
        if args.input:
             # Single file mode
             if not os.path.exists(args.input):
                 print(f"错误：未找到输入文件: {args.input}\nError: Input file not found: {args.input}")
                 return
             await convert_md_to_pdf(p, args.input, args.output)
        else:
            # Batch mode (existing logic)
            root_dir = os.getcwd()
            for dirpath, dirnames, filenames in os.walk(root_dir):
                for filename in filenames:
                    if filename.endswith('.md'):
                        input_path = os.path.join(dirpath, filename)
                        output_path = os.path.splitext(input_path)[0] + '.pdf'
                        await convert_md_to_pdf(p, input_path, output_path)

if __name__ == "__main__":
    asyncio.run(main())
