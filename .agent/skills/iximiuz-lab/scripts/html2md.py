# /// script
# dependencies = ["markdownify", "beautifulsoup4"]
# ///
"""Convert the JSON from extract-description.js to Markdown.

Usage: misu-ai-browser eval --file=extract-description.js | uv run html2md.py > description.md
"""
import json
import re
import sys

from bs4 import BeautifulSoup
from markdownify import MarkdownConverter

raw = sys.stdin.read()
data = json.loads(raw)
if isinstance(data, str):  # misu-ai-browser eval prints a JSON string
    data = json.loads(data)

soup = BeautifulSoup(data["html"], "html.parser")
for tag in soup(["button", "svg", "script", "style", "img"]):
    tag.decompose()
# Checks: <div id="task-NAME"> -> one line "Check `NAME`: text".
for div in soup.select('div[id^="task-"]'):
    name = div["id"][len("task-"):]
    first = div.find("p")
    text = first.get_text(" ", strip=True) if first else ""
    new = soup.new_tag("p")
    b0 = soup.new_tag("strong"); b0.string = "Check"; new.append(b0); new.append(soup.new_string(" "))
    c = soup.new_tag("code"); c.string = name; new.append(c)
    new.append(soup.new_string(f": {text}"))
    div.replace_with(new)
# Relative links -> absolute links.
for a in soup.find_all("a", href=True):
    if a["href"].startswith("/"):
        a["href"] = "https://labs.iximiuz.com" + a["href"]
    a.attrs.pop("title", None)
# Code blocks: keep the text of <pre>, drop the highlight spans.
for pre in soup.find_all("pre"):
    code = soup.new_tag("code")
    code.string = pre.get_text()
    pre.clear()
    pre.append(code)
# Hints: <details><summary>T</summary>body</details> -> "Hint: T" + body.
for det in soup.find_all("details"):
    summ = det.find("summary")
    if summ:
        b = soup.new_tag("p")
        st = soup.new_tag("strong")
        st.string = f"Hint: {summ.get_text(strip=True)}"
        b.append(st)
        summ.replace_with(b)
    det.name = "blockquote"

md = MarkdownConverter(heading_style="ATX", bullets="-", code_language="").convert_soup(soup)
md = re.sub(r"\n{3,}", "\n\n", md).strip()
# Keep only the article: from the "# Title" line to the footer.
start = re.search(r"^# .+$", md, re.M)
if start:
    md = md[start.start():]
end = re.search(r"^#+ (How to Author|About the author)", md, re.M | re.I)
if end:
    md = md[: end.start()]
md = md.strip()
print(f"<!-- Source: {data['url']} -->\n")
print(md)
