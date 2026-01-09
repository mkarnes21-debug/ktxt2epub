# -*- coding: utf-8 -*-
import os
import sys
import uuid
import zipfile
import datetime
from xml.sax.saxutils import escape

# ==========================================
# User Settings (CSS) - Final Optimized
# ==========================================
CSS_TEXT = """
@font-face { font-family: "IropkeBatang"; }

body { 
    font-family: "IropkeBatang", serif; 
    margin: 0%; 
    padding: 0%; 
}

body.book { 
    font-family: "IropkeBatang", serif; 
    font-size: 0.9em; 
    line-height: 1.0em; 
    margin: 0%; 
    margin-left: 0.5%; 
    margin-right: 4%; 
    padding: 0%; 
    text-align: justify; 
    word-break: keep-all;
}

p { 
    text-indent: 0.0em; 
    margin-top: 0.0em; 
    margin-bottom: 0.0em; 
}

div.title_box { 
    margin-top: 1em; 
    margin-bottom: 0; 
    border-bottom: none; 
}

.chapter1 { 
    font-size: 1.1em; 
    line-height: 1.1em; 
    text-align: left; 
    text-indent: 0em; 
    font-weight: normal; /* No bold for better readability */
}
"""

class SimpleEpubWriter:
    def __init__(self, title, author="Unknown"):
        self.title = title
        self.author = author
        self.chapters = []
        self.uuid = str(uuid.uuid4())

    def add_chapter(self, title, content):
        self.chapters.append({"title": title, "content": content})

    def _create_container(self):
        return """<?xml version="1.0" encoding="UTF-8"?>
<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">
  <rootfiles>
    <rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/>
  </rootfiles>
</container>"""

    def _create_opf(self):
        manifest = ""
        spine = ""
        for i in range(len(self.chapters)):
            manifest += f'    <item id="chapter{i+1}" href="chapter{i+1}.xhtml" media-type="application/xhtml+xml"/>\n'
            spine += f'    <itemref idref="chapter{i+1}"/>\n'

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<package xmlns="http://www.idpf.org/2007/opf" unique-identifier="BookId" version="2.0">
  <metadata xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:opf="http://www.idpf.org/2007/opf">
    <dc:identifier id="BookId">urn:uuid:{self.uuid}</dc:identifier>
    <dc:title>{escape(self.title)}</dc:title>
    <dc:creator opf:role="aut">{escape(self.author)}</dc:creator>
    <dc:language>ko</dc:language>
    <dc:date>{datetime.datetime.now().strftime('%Y-%m-%d')}</dc:date>
  </metadata>
  <manifest>
    <item id="ncx" href="toc.ncx" media-type="application/x-dtbncx+xml"/>
    <item id="css" href="stylesheet.css" media-type="text/css"/>
{manifest}
  </manifest>
  <spine toc="ncx">
{spine}
  </spine>
</package>"""

    def _create_ncx(self):
        nav_points = ""
        for i, chap in enumerate(self.chapters):
            nav_points += f"""    <navPoint id="nav_{i+1}" playOrder="{i+1}">
      <navLabel><text>{escape(chap['title'])}</text></navLabel>
      <content src="chapter{i+1}.xhtml"/>
    </navPoint>\n"""

        return f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE ncx PUBLIC "-//NISO//DTD ncx 2005-1//EN" "http://www.daisy.org/z3986/2005/ncx-2005-1.dtd">
<ncx xmlns="http://www.daisy.org/z3986/2005/ncx/" version="2005-1">
  <head>
    <meta name="dtb:uid" content="urn:uuid:{self.uuid}"/>
    <meta name="dtb:depth" content="1"/>
  </head>
  <docTitle><text>{escape(self.title)}</text></docTitle>
  <navMap>
{nav_points}
  </navMap>
</ncx>"""

    def _create_xhtml(self, title, content):
        lines = content.splitlines()
        html_lines = []
        for line in lines:
            escaped_line = escape(line)
            html_lines.append(f"<p>{escaped_line}</p>")
        
        body_content = "\n".join(html_lines)
        
        title_html = ""
        if title and title not in ["Main Text", "Introduction", "Title Page"]:
            title_html = f"""<div class="title_box">
      <p class="chapter1">{escape(title)}</p>
    </div>"""

        return f"""<!DOCTYPE html PUBLIC "-//W3C//DTD XHTML 1.0 Transitional//EN" "http://www.w3.org/TR/xhtml1/DTD/xhtml1-transitional.dtd">
<html xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta http-equiv="content-type" content="text/html;charset=utf-8"/>
  <title>{escape(self.title)}</title>
  <link href="stylesheet.css" type="text/css" rel="stylesheet"/>
</head>
<body class="book">
  {title_html}
  {body_content}
</body>
</html>"""

    def save(self, output_path):
        with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as z:
            z.writestr('mimetype', 'application/epub+zip', compress_type=zipfile.ZIP_STORED)
            z.writestr('META-INF/container.xml', self._create_container())
            z.writestr('OEBPS/stylesheet.css', CSS_TEXT)
            z.writestr('OEBPS/content.opf', self._create_opf())
            z.writestr('OEBPS/toc.ncx', self._create_ncx())
            for i, chap in enumerate(self.chapters):
                z.writestr(f'OEBPS/chapter{i+1}.xhtml', self._create_xhtml(chap['title'], chap['content']))

def parse_and_convert(input_file):
    try:
        with open(input_file, 'r', encoding='utf-8') as f:
            lines = f.readlines()
    except UnicodeDecodeError:
        with open(input_file, 'r', encoding='cp949') as f:
            lines = f.readlines()

    base_name = os.path.splitext(os.path.basename(input_file))[0]
    clean_title = base_name.replace("_trim", "")
    writer = SimpleEpubWriter(clean_title)

    current_chap_title = "Introduction"
    current_chap_content = []
    first_chapter_found = False

    for line in lines:
        stripped_line = line.strip()
        if "TOC&" in stripped_line:
            if current_chap_content or first_chapter_found:
                content_str = "".join(current_chap_content)
                if first_chapter_found or content_str.strip():
                    writer.add_chapter(current_chap_title, content_str)
            
            parts = stripped_line.split('&')
            current_chap_title = parts[-1].strip()
            current_chap_content = []
            first_chapter_found = True
        else:
            current_chap_content.append(line)

    if current_chap_content:
        writer.add_chapter(current_chap_title, "".join(current_chap_content))

    if not first_chapter_found and not writer.chapters:
        writer.add_chapter(clean_title, "".join(current_chap_content))

    output_file = os.path.join(os.path.dirname(input_file), clean_title + ".epub")
    writer.save(output_file)
    print(f"SUCCESS: {output_file} has been created.")

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python txt2epub.py <input_txt_file>")
        sys.exit(1)
    
    for arg in sys.argv[1:]:
        if os.path.isfile(arg):
            parse_and_convert(arg)
        else:
            print(f"ERROR: File not found - {arg}")
