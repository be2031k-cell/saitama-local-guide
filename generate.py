#!/usr/bin/env python3
"""プログラマティックSEO・小規模パイロットの生成スクリプト。

使い方: python3 generate.py
- template.html + data.json を読み込み、pages/<slug>.html を生成する。
- index.html（パイロット一覧）と generation-log.json も同時に書き出す。
-  factsは data.json にしか書かない。スクリプト側で店名・料金・日付を
  補完したり、でっちあげたりしない。
"""
import html
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))


def esc(s):
    return html.escape(str(s), quote=True)


def render_table(table):
    if not table:
        return ""
    headers = "".join(f"<th>{esc(h)}</th>" for h in table["headers"])
    rows = ""
    for row in table["rows"]:
        cells = "".join(
            f"<td data-l=\"{esc(h)}\">{esc(c)}</td>"
            for h, c in zip(table["headers"], row)
        )
        rows += f"<tr>{cells}</tr>\n"
    return (
        f"<table>\n<caption>{esc(table['caption'])}</caption>\n"
        f"<thead><tr>{headers}</tr></thead>\n<tbody>\n{rows}</tbody>\n</table>\n"
    )


def render_sections(sections):
    out = ""
    for s in sections or []:
        out += f"<h2>{esc(s['heading'])}</h2>\n<p>{esc(s['body'])}</p>\n"
    return out


def render_sources(sources):
    out = ""
    for s in sources or []:
        if s.get("url"):
            out += f"<li><a href=\"{esc(s['url'])}\">{esc(s['label'])}</a></li>\n"
        else:
            out += f"<li>{esc(s['label'])}</li>\n"
    return out


def render_photo(page):
    if not page.get("photo"):
        return ""
    return (
        "<figure>\n"
        f"<img src=\"../assets/{esc(page['photo'])}\" alt=\"{esc(page.get('photo_alt', ''))}\">\n"
        f"<figcaption>{esc(page.get('photo_credit', ''))}</figcaption>\n"
        "</figure>\n"
    )


def render_page(template, page, check_date):
    out = template
    out = out.replace("{{title}}", esc(page["title"]))
    out = out.replace("{{area}}", esc(page["area"]))
    out = out.replace("{{genre}}", esc(page["genre"]))
    out = out.replace("{{type_label}}", esc(page["type_label"]))
    out = out.replace(
        "{{meta_line}}",
        esc(f"{check_date}確認 ／ {page['area']}・{page['genre']}（{page['type']}）"),
    )
    out = out.replace("{{conclusion}}", esc(page["conclusion"]))
    out = out.replace("{{photo_block}}", render_photo(page))
    out = out.replace(
        "{{intro_block}}", f"<p>{esc(page['intro'])}</p>\n" if page.get("intro") else ""
    )
    out = out.replace("{{table_block}}", render_table(page.get("table")))
    out = out.replace("{{sections_block}}", render_sections(page.get("sections")))
    out = out.replace("{{verification_note}}", esc(page["verification_note"]))
    out = out.replace("{{check_date}}", esc(check_date))
    out = out.replace("{{sources_block}}", render_sources(page.get("sources")))
    if "{{" in out:
        raise ValueError(f"未置換のプレースホルダが残っています: {page['slug']}")
    return out


def render_index(pages, check_date):
    news = [p for p in pages if p["type"] == "ニュース"]
    guides = [p for p in pages if p["type"] != "ニュース"]

    def item(p):
        return (
            f"<li><a href=\"pages/{esc(p['slug'])}.html\">{esc(p['title'])}</a>"
            f" — {esc(p['area'])}・{esc(p['genre'])}（{esc(p['type'])}）</li>\n"
        )

    news_items = "".join(item(p) for p in news)
    guide_items = "".join(item(p) for p in guides)
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>埼玉ローカルガイド — 埼玉の今と、週末の行き先が分かるサイト</title>
<style>body{{font-family:sans-serif;line-height:1.75;max-width:860px;margin:0 auto;padding:24px}}li{{margin:.5em 0}}h2{{margin-top:2em}}</style>
</head>
<body>
<h1>埼玉ローカルガイド</h1>
<p>埼玉の今と、週末の行き先が分かるサイト。{esc(check_date)}確認。ニュースは週1本、まとめは月2本のペースで更新します。</p>
<h2>今週の新着</h2>
<ul>
{news_items}</ul>
<h2>人気のまとめ</h2>
<ul>
{guide_items}</ul>
<p>カテゴリ：<a href="pages/omiya-open-close.html">開店・閉店</a> ／ <a href="pages/kawagoe-iekei.html">ラーメン</a> ／ <a href="pages/kawagoe-event.html">イベント</a> ／ <a href="pages/kawagoe-free.html">無料・穴場</a></p>
<p>生成方法・出典・注意点は <a href="README.md">README.md</a> と <a href="generation-log.md">generation-log.md</a> を参照してください。</p>
</body>
</html>
"""


def main():
    with open(os.path.join(BASE, "template.html"), encoding="utf-8") as f:
        template = f.read()
    with open(os.path.join(BASE, "data.json"), encoding="utf-8") as f:
        data = json.load(f)

    check_date = data["check_date"]
    pages = data["pages"]
    os.makedirs(os.path.join(BASE, "pages"), exist_ok=True)

    log = {
        "check_date": check_date,
        "template": "template.html",
        "data": "data.json",
        "generated_pages": [],
    }
    for page in pages:
        rendered = render_page(template, page, check_date)
        path = os.path.join(BASE, "pages", f"{page['slug']}.html")
        with open(path, "w", encoding="utf-8") as f:
            f.write(rendered)
        log["generated_pages"].append(
            {
                "slug": page["slug"],
                "file": f"pages/{page['slug']}.html",
                "area": page["area"],
                "genre": page["genre"],
                "type": page["type"],
                "photo": page.get("photo"),
                "sources": [s["label"] for s in page.get("sources", [])],
                "verification_note": page["verification_note"],
            }
        )
        print(f"generated pages/{page['slug']}.html")

    with open(os.path.join(BASE, "index.html"), "w", encoding="utf-8") as f:
        f.write(render_index(pages, check_date))
    print("generated index.html")

    with open(os.path.join(BASE, "generation-log.json"), "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)
    print("generated generation-log.json")
    print(f"total: {len(pages)} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
