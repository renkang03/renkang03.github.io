"""Turns Markdown into HTML, using only the Python standard library.

Supports headings, paragraphs, **bold**, *italic*, ~~strike~~, `code`, fenced code,
links, images, nested lists, quotes, tables, horizontal rules and raw HTML blocks.
"""
import html
import re

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})\s*([\w+#.-]*).*$")
HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.*?)[ \t]*#*[ \t]*$")
RULE = re.compile(r"^ {0,3}([-*_])[ \t]*(?:\1[ \t]*){2,}$")
ITEM = re.compile(r"^( *)([-*+]|\d{1,9}[.)])([ \t]+)(\S.*)$")
QUOTE = re.compile(r"^ {0,3}> ?")
RAW = re.compile(r"^</?(?:address|article|aside|audio|blockquote|details|div|dl|figure|footer|form|h[1-6]|"
                 r"header|hr|iframe|img|ol|p|picture|pre|script|section|style|svg|table|ul|video)\b|^<!--", re.I)
TABLE_LINE = re.compile(r"^\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*$")


def inline(text):
    kept = []

    def keep(value):
        kept.append(value)
        return f"\x00{len(kept) - 1}\x00"

    def address(url):
        url = url.strip().strip("<>")
        if re.match(r"\s*(javascript|vbscript|data):", url, re.I):
            url = "#"
        return html.escape(html.unescape(url), quote=True)

    def titled(title):
        return f' title="{html.escape(title, quote=True)}"' if title else ""

    # Code first: nothing inside it is formatted.
    text = re.sub(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)",
                  lambda m: keep(f"<code>{html.escape(m[2].strip(), quote=False)}</code>"), text, flags=re.S)
    text = re.sub(r"\\([\\`*_{}\[\]()#+\-.!|<>~])", lambda m: keep(html.escape(m[1])), text)
    target = r"\(\s*(<[^>]*>|(?:[^\s()]|\([^\s()]*\))+)(?:\s+[\"'](.*?)[\"'])?\s*\)"
    text = re.sub(r"!\[([^\]]*)\]" + target, lambda m: keep(
        f'<img src="{address(m[2])}" alt="{html.escape(m[1], quote=True)}"{titled(m[3])} loading="lazy">'), text)
    text = re.sub(r"\[((?:[^\[\]]|\[[^\]]*\])+)\]" + target, lambda m: keep(
        f'<a href="{address(m[2])}"{titled(m[3])}>') + m[1] + keep("</a>"), text)
    text = re.sub(r"<(https?://[^\s>]+)>", lambda m: keep(
        f'<a href="{address(m[1])}">{html.escape(m[1])}</a>'), text)
    text = re.sub(r"(?<![\w\"'=/])https?://[^\s<>\x00]*[^\s<>\x00.,;:!?)\"'*_]", lambda m: keep(
        f'<a href="{address(m[0])}">{html.escape(m[0])}</a>'), text)
    text = re.sub(r"</?[a-zA-Z][^<>]*>", lambda m: keep(m[0]), text)  # inline HTML such as <kbd>
    text = re.sub(r"&(?!#?\w+;)", "&amp;", text).replace("<", "&lt;").replace(">", "&gt;")

    text = re.sub(r"\*{3}(?=\S)(.+?)(?<=\S)\*{3}", r"<strong><em>\1</em></strong>", text, flags=re.S)
    text = re.sub(r"\*\*(?=\S)(.+?)(?<=\S)\*\*", r"<strong>\1</strong>", text, flags=re.S)
    text = re.sub(r"(?<!\w)__(?=\S)(.+?)(?<=\S)__(?!\w)", r"<strong>\1</strong>", text, flags=re.S)
    text = re.sub(r"\*(?=[^\s*])(.+?)(?<=[^\s*])\*", r"<em>\1</em>", text, flags=re.S)
    text = re.sub(r"(?<!\w)_(?=\S)(.+?)(?<=\S)_(?!\w)", r"<em>\1</em>", text, flags=re.S)
    text = re.sub(r"~~(?=\S)(.+?)(?<=\S)~~", r"<del>\1</del>", text, flags=re.S)
    text = re.sub(r"(?: {2,}|\\)\n", "<br>\n", text)
    while "\x00" in text:
        text = re.sub(r"\x00(\d+)\x00", lambda m: kept[int(m[1])], text)
    return text


def cells(line):
    line = re.sub(r"^\s*\||(?<!\\)\|\s*$", "", line)
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line)]


def is_table(lines, i):
    return ("|" in lines[i] and i + 1 < len(lines) and "-" in lines[i + 1] and bool(TABLE_LINE.match(lines[i + 1]))
            and len(cells(lines[i])) == len(cells(lines[i + 1])))


def starts_block(lines, i):
    line = lines[i]
    item = ITEM.match(line)
    return bool(FENCE.match(line) or HEADING.match(line) or RULE.match(line) or QUOTE.match(line)
                or RAW.match(line) or item or is_table(lines, i))


