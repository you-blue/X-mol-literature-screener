"""
翻译模块 — 将中文关键词翻译为英文，便于学术数据库检索
Translation module — translates Chinese keywords to English for academic search
"""

import os
import json
import re

# ---- Config ----
TRANSLATOR_BACKEND = "youdao"
_CACHE_PATH = os.path.join("C:\\Users\\Public", ".xmol-screener",
                           "translation_cache.json")

_cache = {}
if os.path.exists(_CACHE_PATH):
    try:
        with open(_CACHE_PATH, "r", encoding="utf-8") as f:
            _cache = json.load(f)
    except (json.JSONDecodeError, OSError):
        _cache = {}

_translator = None
_translator_available = True


def _get_translator():
    global _translator, _translator_available
    if _translator is not None:
        return _translator
    if not _translator_available:
        return None
    try:
        import translators as ts
        _translator = ts
        return _translator
    except ImportError:
        _translator_available = False
        return None


def _has_chinese(text):
    """Check if text contains Chinese characters."""
    return bool(re.search(r'[一-鿿]', text))


def translate(text, source="zh", target="en"):
    """Translate text, with local cache."""
    if not text or not text.strip():
        return text

    cache_key = f"{source}:{target}:{text.strip()[:200]}"
    if cache_key in _cache:
        return _cache[cache_key]

    try:
        ts = _get_translator()
        if ts is None:
            _cache[cache_key] = text
            return text
        result = ts.translate_text(
            text,
            translator=TRANSLATOR_BACKEND,
            from_lang=source,
            to_lang=target,
        )
        _cache[cache_key] = result
        return result
    except Exception:
        _cache[cache_key] = text
        return text


def translate_keywords(keywords):
    """
    Translate a list of keywords: Chinese → English, English kept as-is.
    Returns a list of English keywords.
    """
    if not keywords:
        return keywords

    result = []
    for kw in keywords:
        kw = kw.strip()
        if not kw:
            continue
        if _has_chinese(kw):
            translated = translate(kw, source="zh", target="en")
            if translated and translated != kw:
                result.append(translated.strip())
            else:
                result.append(kw)
        else:
            result.append(kw)
    return result


def save_cache():
    """Persist translation cache to disk."""
    try:
        os.makedirs(os.path.dirname(_CACHE_PATH), exist_ok=True)
        with open(_CACHE_PATH, "w", encoding="utf-8") as f:
            json.dump(_cache, f, ensure_ascii=False, indent=2)
    except OSError:
        pass
