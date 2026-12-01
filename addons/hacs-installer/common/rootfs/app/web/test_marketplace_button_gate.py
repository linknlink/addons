#!/usr/bin/env python3
"""Marketplace gate must keep Install HACS disabled, including after idle sync."""

import unittest
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined

TEMPLATE_DIR = Path(__file__).resolve().parent / "templates"
MSG = (
    "This Home Assistant version includes Marketplace. "
    "Please install or manage integrations in Settings > Marketplace. "
    "HACS is not available for this version."
)


def render_index(*, installed: bool, marketplace_blocked: bool) -> str:
    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)), undefined=StrictUndefined, autoescape=True)
    return env.get_template("index.html").render(
        installed=installed,
        target_path="/linknlink/homeassistant/config/custom_components/hacs",
        marketplace_blocked=marketplace_blocked,
        marketplace_message=MSG,
    )


class MarketplaceButtonGateTests(unittest.TestCase):
    def test_template_sync_keeps_install_disabled_when_blocked(self):
        src = (TEMPLATE_DIR / "index.html").read_text(encoding="utf-8")
        self.assertIn("let marketplaceBlocked = {{ 'true' if marketplace_blocked else 'false' }};", src)
        self.assertIn(
            "document.getElementById('install-btn').disabled = isBusy || marketplaceBlocked;",
            src,
        )
        self.assertNotIn(
            "document.getElementById('install-btn').disabled = isBusy;",
            src,
        )
        self.assertIn("if (op === 'install' && marketplaceBlocked)", src)
        self.assertIn("if (marketplaceBlocked) {\n                installBtn.onclick = null;", src)

    def test_blocked_render_disables_install_and_exposes_js_flag(self):
        html = render_index(installed=False, marketplace_blocked=True)
        self.assertIn("let marketplaceBlocked = true;", html)
        self.assertIn("isBusy || marketplaceBlocked", html)
        self.assertIn('id="install-btn"', html)
        # Server-rendered button is disabled and has no install onclick.
        install = html.split('id="install-btn"', 1)[1].split("</button>", 1)[0]
        self.assertIn("disabled", install)
        self.assertNotIn("startOperation('install')", install)
        self.assertIn("Use Marketplace instead of HACS", html)
        self.assertIn("HACS is not available for this version.", html)
        self.assertIn("Settings &gt; Marketplace", html)

    def test_unblocked_render_allows_install_when_idle(self):
        html = render_index(installed=False, marketplace_blocked=False)
        self.assertIn("let marketplaceBlocked = false;", html)
        self.assertIn("isBusy || marketplaceBlocked", html)
        install = html.split('id="install-btn"', 1)[1].split("</button>", 1)[0]
        self.assertNotIn("disabled", install)
        self.assertIn("startOperation(", install)
        self.assertNotIn("Use Marketplace instead of HACS", html)

    def test_blocked_reinstall_stays_disabled_without_onclick(self):
        html = render_index(installed=True, marketplace_blocked=True)
        install = html.split('id="install-btn"', 1)[1].split("</button>", 1)[0]
        self.assertIn("disabled", install)
        self.assertIn("Reinstall", install)
        self.assertNotIn("startOperation('install')", install)


if __name__ == "__main__":
    unittest.main()
