import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

from devkit.tutorial_pages import Course, course  # noqa: E402  # pyright: ignore[reportMissingImports]

LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
IMAGE = re.compile(r"```\{image\} (\S+)")


def _course() -> Course:
    """The course with the settings of ``docs/conf.py``."""
    return course(ROOT / "docs", scripts_first=False, keep_missing_links=True,
                  skip=["__pycache__", ".ipynb_checkpoints", "output", "outputs"])


def test_every_lesson_becomes_a_page_with_working_links(tmp_path: Path) -> None:
    tool = _course()
    tool.generate(tmp_path)
    readmes = [path for path in (ROOT / "tutorial").rglob("README.md")
               if not set(tool.skip) & set(path.parent.relative_to(ROOT / "tutorial").parts)]
    pages = sorted(tmp_path.rglob("index.md"))
    assert len(pages) == len(readmes)
    for page in pages:
        text = page.read_text(encoding="utf-8")
        assert "<img " not in text, page
        for target in LINK.findall(text):
            if target.startswith(("http", "#")):
                continue
            assert (page.parent / target.partition("#")[0]).exists(), (page, target)
        for image in IMAGE.findall(text):
            assert (page.parent / image).exists(), (page, image)


def test_unchanged_pages_are_not_rewritten(tmp_path: Path) -> None:
    tool = _course()
    tool.generate(tmp_path)
    page = tmp_path / "01_basics" / "index.md"
    before = page.stat().st_mtime_ns
    (tmp_path / "stale.md").write_text("gone", encoding="utf-8")
    tool.generate(tmp_path)
    assert page.stat().st_mtime_ns == before
    assert not (tmp_path / "stale.md").exists()
