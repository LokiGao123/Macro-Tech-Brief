"""Render the public site from issues/*.json."""
import json
import re
import shutil
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
TOPICS = {
    "财经": ["货币与利率", "通胀与物价", "财政与债务", "贸易与汇率", "市场与资本",
             "就业与增长", "消费与零售", "地产与城市"],
    "科技": ["AI 与算力", "半导体", "平台与监管", "机器人与制造", "能源与电网", "交通与出行",
             "生物与医药", "太空与深空", "气候与环境", "基础科学与发现", "数码与生活", "网络与安全"],
}
DOMAIN_OF = {topic: domain for domain, topics in TOPICS.items() for topic in topics}
FIELDS = {"fact": "事实", "mechanism": "作用机制", "impact": "影响与条件", "chain": "产业传导", "question": "开放问题"}
ORDER = ("context", "mechanism", "impact", "watch")
LABELS = {"context": "背景脉络", "mechanism": "作用机制", "impact": "影响与条件", "watch": "后续观察"}
TERM_RE = re.compile(r"^\s*(.+?)\s*[（(]\s*(.+?)\s*[)）]\s*$")


def load_glossary():
    path = ROOT / "glossary.json"
    if not path.exists():
        return {}
    return json.loads(path.read_text())


def term_key(value):
    return re.sub(r"\s+", "", str(value or "")).lower()


def parse_term(raw):
    text = str(raw or "").strip()
    hit = TERM_RE.match(text)
    if hit:
        return hit.group(1).strip(), hit.group(2).strip(), ""
    return text, "", ""


def concepts_of(card, glossary):
    """Return [{zh,en,def}] and register model-written definitions into glossary."""
    raw = card.get("concepts")
    if isinstance(raw, str):
        items = [part for part in re.split(r"[·・]|(?:\s{2,})", raw) if part.strip()]
    elif isinstance(raw, list):
        items = raw
    else:
        items = []
    index = {term_key(k): k for k in glossary}
    out = []
    for item in items:
        if isinstance(item, dict):
            zh = str(item.get("zh") or item.get("name") or "").strip()
            en = str(item.get("en") or "").strip()
            definition = str(item.get("def") or item.get("definition") or "").strip()
            if not zh:
                zh, en2, def2 = parse_term(item.get("term") or "")
                en, definition = en or en2, definition or def2
        else:
            zh, en, definition = parse_term(item)
        if not zh:
            continue
        known = glossary.get(index.get(term_key(zh), ""), {})
        if not known and en:
            known = glossary.get(index.get(term_key(en), ""), {})
        if not definition:
            definition = str(known.get("def") or "").strip()
        if not en:
            en = str(known.get("en") or "").strip()
        if definition and not known:
            glossary[zh] = {"en": en, "def": definition, "related": []}
            index[term_key(zh)] = zh
        out.append({"zh": zh, "en": en, "def": definition})
    return out


def digits_of(card):
    out = []
    for item in card.get("digits") or []:
        if isinstance(item, dict):
            label = str(item.get("label") or "").strip()
            value = str(item.get("value") or "").strip()
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            label, value = str(item[0]).strip(), str(item[1]).strip()
        else:
            continue
        if label and value:
            out.append((label, value))
    return out[:4]


def related_of(card):
    out = []
    for item in card.get("related") or []:
        if isinstance(item, dict):
            title = str(item.get("title") or "").strip()
            note = str(item.get("note") or "").strip()
        elif isinstance(item, (list, tuple)) and len(item) == 2:
            title, note = str(item[0]).strip(), str(item[1]).strip()
        else:
            title, note = str(item).strip(), ""
        if title:
            out.append((title, note))
    return out[:4]


def domain_of(card):
    topic = str(card.get("topic") or "").strip()
    if topic in DOMAIN_OF:
        return DOMAIN_OF[topic]
    domain = str(card.get("domain") or "").strip()
    if domain in TOPICS:
        return domain
    return ""


