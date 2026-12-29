#!/usr/bin/env python3
"""
Convert LibreOffice HTML output (from .doc/.docx) to Markdown.
Uses only Python standard library (re, html.parser, urllib.parse).
"""

import sys
import re
from html.parser import HTMLParser
from html import unescape

class LibreOfficeHTMLToMarkdown(HTMLParser):
    def __init__(self):
        super().__init__()
        self.result = []
        self.in_style = False
        self.in_head = False
        self.in_body = False
        self.in_header_div = False

        # Table state
        self.in_table = False
        self.table_rows = []
        self.current_row = []
        self.current_cell_text = ""
        self.current_cell_bold = False
        self.current_cell_italic = False
        self.in_table_cell = False

        # Inline formatting state
        self.pending_bold = False
        self.pending_italic = False
        self.pending_underline = False
        self.pending_href = ""
        self.pending_font_size = None
        self.in_a = False
        self.in_font = False
        self.in_span = False

        # Current <p> content
        self.current_p_text = ""
        self.in_p = False

        # Heading detection
        self.current_heading_level = 0
        self.in_heading = False
        self.current_heading_text = ""
        self._heading_bold = False
        self._heading_italic = False
        self._heading_depth = 0

        # Page break tracking
        self.pending_page_break = False

        # List tracking
        self.list_stack = []  # Stack of (tag, indent_level, counter)
        self.in_list_item = False
        self.current_item_text = ""
        self.current_item_number = None

        # TOC tracking
        self.in_toc_item = False
        self.toc_indent = 0

        # Header section tracking
        self.header_skipped = False

        # Spacing tracking
        self.last_was_heading = False
        self.last_was_table = False
        self.last_was_empty = False
        self.last_was_page_break = False

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        style = attrs_dict.get('style', '')

        if tag == 'style':
            self.in_style = True
            return
        if tag == 'head':
            self.in_head = True
            return
        if tag == 'body':
            self.in_head = False
            self.in_body = True
            return

        if self.in_style or self.in_head:
            return

        if tag == 'div':
            if attrs_dict.get('title') == 'header':
                self.in_header_div = True
            return

        if self.in_header_div:
            return

        if 'page-break-before' in style:
            self.pending_page_break = True

        # Native headings
        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            level = int(tag[1])
            self._flush_pending_break()
            self.result.append('\n\n' + '#' * level + ' ')
            self.in_heading = True
            self.current_heading_text = ""
            self._heading_bold = False
            self._heading_italic = False
            self._heading_depth = level
            self.last_was_heading = True
            return

        # Heading detection via style
        heading_level = self._detect_heading(style, attrs_dict)

        if tag == 'p':
            if self.in_table_cell:
                return
            
            # TOC Detection
            if 'margin-left: 0.42cm' in style or 'margin-left: 0.85cm' in style:
                self.in_toc_item = True
                self.toc_indent = 1 if 'margin-left: 0.85cm' in style else 0
                self.in_p = True
                self.current_p_text = ""
                return

            if heading_level > 0:
                self._flush_pending_break()
                self.result.append('\n\n' + '#' * heading_level + ' ')
                self.last_was_heading = True
                self.in_p = False # Headings are not treated as regular paragraphs
                return

            self.in_p = True
            self.current_p_text = ""
            self.pending_bold = False
            self.pending_italic = False
            self.pending_underline = False
            self.pending_href = ""
            self.pending_font_size = None
            return

        if tag == 'table':
            self._flush_pending_break()
            self.in_table = True
            self.table_rows = []
            self.current_row = []
            return

        if tag == 'tr':
            self.current_row = []
            return

        if tag in ('td', 'th'):
            self.in_table_cell = True
            self.current_cell_text = ""
            self.current_cell_bold = False
            self.current_cell_italic = False
            self.in_p = False
            return

        if tag in ('b', 'strong'):
            if self.in_table_cell: self.current_cell_bold = True
            elif self.in_heading: self._heading_bold = True
            elif self.in_p: self.pending_bold = True
            return

        if tag in ('i', 'em'):
            if self.in_table_cell: self.current_cell_italic = True
            elif self.in_heading: self._heading_italic = True
            elif self.in_p: self.pending_italic = True
            return

        if tag == 'u' and self.in_p:
            self.pending_underline = True
            return

        if tag == 'a':
            href = attrs_dict.get('href', '')
            if href:
                self.pending_href = href
                self.in_a = True
            return

        if tag == 'br':
            if self.in_table_cell: self.current_cell_text += ' '
            elif self.in_p: self.current_p_text += ' '
            return

        if tag in ('ul', 'ol'):
            self.list_stack.append((tag, len(self.list_stack), 1))
            return

        if tag == 'li':
            self.in_list_item = True
            self.current_item_text = ""
            self.current_item_number = int(attrs_dict['value']) if 'value' in attrs_dict else None
            return

        if tag == 'font':
            self.in_font = True
            size = attrs_dict.get('size', '')
            if size:
                size_map = {'6': 24, '5': 18, '4': 16, '3': 12, '2': 10, '1': 8}
                self.pending_font_size = size_map.get(size, None)
            return

        if tag == 'span':
            self.in_span = True
            return

    def handle_endtag(self, tag):
        if self.in_style and tag == 'style':
            self.in_style = False
            return
        if tag == 'head':
            self.in_head = False
            return
        if tag == 'body':
            self.in_body = False
            return
        if tag == 'div' and self.in_header_div:
            self.in_header_div = False
            self.header_skipped = True
            return

        if tag in ('h1', 'h2', 'h3', 'h4', 'h5', 'h6') and self.in_heading:
            self.in_heading = False
            text = self._clean_text(self.current_heading_text).strip()
            if text:
                if self._heading_bold: text = f'**{text}**'
                if self._heading_italic: text = f'*{text}*'
                self.result.append(text + '\n')
            return

        if tag == 'p':
            if self.in_table_cell: return
            
            # If we are inside a list item, do NOT output the paragraph yet.
            # The <li> handler will handle the final output.
            if self.in_list_item:
                self.in_p = False
                return

            self.in_p = False
            text = self._clean_text(self.current_p_text)
            if not text:
                self.last_was_empty = True
                return

            if self.pending_bold: text = f'**{text}**'
            if self.pending_italic: text = f'*{text}*'
            if self.pending_underline: text = f'_{text}_'
            if self.pending_href and self.pending_href.startswith('#'):
                text = f'[{text}]({self.pending_href})'

            if self.last_was_heading or self.last_was_table or self.last_was_page_break:
                self.result.append('\n\n')
            elif self.last_was_empty:
                self.result.append('\n')

            self.result.append(text + '\n')
            self.last_was_empty = False
            self.last_was_heading = False
            self.last_was_table = False
            self.last_was_page_break = False
            return

        if tag == 'table':
            self.in_table = False
            if self.table_rows: self._output_table()
            self.last_was_table = True
            return

        if tag == 'tr':
            if self.current_row: self.table_rows.append(self.current_row)
            self.current_row = []
            return

        if tag in ('td', 'th'):
            self.in_table_cell = False
            text = self._clean_text(self.current_cell_text)
            if self.current_cell_bold: text = f'**{text}**'
            if self.current_cell_italic: text = f'*{text}*'
            self.current_row.append(text)
            return

        if tag in ('b', 'strong'):
            if self.in_table_cell: self.current_cell_bold = False
            elif self.in_heading: self._heading_bold = False
            else: self.pending_bold = False
            return

        if tag in ('i', 'em'):
            if self.in_table_cell: self.current_cell_italic = False
            elif self.in_heading: self._heading_italic = False
            else: self.pending_italic = False
            return

        if tag == 'u':
            self.pending_underline = False
            return

        if tag == 'a':
            self.in_a = False
            self.pending_href = ""
            return

        if tag in ('ul', 'ol'):
            if self.list_stack: self.list_stack.pop()
            return

        if tag == 'li':
            if self.in_list_item:
                text = self._clean_text(self.current_item_text).strip()
                if text:
                    # Determine indentation
                    if self.in_toc_item:
                        indent = self.toc_indent
                        marker = '-'
                    else:
                        indent = len(self.list_stack)
                        marker = '-' if (not self.list_stack or self.list_stack[-1][0] == 'ul') else f'{self.current_item_number}.' if self.current_item_number else '-'
                    
                    prefix = '  ' * indent
                    self.result.append(f'{prefix}{marker} {text}\n')
                
                self.in_list_item = False
                self.current_item_text = ""
                self.current_item_number = None
                self.in_toc_item = False
            return

    def handle_data(self, data):
        if self.in_style or self.in_head: return
        if self.in_table_cell:
            self.current_cell_text += data
            return
        if self.in_heading:
            self.current_heading_text += data
            return
        if self.in_list_item:
            self.current_item_text += data
            return
        if self.in_p:
            self.current_p_text += data
            return

    def _detect_heading(self, style, attrs_dict):
        size_match = re.search(r'font-size:\s*(\d+)pt', style)
        if size_match:
            pt = int(size_match.group(1))
            if pt >= 24: return 1
            elif pt >= 18: return 2
            elif pt >= 14: return 3
            elif pt >= 12: return 4
        size_attr = attrs_dict.get('size', '')
        if size_attr:
            size_map = {'6': 24, '5': 18, '4': 16, '3': 12, '2': 10}
            pt = size_map.get(size_attr, 12)
            if pt >= 24: return 1
            elif pt >= 18: return 2
            elif pt >= 14: return 3
            elif pt >= 12: return 4
        return 0

    def _flush_pending_break(self):
        if self.pending_page_break:
            self.result.append('\n\n---\n\n')
            self.pending_page_break = False
            self.last_was_page_break = True

    def _output_table(self):
        if not self.table_rows: return
        max_cols = max(len(row) for row in self.table_rows) if self.table_rows else 0
        if max_cols == 0: return
        for row in self.table_rows:
            while len(row) < max_cols: row.append('')
        header = self.table_rows[0]
        separator = '| ' + ' | '.join(['---'] * max_cols) + ' |'
        self.result.append('\n| ' + ' | '.join(header) + ' |\n' + separator + '\n')
        for row in self.table_rows[1:]:
            if not all(cell.strip() == '' for cell in row):
                self.result.append('| ' + ' | '.join(row) + ' |\n')
        self.result.append('\n')

    def _clean_text(self, text):
        text = unescape(text)
        text = text.replace('\xa0', ' ')
        text = re.sub(r'[ \t\r\n\f\v]+', ' ', text)
        return text.strip()

