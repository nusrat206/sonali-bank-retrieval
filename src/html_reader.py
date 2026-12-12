"""
html_reader.py
--------------
Reads a web page saved from the browser (Ctrl+S -> "Webpage, HTML only"
or "Webpage, Complete") and returns its text in the same format as
pdf_reader.read_pdf_pages(), so the rest of the pipeline is the same.

What it does:
  * removes menus, scripts, styles and other non-content parts
  * keeps headings and marks them, so every chunk knows its section
      "#1 " = main heading   (e.g. "Terms and Conditions for Digital Nano Loan")
      "#2 " = sub heading    (e.g. "Category of Eligible Customers")
  * turns table rows into readable lines:
      "Name of RD Scheme: Sonali Deposit Scheme; Interest Rate: 6.50% ..."
A web page has no page numbers, so everything is returned as page 1.
"""

from pathlib import Path

from bs4 import BeautifulSoup, NavigableString

REMOVE_TAGS = ["script", "style", "noscript", "nav", "head", "iframe",
               "svg", "video", "form", "marquee"]

BLOCK_TAGS = ["p", "div", "li", "ul", "ol", "tr", "table", "section", "article",
              "main", "center", "br", "h1", "h2", "h3", "h4", "h5", "h6", "dt", "dd"]


def _text(tag):
    return " ".join(tag.get_text(" ").split())


def _table_to_lines(table):
    """Each row becomes 'Header: value; Header: value'."""
    headers = [_text(th) for th in table.select("thead th")]
    rows = table.select("tbody tr") or table.find_all("tr")
    lines = []
    for row in rows:
        cells = [_text(c) for c in row.find_all(["td", "th"])]
        if not any(cells) or cells == headers:
            continue
        if headers and len(headers) == len(cells):
            pairs = [f"{h}: {c}" for h, c in zip(headers, cells)
                     if c and h.lower() not in ("sl. no.", "sl", "sl.", "no.")]
            lines.append("; ".join(pairs))
        else:
            lines.append(" | ".join(c for c in cells if c))
    return lines


def _mark_heading(tag, level):
    text = _text(tag)
    if text:
        tag.replace_with(NavigableString(f"\n#{level} {text}\n"))


def read_html_pages(html_path):
    html_path = Path(html_path)
    raw = html_path.read_bytes()
    try:
        # Most saved pages are UTF-8 even when the page says otherwise
        soup = BeautifulSoup(raw.decode("utf-8"), "html.parser")
    except UnicodeDecodeError:
        soup = BeautifulSoup(raw, "html.parser")   # let BeautifulSoup detect it

    for name in REMOVE_TAGS:
        for tag in soup.find_all(name):
            tag.decompose()
    for tag in soup.find_all("footer"):
        tag.decompose()

    # Line breaks inside the HTML source are not real line breaks
    for text_node in soup.find_all(string=True):
        if "\n" in text_node or "\r" in text_node:
            text_node.replace_with(text_node.replace("\r", " ").replace("\n", " "))

    # "Interest Rate: click here" -> keep where the link goes
    for link in soup.find_all("a"):
        if _text(link).lower() in ("click here", "here", "details") and link.get("href"):
            link.replace_with(NavigableString(f"see {link['href']}"))

    # Tables -> readable lines
    for table in soup.find_all("table"):
        lines = _table_to_lines(table)
        table.replace_with(NavigableString("\n" + "\n".join(lines) + "\n"))

    # Headings
    for tag in soup.find_all(["h1", "h2"]):
        _mark_heading(tag, 1)
    for tag in soup.find_all(["h3", "h4", "h5", "h6"]):
        _mark_heading(tag, 2)
    # Centered bold titles, e.g. <center><b>Title</b></center> or <div style="text-align:center"><b>
    for tag in soup.find_all(["b", "strong"]):
        parent = tag.parent
        style = (parent.get("style") or "").replace(" ", "").lower() if parent else ""
        if parent and (parent.name == "center" or "text-align:center" in style) \
                and _text(parent) == _text(tag):
            _mark_heading(tag, 1)
    # Numbered titles, e.g. <ol><li><strong>DEFINITIONS</strong></li></ol>
    for li in soup.select("ol > li"):
        strong = li.find(["strong", "b"])
        if strong and _text(strong) == _text(li) and len(_text(li).split()) <= 10:
            _mark_heading(li, 2)

    # Put line breaks around block elements, then take the text
    for name in BLOCK_TAGS:
        for tag in soup.find_all(name):
            tag.insert_before("\n")
            tag.insert_after("\n")

    text = soup.get_text("")
    for broken in ("�", "ï¿½", " "):        # broken / special characters
        text = text.replace(broken, " ")
    lines = [" ".join(line.split()) for line in text.splitlines()]
    text = "\n".join(line for line in lines if line)

    return [{"page": 1, "text": text}]