def validate(issue):
    date.fromisoformat(issue["date"])
    if not 1 <= len(issue["cards"]) <= 4:
        raise ValueError("每期需有一至四篇分析")

    def require_text(obj, fields):
        for key in fields:
            if not isinstance(obj.get(key), str) or not obj[key].strip():
                raise ValueError(f"缺少文本字段 {key}")

    require_text(issue, ("edition", "title", "intro"))
    for card in issue["cards"]:
        require_text(card, ("title", "fact", "mechanism", "impact", "chain", "question"))
        if not card.get("concepts"):
            raise ValueError("缺少概念")
        if not (str(card.get("topic") or "").strip() or str(card.get("category") or "").strip()):
            raise ValueError("缺少领域或主题字段")
        source = card["source"]
        require_text(source, ("name", "title", "date", "url"))
        date.fromisoformat(source["date"])
        url = urlsplit(source["url"])
        if url.scheme not in ("http", "https") or not url.hostname:
            raise ValueError("无效来源链接")
    for row in issue.get("also") or []:
        if not isinstance(row, dict):
            raise ValueError("其他条目格式错误")
        link = str((row.get("source") or {}).get("url") or "").strip()
        if link:
            part = urlsplit(link)
            if part.scheme not in ("http", "https") or not part.hostname:
                raise ValueError("无效的其他条目链接")


def markdown(issue, glossary):
    lines = [f"# {issue['title']}", f"{issue['date']} · {issue['edition']}", issue["intro"]]
    for card in issue["cards"]:
        lines.append("## " + card["title"])
        if str(card.get("hook") or "").strip():
            lines.append("*" + str(card["hook"]).strip() + "*")
        meta = " · ".join(x for x in (domain_of(card), str(card.get("topic") or card.get("category"))) if x)
        if meta:
            lines.append("**领域**　" + meta)
        lines.append("**事实**　" + card["fact"])
        digits = digits_of(card)
        if digits:
            lines.append("**关键数字**　" + "；".join(f"{k}：{v}" for k, v in digits))
        if str(card.get("context") or "").strip():
            lines.append("**背景脉络**　" + str(card["context"]).strip())
        concepts = concepts_of(card, glossary)
        if concepts:
            parts = [f"{c['zh']}（{c['en']}）" if c["en"] else c["zh"] for c in concepts]
            lines.append("**概念**　" + " · ".join(parts))
            for c in concepts:
                if c["def"]:
                    lines.append(f"> {c['zh']}：{c['def']}")
        for key in ("mechanism", "impact", "chain"):
            lines.append(f"**{FIELDS[key]}**　{card[key]}")
        related = related_of(card)
        if related:
            lines.append("**相关联想**")
            lines += [f"- {title}：{note}" if note else f"- {title}" for title, note in related]
        if str(card.get("watch") or "").strip():
            lines.append("**后续观察**　" + str(card["watch"]).strip())
        lines.append(f"**{FIELDS['question']}**　{card['question']}")
        s = card["source"]
        lines.append(f"来源　[{s['name']} · {s['title']}]({s['url']})，{s['date']}")
    also = [row for row in (issue.get("also") or []) if isinstance(row, dict)]
    if also:
        lines.append("## 其他值得一瞥")
        for row in also:
            title = str(row.get("title") or "").strip()
            line = str(row.get("line") or "").strip()
            s = row.get("source") or {}
            link = f"[{title}]({s['url']})" if title and str(s.get("url") or "").startswith("http") else title
            if link or line:
                lines.append(f"- {link}　{line}")
    return "\n\n".join(lines) + "\n"


def render_also(issue):
    """A short strip of items that did not make the four main stories."""
    e = escape
    items = []
    for row in issue.get("also") or []:
        if not isinstance(row, dict):
            continue
        line = str(row.get("line") or "").strip()
        title = str(row.get("title") or "").strip()
        if not title and not line:
            continue
        source = row.get("source") or {}
        url = str(source.get("url") or "").strip()
        name = str(source.get("name") or "").strip()
        head = (f'<a href="{e(url)}" target="_blank" rel="noopener">{e(title)}</a>'
                if url.startswith(("http://", "https://")) else f"<b>{e(title)}</b>")
        meta = f'<em>{e(name)}</em>' if name else ""
        items.append(f"<li><div>{head}{meta}</div><span>{e(line)}</span></li>")
    if not items:
        return ""
    return ('<section class="also-strip"><h4>其他值得一瞥</h4>'
            '<p class="also-note">本期正文之外，素材里还有这些值得一提。</p>'
            f'<ul>{"".join(items)}</ul></section>')


