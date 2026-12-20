#!/usr/bin/env python3
"""公開用ステージングを組み立てる。

- site-mass-production/ の生成物を ~/workspace/digital-products/site-mass-production-publish/ へ写す。
- 写真はローカル assets/*.jpg を使わず、Wikimedia Commons 原本へのリンク
  (Special:FilePath) に書き換える。MCP の push ではバイナリを送れないため。
- template.html の {{ }} はテンプレートのものなので置換チェックの対象外。
- 秩父鉄道の出典 URL (…/assets/newsrelease/…) は外部の正規 URL なので残す。
"""
import os
import re
import shutil
import sys

SRC = os.path.dirname(os.path.abspath(__file__))
STAGE = os.path.expanduser(
    "~/workspace/digital-products/site-mass-production-publish"
)

PHOTO = {
    "kawagoe.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Kawagoe_Toki_no_Kane_1.jpg",
    "railway.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/%E9%89%84%E9%81%93%E5%8D%9A%E7%89%A9%E9%A4%A8(%E5%A4%A7%E5%AE%AE).jpg",
    "hikawa.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Hikawa-jinja_(Saitama),_roumon.jpg",
    "nagatoro.jpg": "https://commons.wikimedia.org/wiki/Special:FilePath/Schist_Terraces_Tatami_Stones_%E9%95%B7%E7%80%9E(%E3%81%AA%E3%81%8C%E3%81%A8%E3%82%8D)%E5%B2%A9%E7%95%B3(%E3%81%84%E3%82%8F%E3%81%A0%E3%81%9F%E3%81%BF)_(3186192172).jpg",
}


def rewrite_html(text):
    for name, url in PHOTO.items():
        text = text.replace("../assets/" + name, url)
        text = text.replace("assets/" + name, url)
    return text


def main():
    if os.path.exists(STAGE):
        shutil.rmtree(STAGE)
    os.makedirs(os.path.join(STAGE, "pages"))
    os.makedirs(os.path.join(STAGE, "assets"))

    for f in [
        "index.html", "style.css", "template.html", "data.json", "generate.py",
        "README.md", "generation-log.md", "generation-log.json",
        "build-publish.py",
    ]:
        p = os.path.join(SRC, f)
        text = open(p, encoding="utf-8").read()
        if f.endswith(".html") and f != "template.html":
            text = rewrite_html(text)
        open(os.path.join(STAGE, f), "w", encoding="utf-8").write(text)

    for f in sorted(os.listdir(os.path.join(SRC, "pages"))):
        text = open(os.path.join(SRC, "pages", f), encoding="utf-8").read()
        open(os.path.join(STAGE, "pages", f), "w", encoding="utf-8").write(
            rewrite_html(text)
        )

    shutil.copy(
        os.path.join(SRC, "assets", "photo-credits.txt"),
        os.path.join(STAGE, "assets", "photo-credits.txt"),
    )
    open(os.path.join(STAGE, ".nojekyll"), "w").write("")

    total = 0
    for root, _, files in os.walk(STAGE):
        for f in files:
            p = os.path.join(root, f)
            rel = os.path.relpath(p, STAGE)
            data = open(p, "rb").read()
            data.decode("utf-8")  # UTF-8 でなければ例外
            total += len(data)
            if rel.endswith(".html") and rel != "template.html":
                t = data.decode("utf-8")
                assert "{{" not in t, f"placeholder left in {rel}"
                assert not re.search(r'(src|href)="(../)?assets/', t), (
                    f"local asset ref left in {rel}"
                )
                assert "Muse" not in t and "インストール" not in t, (
                    f"stray text in {rel}"
                )
    paths = []
    for root, _, files in os.walk(STAGE):
        for f in files:
            paths.append(os.path.relpath(os.path.join(root, f), STAGE))
    paths.sort()
    with open("/tmp/saitama-redesign-manifest.paths", "wb") as mf:
        for p in paths:
            mf.write(p.encode("utf-8") + b"\x00")
    print(f"staging OK: {len(paths)} files, {total} bytes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
