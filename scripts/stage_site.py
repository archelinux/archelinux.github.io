"""Stage canonical Pages files or their legacy redirects."""
import argparse
from html import escape
import json
from pathlib import Path
import shutil
from urllib.parse import quote

from release_feed import SITE

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_PATHS = ("index.html", "llms.txt", "style.css", "assets", "community", "docs",
                "download", "issues", "news", "packages", "wiki", "LICENSE")


def redirect_page(destination):
    href = escape(destination, quote=True)
    target = json.dumps(destination)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Archelinux has moved</title>
<link rel="canonical" href="{href}">
<script>location.replace({target} + location.search + location.hash)</script>
<meta http-equiv="refresh" content="0;url={href}">
</head>
<body>
<p>Open this page on <a href="{href}">the Archelinux website</a>.</p>
</body>
</html>
"""


def stage_redirects(root):
    for path in root.rglob("*.html"):
        relative = path.relative_to(root).as_posix()
        if path.name == "index.html":
            relative = relative.removesuffix("index.html")
        path.write_text(redirect_page(SITE + quote(relative)), encoding="utf-8")
    (root / "404.html").write_text(redirect_page(SITE), encoding="utf-8")


def stage_site(root, legacy=False):
    root.mkdir()
    for name in PUBLIC_PATHS:
        source = ROOT / name
        if source.is_dir():
            shutil.copytree(source, root / name)
        else:
            shutil.copyfile(source, root / name)
    if legacy:
        stage_redirects(root)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--legacy", action="store_true")
    args = parser.parse_args()
    stage_site(args.root, args.legacy)