def render_card(card, glossary):
    e = escape
    topic = str(card.get("topic") or card.get("category") or "").strip()
    domain = domain_of(card)
    chart = ""
    if "chart" in card:
        c = card["chart"]
        rows = []
        for label, value in c["values"]:
            if not isinstance(value, int) or not 0 <= value <= 100:
                raise ValueError("无效图表数值")
            rows.append(f'<div class="row"><span>{e(label)}</span><b>{value}%</b>'
                        f'<meter min="0" max="100" value="{value}" aria-label="{e(label)}"></meter></div>')
        chart = '<figure><figcaption>' + e(c["title"]) + "</figcaption>" + "".join(rows) + "</figure>"

    blocks = []
    digits = digits_of(card)
    if digits:
        items = "".join(f'<div><dt>{e(k)}</dt><dd>{e(v)}</dd></div>' for k, v in digits)
        blocks.append(f'<dl class="digits">{items}</dl>')

    concepts = concepts_of(card, glossary)
    if concepts:
        chips = []
        for c in concepts:
            tip = c["def"] or "概念库暂未收录释义。"
            chips.append(
                f'<button type="button" class="term" data-term="{e(c["zh"])}">'
                f'<b>{e(c["zh"])}</b><i>{e(c["en"])}</i>'
                f'<span class="tip" role="tooltip">{e(tip)}</span></button>'
            )
        blocks.append('<section class="concept-block"><h4>概念</h4><div class="terms">'
                      + "".join(chips) + '<a class="more" href="concepts.html">查看概念库</a></div></section>')

    for key in ORDER:
        body = str(card.get(key) or "").strip()
        if body:
            cls = ' class="watch"' if key == "watch" else ""
            blocks.append(f'<section{cls}><h4>{LABELS[key]}</h4><p>{e(body)}</p></section>')

    chain = str(card["chain"]).strip()
    steps = [s.strip() for s in chain.split("→") if s.strip()]
    chain_html = '<div class="chain">' + "".join(
        f'<span class="step">{e(s)}</span>' for s in steps) + "</div>" if len(steps) > 1 else f"<p>{e(chain)}</p>"
    blocks.append(f'<section class="chain-block"><h4>产业传导</h4>{chain_html}</section>')

    related = related_of(card)
    if related:
        rows = "".join(f'<li><b>{e(t)}</b><span>{e(n)}</span></li>' for t, n in related if n) \
               + "".join(f'<li><b>{e(t)}</b></li>' for t, n in related if not n)
        blocks.append(f'<section class="related"><h4>相关联想</h4><ul>{rows}</ul></section>')

    blocks.append(f'<section class="ask"><h4>开放问题</h4><p>{e(card["question"])}</p></section>')

    s = card["source"]
    source = (f'<aside><small>原始资料</small><strong>{e(s["name"])}</strong>'
              f'<a href="{e(s["url"])}" target="_blank" rel="noopener">{e(s["title"])}</a>'
              f'<time>{e(s["date"])}</time>{chart}'
              f'<button type="button" class="mute" data-url="{e(s["url"])}" data-title="{e(card["title"])}">'
              f'不感兴趣</button></aside>')
    badges = "".join([
        f'<span class="dom dom-{e(domain)}">{e(domain)}</span>' if domain else "",
        f'<span class="topic">{e(topic)}</span>' if topic else "",
    ])
    hook = str(card.get("hook") or "").strip()
    hook_html = f'<p class="hook">{e(hook)}</p>' if hook else ""
    return (f'<article data-domain="{e(domain)}" data-topic="{e(topic)}">'
            f'<div class="body"><p class="kicker">{badges}</p><h3>{e(card["title"])}</h3>'
            f'{hook_html}<p class="fact">{e(card["fact"])}</p>{"".join(blocks)}</div>{source}</article>')


