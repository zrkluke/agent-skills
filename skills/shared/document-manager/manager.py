#!/usr/bin/env python3
"""
Document Manager - Single Entry Point for Document Processing.
This script dispatches files to the appropriate converter based on their extension.
"""

import os
import sys
import subprocess
import shutil
from pathlib import Path

def get_libreoffice_path():
    # Default path as per SKILL.md
    default_path = r"C:\Program Files\LibreOffice\program\soffice.exe"
    if os.path.exists(default_path):
        return default_path
    # Fallback: search in PATH
    import shutil
    soffice = shutil.which("soffice")
    if soffice:
        return soffice
    return None

def process_docx(input_path, output_dir):
    """Pipeline for .doc and .docx files using LibreOffice."""
    libreoffice_path = get_libreoffice_path()
    if not libreoffice_path:
        print("Error: LibreOffice not found. Please install it or check the path.")
        return False

    # 1. Convert to HTML using LibreOffice
    print(f"Converting {input_path} to HTML via LibreOffice...")
    try:
        subprocess.run([
            libreoffice_path,
            "--headless",
            "--convert-to", "html",
            input_path,
            "--outdir", output_dir
        ], check=True, capture_output=True)
    except subprocess.CalledProcessError as e:
        print(f"LibreOffice conversion failed: {e}")
        return False

    # 2. Convert HTML to Markdown using the specialized converter
    # Find the HTML file created by LibreOffice
    input_file = Path(input_path)
    html_file = Path(output_dir) / f"{input_file.stem}.html"
    output_md_file = Path(output_dir) / f"{input_file.stem}.md"

    if not html_file.exists():
        print(f"Error: HTML output not found at {html_file}")
        return False

    print(f"Converting HTML to Markdown: {html_file} -> {output_md_file}")
    
    # Import the converter logic
    # We use a dynamic import or call the script to avoid path issues in different environments
    script_path = Path(__file__).parent / "scripts" / "libreoffice_converter.py"
    try:
        subprocess.run([
            sys.executable,
            str(script_path),
            str(html_file),
            str(output_md_file)
        ], check=True)
    except subprocess.CalledProcessError as e:
        print(f"Markdown conversion failed: {e}")
        return False
    finally:
        # Clean up the temporary HTML file
        if html_file.exists():
            os.remove(html_file)

    return True

def main():
    if len(sys.argv) < 2:
        print("Usage: python manager.py <input_file> [output_dir]")
        sys.exit(1)

    input_path = Path(sys.argv[1])
    if not input_path.exists():
        print(f"Error: Input file not found: {input_path}")
        sys.exit(1)

    # Determine output directory
    if len(sys.argv) > 2:
        output_dir = Path(sys.argv[2])
    else:
        # Default: 02_分析整理/ in the same directory as the input file
        output_dir = input_path.parent / "02_分析整理"

    output_dir.mkdir(parents=True, exist_ok=True)

    ext = input_path.suffix.lower()
    success = False

    if ext in ('.doc', '.docx'):
        success = process_docx(str(input_path), str(output_dir))
    elif ext in ('.xls', '.xlsx'):
        print(f"Excel support ({ext}) is planned but not yet implemented.")
    elif ext == '.csv':
        print(f"CSV support is planned but not yet implemented.")
    else:
        print(f"Unsupported file format: {ext}")

    if success:
        print(f"Successfully processed {input_path.name}")
    else:
        print(f"Failed to process {input_path.name}")
        sys.exit(1)

if __name__ == "__main__":
    main()