def parse_list(lines, i):
    first = ITEM.match(lines[i])
    base, ordered = len(first[1]), first[2][0].isdigit()
    items, loose = [], False
    while i < len(lines):
        m = ITEM.match(lines[i])
        if not m or RULE.match(lines[i]) or len(m[1]) > base + 1 or len(m[1]) < base \
                or m[2][0].isdigit() != ordered:
            break
        content = [m[4]]
        i += 1
        while i < len(lines):
            line = lines[i]
            indent = len(line) - len(line.lstrip(" "))
            if not line.strip():
                nxt = next((l for l in lines[i:] if l.strip()), "")
                nxt_indent = len(nxt) - len(nxt.lstrip(" "))
                if nxt and nxt_indent >= base + 2:
                    content.append("")
                    i += 1
                    continue
                break
            if indent >= base + 2:
                width = len(m[1]) + len(m[2]) + len(m[3])
                content.append(line[min(indent, width):])
            elif starts_block(lines, i):
                break
            else:
                content.append(line.strip())  # a wrapped line of the same item
            i += 1
        items.append(content)
        gap = i
        while gap < len(lines) and not lines[gap].strip():
            gap += 1
        if gap > i:
            m2 = ITEM.match(lines[gap]) if gap < len(lines) else None
            if m2 and base <= len(m2[1]) <= base + 1 and m2[2][0].isdigit() == ordered:
                loose = True
                i = gap
            else:
                break
    body = []
    for content in items:
        inner = blocks(content)
        if not loose and "" not in content:
            inner = re.sub(r"^<p>(.*?)</p>", r"\1", inner, count=1, flags=re.S)
        body.append(f"<li>{inner}</li>")
    tag = "ol" if ordered else "ul"
    number = int(re.match(r"\d+", first[2])[0]) if ordered else 1
    start = f' start="{number}"' if number != 1 else ""
    return f"<{tag}{start}>\n" + "\n".join(body) + f"\n</{tag}>", i


def blocks(lines):
    out, i = [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif m := FENCE.match(line):
            code, i = [], i + 1
            closing = re.compile(rf"^ {{0,3}}{re.escape(m[1][0])}{{{len(m[1])},}}\s*$")
            while i < len(lines) and not closing.match(lines[i]):
                code.append(lines[i])
                i += 1
            i += 1
            language = f' class="language-{html.escape(m[2], quote=True)}"' if m[2] else ""
            out.append(f'<pre tabindex="0"><code{language}>' + html.escape("\n".join(code), quote=False) + "\n</code></pre>")
        elif m := HEADING.match(line):
            level = max(2, len(m[1]))  # the post title is the page's only h1
            slug = re.sub(r"[^a-z0-9]+", "-", m[2].lower()).strip("-")
            out.append(f'<h{level} id="{slug}">{inline(m[2])}</h{level}>')
            i += 1
        elif RULE.match(line):
            out.append("<hr>")
            i += 1
        elif QUOTE.match(line):
            inner = []
            while i < len(lines) and lines[i].strip() and (QUOTE.match(lines[i]) or not starts_block(lines, i)):
                inner.append(QUOTE.sub("", lines[i], count=1))
                i += 1
            out.append("<blockquote>\n" + blocks(inner) + "\n</blockquote>")
        elif RAW.match(line):
            raw = []
            # <pre>, <script> and <style> may contain blank lines; other HTML ends at one.
            opener = re.match(r"<(pre|script|style)\b", line, re.I)
            while i < len(lines) and (opener or lines[i].strip()):
                raw.append(lines[i])
                i += 1
                if opener and f"</{opener[1].lower()}>" in raw[-1].lower():
                    break
            out.append("\n".join(raw))
        elif ITEM.match(line):
            listing, i = parse_list(lines, i)
            out.append(listing)
        elif is_table(lines, i):
            align = ["center" if c[:1] == c[-1:] == ":" else "right" if c[-1:] == ":" else ""
                     for c in cells(lines[i + 1])]

            def row(source, tag):
                got = (cells(source) + [""] * len(align))[:len(align)]
                return "<tr>" + "".join(f'<{tag}{f""" style="text-align:{a}" """.rstrip() if a else ""}>{inline(c)}</{tag}>'
                                        for c, a in zip(got, align)) + "</tr>"

            head, i, rows = row(line, "th"), i + 2, []
            while i < len(lines) and "|" in lines[i] and lines[i].strip():
                rows.append(row(lines[i], "td"))
                i += 1
            out.append('<div class="scroll"><table><thead>' + head + "</thead><tbody>" + "".join(rows) + "</tbody></table></div>")
        else:
            para = [line.lstrip()]
            i += 1
            while i < len(lines) and lines[i].strip():
                item = ITEM.match(lines[i])
                # Only a list starting at 1 may interrupt a paragraph ("... in\n2027. Then ...").
                if starts_block(lines, i) and not (item and item[2][0].isdigit() and item[2][:-1] != "1"):
                    break
                para.append(lines[i].lstrip())
                i += 1
            out.append("<p>" + inline("\n".join(para).rstrip()) + "</p>")
    return "\n".join(out)


def to_html(text):
    return blocks(text.replace("\r\n", "\n").replace("\x00", "").expandtabs(4).split("\n"))