def render_concepts_page(glossary, seen):
    e = escape
    entries = []
    for term in sorted(glossary, key=lambda x: x):
        item = glossary[term]
        definition = str(item.get("def") or "").strip()
        en = str(item.get("en") or "").strip()
        related = [r for r in (item.get("related") or []) if r in glossary]
        rel_html = ""
        if related:
            links = "".join(f'<button type="button" class="rel" data-jump="{e(r)}">{e(r)}</button>' for r in related)
            rel_html = f'<p class="rel-line">相关概念　{links}</p>'
        uses = seen.get(term, [])
        use_html = ""
        if uses:
            links = "".join(
                f'<a href="index.html?issue={d}#d{d}">{d} · {e(t)}</a>' for d, t in uses)
            use_html = f'<p class="use-line">出现于　{links}</p>'
        entries.append(
            f'<article class="concept" id="c-{e(term)}" data-key="{e(term)} {e(en)} {e(definition)}">'
            f'<h3>{e(term)}<span class="en">{e(en)}</span></h3><p>{e(definition) or "尚未收录释义。"}</p>'
            f'{rel_html}{use_html}</article>')
    total = len(glossary)
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>概念库 · 宏观与科技简报</title><link rel="stylesheet" href="assets/site.css"></head><body>
<div class="mast"><div><h1>宏观与科技简报</h1><span class="brand" lang="en">Macro &amp; Tech Brief</span></div>
<div class="mast-actions"><a class="ghost" href="index.html">返回首页</a></div></div>
<main><header class="library-head"><small>共 {total} 个概念</small><h2>概念库</h2>
<p>简报里出现的每个概念都在这里给出定义。把鼠标放在正文的概念标签上可以看简释，点开可以看完整释义和相关概念。</p>
<input type="search" id="q" placeholder="搜索概念、英文名或释义里的关键词" aria-label="搜索概念"></header>
<p id="hint" role="status"></p>
<div id="list">{''.join(entries)}</div>
<footer>宏观与科技简报 · Macro &amp; Tech Brief</footer></main>
<script>
const q = document.querySelector('#q'), hint = document.querySelector('#hint');
const items = [...document.querySelectorAll('.concept')];
q.oninput = () => {{
  const key = q.value.trim().toLowerCase();
  let shown = 0;
  for (const item of items) {{
    const hit = !key || item.dataset.key.toLowerCase().includes(key);
    item.hidden = !hit;
    if (hit) shown++;
  }}
  hint.textContent = key ? `匹配 ${{shown}} 个概念` : '';
}};
document.addEventListener('click', ev => {{
  const jump = ev.target.closest('[data-jump]');
  if (!jump) return;
  const target = document.querySelector('#c-' + jump.dataset.jump);
  if (!target) return;
  q.value = '';
  q.oninput();
  target.scrollIntoView({{behavior:'smooth', block:'center'}});
  target.classList.add('flash');
  setTimeout(() => target.classList.remove('flash'), 1400);
}});
</script></body></html>
"""


def build():
    issues = [json.loads(p.read_text()) for p in sorted((ROOT / "issues").glob("*.json"), reverse=True)]
    if not issues:
        raise ValueError("期刊目录为空")
    glossary = load_glossary()
    options, panels, notes, seen = [], [], {}, {}
    for issue in issues:
        validate(issue)
        day = issue["date"]
        options.append(f'<option value="{day}">{day} · {escape(issue["edition"])}</option>')
        for card in issue["cards"]:
            for c in concepts_of(card, glossary):
                seen.setdefault(c["zh"], []).append((day, str(card["title"])))
        cards = "".join(render_card(card, glossary) for card in issue["cards"])
        counts = {}
        for card in issue["cards"]:
            counts[domain_of(card)] = counts.get(domain_of(card), 0) + 1
        mix = " · ".join(f"{k} {v} 篇" for k, v in counts.items() if k)
        also_html = render_also(issue)
        extra = f'　·　另附 {len(issue["also"])} 条' if also_html else ""
        hidden = " hidden" if panels else ""
        panels.append(
            f'<div class="issue" id="d{day}"{hidden}><header><small>{escape(issue["edition"])}　/　{day}'
            f'　·　{len(issue["cards"])} 篇　·　{mix}{extra}</small><h2>{escape(issue["title"])}</h2>'
            f'<p>{escape(issue["intro"])}</p></header>{cards}{also_html}</div>')
        notes[day] = markdown(issue, glossary)

    (ROOT / "glossary.json").write_text(json.dumps(glossary, ensure_ascii=False, indent=2) + "\n")

    template = (ROOT / "template.html").read_text()
    values = {
        "OPTIONS": "".join(options),
        "PANELS": "".join(panels),
        "NOTES": json.dumps(notes, ensure_ascii=False).replace("<", "\\u003c"),
        "GLOSSARY": json.dumps(glossary, ensure_ascii=False).replace("<", "\\u003c"),
        "TOPICS": json.dumps(TOPICS, ensure_ascii=False).replace("<", "\\u003c"),
        "ISSUES": json.dumps(sorted(notes, reverse=True)),
        "CONCEPT_COUNT": str(len(glossary)),
    }
    result = re.sub(r"@@([A-Z_]+)@@", lambda m: values.get(m[1], m[0]), template)

    out = ROOT / "public"
    (out / "notes").mkdir(parents=True, exist_ok=True)
    assets = ROOT / "assets"
    if assets.exists():
        shutil.copytree(assets, out / "assets", dirs_exist_ok=True)
    for day, note in notes.items():
        (out / "notes" / f"{day}.md").write_text(note)
    (out / "index.html").write_text(result)
    (out / "concepts.html").write_text(render_concepts_page(glossary, seen))


if __name__ == "__main__":
    build()
