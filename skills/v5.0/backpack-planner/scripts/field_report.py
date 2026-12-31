"""把已核算的行程字典渲染为独立、可打印的中文 HTML。"""
from hashlib import sha256
from html import escape
from math import isfinite
from pathlib import Path
from urllib.parse import urlsplit


ASSETS = Path(__file__).resolve().parent.parent / "assets"


def _text(value):
    return escape(str(value)) if value is not None else ""


def _link(label, url):
    text = _text(label)
    url = str(url or "").strip()
    try:
        target = urlsplit(url)
        if (target.scheme in ("https", "http") and target.hostname
                and not target.username and not target.password
                and "\\" not in url and not any(c.isspace() or ord(c) < 32 for c in url)):
            return f'<a href="{escape(url)}" rel="noopener noreferrer" target="_blank">{text}</a>'
    except ValueError:
        pass
    return text


def _table(block):
    head = [_text(label) for label in block["head"]]
    if not head:
        raise ValueError("表格缺少列名")
    columns = "".join(f'<th scope="col">{label}</th>' for label in head)
    body = []
    for row in block["rows"]:
        if len(row) != len(head):
            raise ValueError(f"表格列数不一致，检查 {block.get('title') or head[0]}")
        cells = "".join(
            f'<td data-label="{label}"><span>{_text(value)}</span></td>'
            for label, value in zip(head, row)
        )
        body.append(f"<tr>{cells}</tr>")
    wide = " wide" if len(head) > 3 else ""
    return f'<table class="data{wide}"><thead><tr>{columns}</tr></thead><tbody>{"".join(body)}</tbody></table>'


def _gear(items, key):
    rows = []
    for index, item in enumerate(items):
        uid = f"{key}-{index}"
        name = _text(item["name"])
        quantity = item["qty"]
        grams = item.get("grams")
        if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity < 1:
            raise ValueError("清单数量须为正整数")
        if grams is None:
            mass, display = "", "待称"
        else:
            if isinstance(grams, bool) or not isinstance(grams, (int, float)) or not isfinite(grams) or grams < 0:
                raise ValueError("清单单件克重须为非负数字或 null")
            mass = round(grams * quantity, 6)
            display = f"{mass:,} g"
        model = " ".join(str(item[f]) for f in ("brand", "model") if item.get(f)) or "待核规格"
        source = _text(item.get("source"))
        zone = _text(item["zone"])
        rows.append(f'''<tr class="item">
<td><input id="{uid}" type="checkbox" data-zone="{zone}" data-mass="{mass}"></td>
<td><label for="{uid}">{name}</label></td>
<td>{_link(model, item.get("url"))}</td>
<td>{zone}</td><td>{source}</td><td>×{quantity}</td><td>{display}</td></tr>''')
    return f'''<table class="gear"><thead><tr>
<th aria-label="勾选"></th><th>品名</th><th>品牌型号或规格</th>
<th>安排</th><th>来源</th><th>数量</th><th>合计</th>
</tr></thead><tbody>{"".join(rows)}</tbody></table>'''


def _block(block, key):
    kind = block["kind"]
    title = f'<h3>{_text(block["title"])}</h3>' if block.get("title") else ""
    items = block.get("items", [])
    if kind in ("text", "warn", "note"):
        body = f'<p>{_text(block["text"])}</p>'
    elif kind == "table":
        body = _table(block)
    elif kind == "links":
        body = "".join(f'<span>{_link(label, url)}</span>' for label, url in items)
    elif kind == "gear":
        body = _gear(items, key)
    elif kind == "checks":
        body = "".join(f'<label><input type="checkbox" data-gate><span>{_text(label)}</span></label>' for label in items)
    elif kind == "fields":
        fields = "".join(f'<label><span>{_text(label)}</span><input autocomplete="off" spellcheck="false"></label>' for label in items)
        body = f'''<div class="entry">{fields}</div>
<p class="screen hint">这里的文字不会写入勾选记录。填好后请打印或另存 PDF，分享前核对个人信息。</p>'''
    elif kind == "cases":
        buttons, panels = [], []
        for n, (label, text) in enumerate(items):
            pid = f"{key}-{n}"
            label = _text(label)
            buttons.append(f'<button data-sim="{n}" aria-controls="{pid}">{label}</button>')
            panels.append(f'<p id="{pid}" class="simmsg"><strong>{label}</strong>{_text(text)}</p>')
        body = f'<div class="screen">{"".join(buttons)}</div><div aria-live="polite">{"".join(panels)}</div>'
    else:
        raise ValueError(f"未支持的内容类型 {kind}")
    return f'<div class="block {kind}-block">{title}{body}</div>'


def render(report: dict) -> str:
    """Build one offline HTML document. All dynamic content is plain text or HTTP(S) links."""
    title = _text(report["title"])
    stamp = _text(report["stamp"])
    stats = "".join(
        f"<div><dt>{_text(label)}</dt><dd>{_text(value)}</dd></div>"
        for label, value in report.get("stats", [])
    )
    mountain = (ASSETS / "ridge.svg").read_text(encoding="utf-8")
    intro = f'''<div class="hero"><div class="hero-text"><div>山行　/　徒步计划</div>
<h1>{title}</h1><p>{_text(report["subtitle"])}</p></div>{mountain}</div>
<div class="decision"><h2>{_text(report["status"])}</h2><p>{_text(report["summary"])}</p></div>'''
    if stats:
        intro += f'<dl class="stats">{stats}</dl>'

    sections = report["sections"]
    if not sections:
        raise ValueError("计划至少需要一段内容")
    nav, sheets = [], []
    for i, section in enumerate(sections, 1):
        label = _text(section.get("nav") or section["title"])
        nav.append(f'<a href="#s{i}">{label}</a>')
        blocks = section["blocks"]
        body = "".join(_block(b, f"s{i}b{j}") for j, b in enumerate(blocks, 1))
        if any(b["kind"] == "gear" for b in blocks):
            body += '''<div class="screen gear-tools"><span class="tally" aria-live="polite"></span>
<button data-action="clear">清除装备勾选</button></div>'''
        group = _text(section.get("group", "main"))
        sheets.append(f'''<article class="sheet" id="s{i}" data-group="{group}">
<header><b>山行　/　{label}</b><span>{stamp}</span></header>
{intro if i == 1 else ""}
<h2 class="section-name"><span>{i:02}</span>{_text(section['title'])}</h2>
{body}</article>''')

    css = (ASSETS / "field-report.css").read_text(encoding="utf-8")
    js = (ASSETS / "field-report.js").read_text(encoding="utf-8")
    checklist = [b for s in sections for b in s["blocks"] if b["kind"] in ("gear", "checks")]
    storage_key = sha256(repr((report["key"], checklist)).encode("utf-8")).hexdigest()
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="referrer" content="no-referrer">
<title>{title} · 山行</title><style>{css}</style></head>
<body data-plan="{storage_key}"><nav class="screen" aria-label="行程目录"><div><b>山行</b>
<div class="anchors">{"".join(nav)}</div><button data-action="print">打印 / 保存 PDF</button></div></nav>
<main>{"".join(sheets)}<footer class="screen"><span id="saved" aria-live="polite"></span>
<button data-action="reset">重置全部勾选</button></footer></main>
<script>{js}</script></body></html>'''
