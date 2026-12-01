import json
import re
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
FIELDS = {"fact":"事实", "concepts":"经济概念", "mechanism":"作用机制", "impact":"影响与条件", "chain":"产业传导", "question":"开放问题"}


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
        require_text(card, ("title", "category", *FIELDS))
        source = card["source"]
        require_text(source, ("name", "title", "date", "url"))
        date.fromisoformat(source["date"])
        url = urlsplit(source["url"])
        if url.scheme not in ("http","https") or not url.hostname:
            raise ValueError("无效来源链接")


def markdown(issue):
    lines = [f"# {issue['title']}", f"{issue['date']} · {issue['edition']}", issue["intro"]]
    for card in issue["cards"]:
        lines += ["## " + card["title"]] + [f"**{label}**　{card[k]}" for k,label in FIELDS.items()]
        s = card["source"]
        lines.append(f"来源　[{s['name']} · {s['title']}]({s['url']})，{s['date']}")
    return "\n\n".join(lines) + "\n"


def render_card(card):
    e = escape
    chart = ""
    if "chart" in card:
        c = card["chart"]
        rows = []
        for label, value in c["values"]:
            if not isinstance(value,int) or not 0 <= value <= 100:
                raise ValueError("无效图表数值")
            rows.append(f'<div class="row"><span>{e(label)}</span><b>{value}%</b><meter min="0" max="100" value="{value}" aria-label="{e(label)}"></meter></div>')
        chart = '<figure><figcaption>'+e(c["title"])+'</figcaption>'+''.join(rows)+'</figure>'
    sections = ''.join(f'<section><h4>{label}</h4><p>{e(card[key])}</p></section>' for key,label in FIELDS.items() if key != "fact")
    s = card["source"]
    source = f'<aside><small>原始资料</small><strong>{e(s["name"])}</strong><a href="{e(s["url"])}">{e(s["title"])}</a><time>{e(s["date"])}</time>{chart}</aside>'
    return f'<article data-category="{e(card["category"])}"><div><small>{e(card["category"])}</small><h3>{e(card["title"])}</h3><p class="fact">{e(card["fact"])}</p>{sections}</div>{source}</article>'


def build():
    issues = [json.loads(p.read_text()) for p in sorted((ROOT/"issues").glob("*.json"), reverse=True)]
    if not issues:
        raise ValueError("期刊目录为空")
    options, panels, notes = [], [], {}
    for i in issues:
        validate(i)
        day = i["date"]
        options.append(f'<option value="{day}">{day} · {escape(i["edition"])}</option>')
        cards = ''.join(map(render_card, i["cards"]))
        hidden = " hidden" if panels else ""
        panels.append(f'<div class="issue" id="d{day}"{hidden}><header><small>{escape(i["edition"])}　/　{day}　·　{len(i["cards"])} 篇</small><h2>{escape(i["title"])}</h2><p>{escape(i["intro"])}</p></header>{cards}</div>')
        notes[day] = markdown(i)
    template = (ROOT/"template.html").read_text()
    values = {"OPTIONS":"".join(options), "PANELS":"".join(panels), "NOTES":json.dumps(notes, ensure_ascii=False).replace("<","\\u003c")}
    result = re.sub(r"@@(OPTIONS|PANELS|NOTES)@@", lambda m: values[m[1]], template)
    out = ROOT/"public"
    (out/"notes").mkdir(parents=True, exist_ok=True)
    for day,note in notes.items():
        (out/"notes"/f"{day}.md").write_text(note)
    (out/"index.html").write_text(result)


if __name__ == "__main__":
    build()
