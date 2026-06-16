"""
i18n.py - Lightweight internationalization for Test Case Manager

Usage:
    from i18n import t, i18n

    # Translate a key
    label = t("login.title")

    # With placeholders
    msg = t("welcome.user", name="Alice")   # "Welcome, Alice!"

    # Switch language at runtime
    i18n.set_lang("ru")
"""

import json
import os
import sys as _sys_module


class I18n:
    """Singleton translation manager."""

    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._ready = False
        return cls._instance

    def _init(self):
        self.translations: dict = {}
        self.current_lang: str = "en"
        self.fallback_lang: str = "en"
        self._fallback: dict = {}
        # Resolve locale dir: next to __file__ in dev, inside _MEIPASS when frozen
        if getattr(_sys_module, "frozen", False):
            self.locales_dir = _sys_module._MEIPASS
        else:
            self.locales_dir = os.path.dirname(os.path.abspath(__file__))
        self._listeners: list = []
        self._ready = True

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def set_lang(self, lang: str) -> bool:
        """Load a language. Returns True on success."""
        if not self._ready:
            self._init()

        path = os.path.join(self.locales_dir, f"{lang}.json")
        if not os.path.exists(path):
            print(f"[i18n] Language file not found: {path}")
            return False

        with open(path, "r", encoding="utf-8") as f:
            self.translations = json.load(f)

        self.current_lang = lang

        # Load fallback (English) separately so missing keys still work
        if lang != self.fallback_lang:
            fb_path = os.path.join(self.locales_dir, f"{self.fallback_lang}.json")
            if os.path.exists(fb_path):
                with open(fb_path, "r", encoding="utf-8") as f:
                    self._fallback = json.load(f)
        else:
            self._fallback = self.translations

        # Notify all registered listeners (e.g. widgets that need to redraw)
        for cb in self._listeners:
            try:
                cb(lang)
            except Exception:
                pass

        return True

    def t(self, key: str, **kwargs) -> str:
        """
        Translate a dot-separated key, e.g. t("login.button").
        Falls back to English, then to the raw key itself.
        kwargs are used for format placeholders: t("welcome", name="Ana")
        """
        if not self._ready:
            self._init()

        value = self._resolve(key, self.translations)
        if value is None:
            value = self._resolve(key, self._fallback)
        if value is None:
            value = key  # last resort: return the key itself

        if kwargs and isinstance(value, str):
            try:
                value = value.format(**kwargs)
            except KeyError:
                pass  # broken placeholder — still return untouched string

        return value

    def on_lang_change(self, callback):
        """Register a callable that fires when the language changes."""
        self._listeners.append(callback)

    def available_langs(self) -> list[str]:
        """Return list of language codes that have a .json file."""
        if not os.path.isdir(self.locales_dir):
            return ["en"]

        # Only pick up locale files — skip known non-locale JSON files
        skip = {"turso_config", "ai_config"}
        results = []
        for f in os.listdir(self.locales_dir):
            if f.endswith(".json") and f[:-5] not in skip:
                # Quick sanity check: must be a dict with at least one section
                try:
                    with open(os.path.join(self.locales_dir, f), encoding="utf-8") as fh:
                        data = json.load(fh)
                    if isinstance(data, dict) and any(isinstance(v, dict) for v in data.values()):
                        results.append(f[:-5])
                except Exception:
                    pass
        return sorted(results)

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _resolve(self, key: str, data: dict):
        """Walk dot-separated key through nested dict."""
        parts = key.split(".")
        node = data
        for part in parts:
            if isinstance(node, dict) and part in node:
                node = node[part]
            else:
                return None
        return node if isinstance(node, str) else None


# ── Module-level singletons ────────────────────────────────────────────
i18n = I18n()
i18n._init()
i18n.set_lang("en")   # default language

# Shorthand alias used throughout the app
t = i18n.t