def convert_html_to_markdown(html_path, output_path=None):
    with open(html_path, 'r', encoding='utf-8') as f:
        html_content = f.read()
    html_content = re.sub(r'<(script|style)[^>]*>.*?</\1>', '', html_content, flags=re.DOTALL | re.IGNORECASE)
    html_content = re.sub(r'<(meta|link|title)[^>]*>', '', html_content, flags=re.IGNORECASE)
    html_content = re.sub(r'<!--.*?-->', '', html_content, flags=re.DOTALL)
    html_content = re.sub(r'<!DOCTYPE[^>]*>', '', html_content)
    html_content = re.sub(r'<(html|body)[^>]*>', '', html_content, flags=re.IGNORECASE)
    html_content = re.sub(r'</(html|body)>', '', html_content, flags=re.IGNORECASE)
    html_content = re.sub(r'<img[^>]*/?>', '', html_content, flags=re.IGNORECASE)
    html_content = re.sub(r'<div\s+title="header">.*?</div>', '', html_content, flags=re.DOTALL | re.IGNORECASE)

    parser = LibreOfficeHTMLToMarkdown()
    parser.feed(html_content)
    markdown = ''.join(parser.result)
    markdown = re.sub(r'\n{4,}', '\n\n\n', markdown)
    markdown = markdown.strip()

    if output_path:
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown)
        return markdown, output_path
    return markdown

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python convert.py <input.html> [output.md]")
        sys.exit(1)
    input_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    result = convert_html_to_markdown(input_path, output_path)
    if output_path:
        print(f"Converted: {input_path} -> {output_path}")
    else:
        print(result)
