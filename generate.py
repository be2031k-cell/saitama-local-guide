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
import urllib.parse

BASE = os.path.dirname(os.path.abspath(__file__))

MAPS_BASE = "https://www.google.com/maps/search/?api=1&query="


def maps_url(query):
    """Googleマップの検索リンクを作る。住所は断定せず、検索クエリとして渡す。"""
    return MAPS_BASE + urllib.parse.quote(query, safe="")


def find_map_query(maps, row):
    """行のいずれかのセルに match が含まれれば、その検索クエリを返す。"""
    joined = " ".join(str(c) for c in row)
    for m in maps or []:
        if m["match"] in joined:
            return m["query"]
    return None


def esc(s):
    return html.escape(str(s), quote=True)


def render_table(table, maps=None):
    if not table:
        return ""
    headers = list(table["headers"])
    has_map = bool(maps)
    if has_map:
        headers = headers + ["地図"]
    headers_html = "".join(f"<th>{esc(h)}</th>" for h in headers)
    rows = ""
    for row in table["rows"]:
        cells = "".join(
            f"<td data-l=\"{esc(h)}\">{esc(c)}</td>"
            for h, c in zip(table["headers"], row)
        )
        if has_map:
            query = find_map_query(maps, row)
            if query:
                cells += (
                    f"<td data-l=\"地図\"><a class=\"map-link\" "
                    f"href=\"{esc(maps_url(query))}\" target=\"_blank\" "
                    f"rel=\"noopener\">地図で見る</a></td>"
                )
            else:
                cells += "<td data-l=\"地図\">—</td>"
        rows += f"<tr>{cells}</tr>\n"
    # 見出しは <caption> にしない。モバイルで表を display:block 化すると
    # caption が幅を失い1文字ずつ縦に折り返されるため、表の外の見出しにする。
    return (
        f"<h2 class=\"table-title\">{esc(table['caption'])}</h2>\n"
        f"<div class=\"table-scroll\"><table>\n"
        f"<thead><tr>{headers_html}</tr></thead>\n<tbody>\n{rows}</tbody>\n</table></div>\n"
    )


def render_map_block(page):
    """記事の主役の場所（ニュース記事の店など）への地図リンク。"""
    main_map = page.get("main_map")
    if not main_map:
        return ""
    return (
        f"<p class=\"map-block\"><a class=\"map-link\" "
        f"href=\"{esc(maps_url(main_map['query']))}\" target=\"_blank\" "
        f"rel=\"noopener\">{esc(main_map['label'])}</a></p>\n"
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
    out = out.replace("{{map_block}}", render_map_block(page))
    out = out.replace("{{photo_block}}", render_photo(page))
    out = out.replace(
        "{{intro_block}}", f"<p>{esc(page['intro'])}</p>\n" if page.get("intro") else ""
    )
    out = out.replace(
        "{{table_block}}", render_table(page.get("table"), page.get("maps"))
    )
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
    # check_date は YYYY-MM-DD 形式。日付バッジ用に月・日だけ取り出す。
    try:
        _y, m, d = check_date.split("-")
    except ValueError:
        m, d = "", ""

    def news_card(p):
        return (
            f"<li class=\"news-card\">\n"
            f"<div class=\"date-badge\"><span class=\"d\">{esc(d)}</span>"
            f"<span class=\"m\">{esc(m)}月</span></div>\n"
            f"<div class=\"body\">\n"
            f"<p class=\"chips\"><span class=\"chip chip--area\">{esc(p['area'])}</span>"
            f"<span class=\"chip chip--genre\">{esc(p['genre'])}</span>"
            f"<span class=\"chip chip--type\">{esc(p['type_label'])}</span></p>\n"
            f"<h3><a href=\"pages/{esc(p['slug'])}.html\">{esc(p['title'])}</a></h3>\n"
            f"<p class=\"meta\">{esc(check_date)}確認</p>\n"
            f"</div></li>\n"
        )

    def guide_card(p):
        if p.get("photo"):
            thumb = (
                f"<p class=\"thumb\"><img src=\"assets/{esc(p['photo'])}\" "
                f"alt=\"{esc(p.get('photo_alt', ''))}\" loading=\"lazy\"></p>\n"
            )
        else:
            thumb = (
                f"<p class=\"thumb thumb--none\">{esc(p['area'])}</p>\n"
            )
        excerpt = p["conclusion"][:72]
        if len(p["conclusion"]) > 72:
            excerpt += "…"
        return (
            f"<li class=\"card\">\n{thumb}"
            f"<div class=\"body\">\n"
            f"<p class=\"chips\"><span class=\"chip chip--area\">{esc(p['area'])}</span>"
            f"<span class=\"chip chip--genre\">{esc(p['genre'])}</span>"
            f"<span class=\"chip chip--type\">{esc(p['type_label'])}</span></p>\n"
            f"<h3><a href=\"pages/{esc(p['slug'])}.html\">{esc(p['title'])}</a></h3>\n"
            f"<p class=\"excerpt\">{esc(excerpt)}</p>\n"
            f"<p class=\"meta\">{esc(check_date)}確認</p>\n"
            f"</div></li>\n"
        )

    news_items = "".join(news_card(p) for p in news)
    guide_items = "".join(guide_card(p) for p in guides)
    return f"""<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>埼玉ローカルガイド — 埼玉の今と、週末の行き先が分かるサイト</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Shippori+Mincho+B1:wght@500;600&family=Zen+Kaku+Gothic+New:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="site-header"><div class="in">
<p class="brand"><a href="index.html">埼玉ローカルガイド</a></p>
<p class="tagline">埼玉の今と、週末の行き先が分かるサイト</p>
<ul class="nav-chips">
<li><a href="pages/omiya-open-close.html">開店・閉店</a></li>
<li><a href="pages/kawagoe-iekei.html">ラーメン</a></li>
<li><a href="pages/kawagoe-event.html">イベント</a></li>
<li><a href="pages/kawagoe-free.html">無料・穴場</a></li>
</ul>
</div></header>
<main class="wrap">
<div class="hero">
<p class="eyebrow">Saitama Local Guide</p>
<h1>埼玉の今と、週末の行き先が分かるサイト</h1>
<p>{esc(check_date)}確認。ニュースは週1本、まとめは月2本のペースで更新します。</p>
<div class="rule"></div>
</div>
<div class="section-head"><h2>今週の新着</h2><span class="note">開店・閉店のニュース</span></div>
<ul class="news-list">
{news_items}</ul>
<div class="section-head"><h2>人気のまとめ</h2><span class="note">週末の行き先・選び方</span></div>
<ul class="cards">
{guide_items}</ul>
<footer class="site-footer">
<p>出典・確認日は各記事に記載しています。</p>
</footer>
</main>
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
        "style": "style.css",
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
