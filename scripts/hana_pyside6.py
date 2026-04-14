#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import re
import sys
from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtWebEngineCore import QWebEngineSettings
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QVBoxLayout, QWidget

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCENES_CURRENT_DIR = PROJECT_ROOT / "scenes" / "current"


def default_source_name(search_dir: Path) -> str:
    preferred = ("test.devtools", "未命名.devtools")
    for name in preferred:
        if (search_dir / name).exists():
            return name

    any_devtools = sorted(search_dir.glob("*.devtools"))
    if any_devtools:
        return any_devtools[0].name
    return "test.devtools"


def resolve_source_path(source_arg: str) -> Path:
    source = Path(source_arg).expanduser()
    if source.is_absolute():
        return source

    candidates = (
        (Path.cwd() / source).resolve(),
        (PROJECT_ROOT / source).resolve(),
        (SCENES_CURRENT_DIR / source).resolve(),
    )
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return candidates[0]


def sha1_text(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def strip_spline_watermark(html: str) -> str:
    # Remove watermark DOM block.
    result = re.sub(
        r"\n\s*<a class=\"spline-watermark\"[\s\S]*?</a>\s*\n",
        "\n",
        html,
        count=1,
    )

    # Remove watermark styles when present.
    selectors = (
        r"\.spline-watermark",
        r"\.spline-watermark span",
        r"\.spline-watermark svg",
        r"\.spline-watermark:hover",
    )
    for selector in selectors:
        pattern = rf"\n\s*{selector}\s*\{{[\s\S]*?\}}\s*"
        result = re.sub(pattern, "\n", result, count=1)

    return result


def ensure_html_from_devtools(devtools_path: Path) -> Path:
    if not devtools_path.exists():
        raise FileNotFoundError(f"File not found: {devtools_path}")

    source = devtools_path.read_text(encoding="utf-8")
    sanitized = strip_spline_watermark(source)
    html_path = devtools_path.with_suffix(".html")

    write_needed = True
    if html_path.exists():
        existing = html_path.read_text(encoding="utf-8")
        write_needed = sha1_text(existing) != sha1_text(sanitized)

    if write_needed:
        html_path.write_text(sanitized, encoding="utf-8")

    return html_path


class HanaWebWindow(QMainWindow):
    def __init__(self, html_path: Path) -> None:
        super().__init__()
        self.setWindowTitle("Spline Hana Prototype (PySide6)")
        self.resize(1280, 800)

        self.view = QWebEngineView(self)
        settings = self.view.settings()
        settings.setAttribute(QWebEngineSettings.JavascriptEnabled, True)
        settings.setAttribute(QWebEngineSettings.LocalContentCanAccessFileUrls, True)
        settings.setAttribute(QWebEngineSettings.LocalContentCanAccessRemoteUrls, True)
        settings.setAttribute(QWebEngineSettings.WebGLEnabled, True)
        settings.setAttribute(QWebEngineSettings.Accelerated2dCanvasEnabled, True)

        self.setCentralWidget(self.view)
        self.view.load(QUrl.fromLocalFile(str(html_path.resolve())))


class ErrorWindow(QMainWindow):
    def __init__(self, message: str) -> None:
        super().__init__()
        self.setWindowTitle("Hana Loader Error")
        self.resize(760, 220)
        root = QWidget(self)
        layout = QVBoxLayout(root)
        label = QLabel(message, root)
        label.setWordWrap(True)
        label.setStyleSheet("font: 14px 'Avenir Next'; padding: 12px;")
        layout.addWidget(label)
        self.setCentralWidget(root)


def parse_args() -> argparse.Namespace:
    default_source = str((SCENES_CURRENT_DIR / default_source_name(SCENES_CURRENT_DIR)).resolve())
    parser = argparse.ArgumentParser(
        description="Load a Spline/Hana .devtools export in a PySide6 WebEngine window."
    )
    parser.add_argument(
        "--source",
        default=default_source,
        help=f"Path to .devtools file (default: {default_source}).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    source = resolve_source_path(args.source)

    app = QApplication(sys.argv)
    try:
        html_path = ensure_html_from_devtools(source)
        window = HanaWebWindow(html_path)
    except Exception as exc:
        window = ErrorWindow(
            "Unable to load the prototype.\n\n"
            f"Detail: {exc}\n\n"
            "Make sure the .devtools file and hana.wasm are in the same folder."
        )

    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
