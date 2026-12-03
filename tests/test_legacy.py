"""Keep destination routes and non-HTML compatibility assets intact."""
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest import TestCase

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from stage_site import stage_redirects


class LegacySiteTest(TestCase):
    def test_redirects_preserve_routes_and_leave_package_files(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            for name in ("download/index.html", "index.html", "wiki/agent-desktops.html",
                         "mirror/stable/arche.db", "news/feed.xml"):
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("original")
            stage_redirects(root)
            for name, target in (("download/index.html", "download/"),
                                 ("index.html", ""), ("wiki/agent-desktops.html", "wiki/agent-desktops.html"),
                                 ("404.html", "")):
                content = (root / name).read_text()
                self.assertIn(f'rel="canonical" href="https://archelinux.github.io/{target}"', content)
                self.assertIn("location.search + location.hash", content)
            for name in ("mirror/stable/arche.db", "news/feed.xml"):
                self.assertEqual((root / name).read_text(), "original")
