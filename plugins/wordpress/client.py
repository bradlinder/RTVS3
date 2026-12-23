"""WordPress Plugin — Client, Credential Storage, and Upload Engine.

Contains WordPress REST API communication, keyring storage with fallback encryption,
settings dialog, and media/post upload execution.
"""
from __future__ import annotations

import html
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

from prs_shared import (
    INTERNAL_APP_ID,
    PROJECT_VERSION,
    QSettings,
    ffmpeg_path,
    format_time,
    safe_filename,
)

from PySide6.QtCore import Qt, QThread
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)


def _get_keyring():
    """Safely return keyring module if available."""
    try:
        import keyring
        return keyring
    except Exception:
        return None


def _local_iso_to_gmt_iso(date_str: str | None) -> Optional[str]:
    """Convert an ISO-8601 local (or timezone-aware) timestamp to UTC ISO-8601.

    WordPress REST API requires ``date_gmt`` alongside ``date`` for draft posts;
    otherwise WordPress leaves ``post_date_gmt`` unset and overwrites the draft's
    assigned date with the current date/time upon publishing.
    """
    raw = str(date_str or "").strip()
    if not raw:
        return None
    try:
        norm = raw[:-1] + "+00:00" if raw.endswith(("Z", "z")) else raw
        dt = datetime.fromisoformat(norm)
        if dt.tzinfo is None:
            local_tz = datetime.now().astimezone().tzinfo
            dt = dt.replace(tzinfo=local_tz)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    except Exception:
        return None


def _get_wp_fallback_cipher():
    """Best-effort symmetric cipher bound to this machine, used only for
    the QSettings fallback when no system keyring service is available.
    """
    try:
        import base64
        import hashlib
        import platform
        from cryptography.fernet import Fernet

        host_salt = f"{platform.node()}|{INTERNAL_APP_ID}|rtvs-wp-fallback".encode("utf-8")
        key = base64.urlsafe_b64encode(hashlib.sha256(host_salt).digest())
        return Fernet(key)
    except Exception:
        return None


def _get_wp_password(username: str) -> str:
    """Retrieve the stored WordPress application password."""
    if not username:
        return ""
    kr = _get_keyring()
    if kr is not None:
        try:
            pwd = kr.get_password(INTERNAL_APP_ID, f"wp_{username}")
            if pwd:
                return pwd
        except Exception:
            pass
    settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
    raw = str(settings.value(f"wp_pass_{username}", "") or "")
    if not raw:
        return ""
    is_encrypted = str(settings.value(f"wp_pass_{username}_enc", "")).lower() in {"1", "true", "yes"}
    if not is_encrypted:
        return raw
    cipher = _get_wp_fallback_cipher()
    if cipher is None:
        return ""
    try:
        return cipher.decrypt(raw.encode("ascii")).decode("utf-8")
    except Exception:
        return ""


def _set_wp_password(username: str, password: str) -> bool:
    """Store the WordPress application password securely.

    Returns True if it was saved to the system keyring, False if it fell
    back to (encrypted, where possible) local storage.
    """
    if not username:
        return False
    kr = _get_keyring()
    saved_in_keyring = False
    if kr is not None:
        try:
            kr.set_password(INTERNAL_APP_ID, f"wp_{username}", password)
            saved_in_keyring = True
        except Exception:
            pass
    settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
    if not saved_in_keyring:
        cipher = _get_wp_fallback_cipher()
        if cipher is not None:
            try:
                token = cipher.encrypt(password.encode("utf-8")).decode("ascii")
                settings.setValue(f"wp_pass_{username}", token)
                settings.setValue(f"wp_pass_{username}_enc", True)
            except Exception:
                settings.setValue(f"wp_pass_{username}", password)
                settings.setValue(f"wp_pass_{username}_enc", False)
        else:
            settings.setValue(f"wp_pass_{username}", password)
            settings.setValue(f"wp_pass_{username}_enc", False)
    else:
        # Clear fallback if saved in keyring
        settings.remove(f"wp_pass_{username}")
        settings.remove(f"wp_pass_{username}_enc")
    return saved_in_keyring


def format_rich_text_to_html(
    text: str | list,
    auto_link_urls: bool = True,
    main_window: Any = None,
) -> str:
    """Format rich text, Markdown hyperlinks, and URLs into safe HTML for WordPress posts.

    If a list of segment dictionaries is passed, formats the segments into standard
    Gutenberg paragraph blocks (<!-- wp:paragraph -->...<!-- /wp:paragraph -->) with
    speaker turn prefixes.
    """
    if not text:
        return ""

    if isinstance(text, list):
        segments = text
        if not segments:
            return ""
        if main_window and hasattr(main_window, "build_story_blocks") and callable(main_window.build_story_blocks):
            blocks = main_window.build_story_blocks(segments)
        else:
            blocks = _group_segments_into_paragraphs(segments)

        html_blocks = []
        last_speaker = None
        for block in blocks:
            spk = (block.get("speaker") or "").strip()
            raw_p = (block.get("text") or "").strip()
            if not raw_p:
                continue
            clean_p = " ".join(raw_p.split())
            if not clean_p:
                continue
            is_change = block.get("is_speaker_change", (spk != last_speaker))
            prefix = f"<strong>{html.escape(spk)}:</strong> " if (spk and is_change and spk != last_speaker) else ""
            if spk:
                last_speaker = spk
            formatted_text = format_rich_text_to_html(clean_p, auto_link_urls=auto_link_urls)
            html_blocks.append(f"<!-- wp:paragraph -->\n<p>{prefix}{formatted_text}</p>\n<!-- /wp:paragraph -->")
        return "\n\n".join(html_blocks)

    tokens: list[str] = []

    def save_token(tag_html: str) -> str:
        idx = len(tokens)
        tokens.append(tag_html)
        return f"__RTVS_TOKEN_{idx}__"

    # 1. Match and protect existing valid <a> tags
    def replace_existing_a(match: re.Match) -> str:
        raw_tag = match.group(0)
        href_match = re.search(r'href=[\'"]([^\'"]+)[\'"]', raw_tag, re.IGNORECASE)
        if href_match:
            href = href_match.group(1).strip()
            if not href.startswith(("http://", "https://", "mailto:", "/", "#")):
                return html.escape(raw_tag)
        return save_token(raw_tag)

    processed = re.sub(r"<a\b[^>]*>.*?</a>", replace_existing_a, text, flags=re.IGNORECASE | re.DOTALL)

    # 2. Match and convert Markdown links: [text](url)
    def replace_md_link(match: re.Match) -> str:
        link_text = match.group(1)
        url = match.group(2).strip()
        if not url.startswith(("http://", "https://", "mailto:", "/", "#")):
            url = f"https://{url}"
        safe_url = html.escape(url, quote=True)
        safe_text = html.escape(link_text)
        tag = f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer">{safe_text}</a>'
        return save_token(tag)

    processed = re.sub(r'\[([^\]\n]+)\]\((https?://[^\s\)]+|[^\s\)]+)\)', replace_md_link, processed)

    # 3. Escape general HTML in the remaining text
    processed = html.escape(processed)

    # 4. Convert basic markdown bold and italic
    processed = re.sub(r"\*\*([^\*\n]+)\*\*", r"<strong>\1</strong>", processed)
    processed = re.sub(r"\*([^\*\n]+)\*", r"<em>\1</em>", processed)

    # 5. Auto-link bare URLs (not already tokenized)
    if auto_link_urls:
        def replace_bare_url(match: re.Match) -> str:
            url = match.group(0)
            trailing = ""
            while url and url[-1] in ".,;:!?)'\"":
                trailing = url[-1] + trailing
                url = url[:-1]
            if not url:
                return trailing
            safe_url = html.escape(url, quote=True)
            tag = f'<a href="{safe_url}" target="_blank" rel="noopener noreferrer">{safe_url}</a>'
            return save_token(tag) + trailing

        processed = re.sub(r'https?://[^\s<>"\'`]+', replace_bare_url, processed)

    # 6. Restore protected tokens
    for idx, tok in enumerate(tokens):
        processed = processed.replace(f"__RTVS_TOKEN_{idx}__", tok)

    return processed


def format_parent_episode_notice(
    episode_title: str,
    episode_url: str,
    template: str = "",
) -> str:
    """Format the parent episode notice block to inject into a story post."""
    if not episode_title and not episode_url:
        return ""

    clean_title = episode_title or "Full Episode"
    clean_url = episode_url or "#"
    link_html = f'<a href="{html.escape(clean_url, quote=True)}" target="_blank" rel="noopener noreferrer">{html.escape(clean_title)}</a>'

    if template:
        notice_text = template
        notice_text = notice_text.replace("{episode_link}", link_html)
        notice_text = notice_text.replace("{episode_title}", html.escape(clean_title))
        notice_text = notice_text.replace("{episode_url}", html.escape(clean_url, quote=True))
        notice_text = notice_text.replace("{title}", html.escape(clean_title))
        notice_text = notice_text.replace("{url}", html.escape(clean_url, quote=True))

        if "{episode_link}" not in template and "<a" not in notice_text:
            notice_html = format_rich_text_to_html(notice_text)
        else:
            notice_html = notice_text
    else:
        notice_html = f"This story was broadcast as part of {link_html}."

    safe_btn_url = html.escape(clean_url, quote=True)
    return (
        f'<!-- wp:html -->\n'
        f'<div class="rtvs-parent-episode-notice" style="margin: 20px 0 28px 0; padding: 16px 20px; background: rgba(128, 128, 128, 0.03); border: 1px solid rgba(128, 128, 128, 0.14); border-radius: 8px; display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 12px;">\n'
        f'  <div>\n'
        f'    <div style="font-size: 0.75em; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; opacity: 0.6; margin-bottom: 4px;">Full Episode</div>\n'
        f'    <div style="font-weight: 500;">{notice_html}</div>\n'
        f'  </div>\n'
        f'  <a href="{safe_btn_url}" target="_blank" rel="noopener noreferrer" style="display: inline-block; padding: 7px 14px; border: 1px solid rgba(128, 128, 128, 0.28); border-radius: 6px; font-weight: 600; font-size: 0.88em; text-decoration: none; white-space: nowrap;">Listen to Full Episode &rarr;</a>\n'
        f'</div>\n<!-- /wp:html -->'
    )


def build_episode_stories_toc(stories: list[dict]) -> str:
    """Build a soft card Gutenberg Table of Contents block listing all stories in the episode."""
    if not stories:
        return ""

    items_html = []
    total = len(stories)
    for i, st in enumerate(stories):
        title = html.escape(st.get("title") or "Story")
        link = st.get("link") or ""
        start = st.get("start")
        end = st.get("end")

        time_label = ""
        if start is not None and end is not None:
            time_label = f"{format_time(start, include_millis=False)} – {format_time(end, include_millis=False)}"
        elif start is not None:
            time_label = format_time(start, include_millis=False)

        if link:
            safe_link = html.escape(link, quote=True)
            link_item = f'<a href="{safe_link}" style="font-weight: 600; text-decoration: none;">{title}</a>'
        else:
            link_item = f'<span style="font-weight: 600;">{title}</span>'

        pill_html = (
            f'\n      <span style="flex-shrink: 0; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.78em; padding: 2px 8px; border-radius: 999px; background: rgba(128, 128, 128, 0.08); opacity: 0.8;">{time_label}</span>'
            if time_label else ""
        )
        li_style = (
            "display: flex; align-items: baseline; justify-content: space-between; gap: 12px; padding: 10px 0 2px 0;"
            if i == total - 1
            else "display: flex; align-items: baseline; justify-content: space-between; gap: 12px; padding: 10px 0; border-bottom: 1px solid rgba(128, 128, 128, 0.12);"
        )
        items_html.append(f'    <li style="{li_style}">\n      {link_item}{pill_html}\n    </li>')

    list_content = "\n".join(items_html)
    return (
        f'<!-- wp:html -->\n'
        f'<div class="rtvs-episode-stories-card" style="margin: 20px 0 28px 0; padding: 18px 22px; background: rgba(128, 128, 128, 0.03); border: 1px solid rgba(128, 128, 128, 0.14); border-radius: 8px;">\n'
        f'  <h3 class="wp-block-heading rtvs-episode-stories-heading" style="margin: 0 0 10px 0; font-size: 0.78em; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; opacity: 0.65;">Stories in this Episode</h3>\n'
        f'  <ul class="wp-block-list rtvs-episode-stories-list" style="list-style: none; margin: 0; padding: 0;">\n'
        f'{list_content}\n'
        f'  </ul>\n'
        f'</div>\n<!-- /wp:html -->'
    )


def generate_wp_excerpt(text: str, max_words: int = 55) -> str:
    """Generate a clean WordPress-style post excerpt from text (standard 55 words)."""
    if not text:
        return ""
    cleaned = re.sub(r"<[^>]+>", " ", text)
    cleaned = re.sub(r"\[[^\]]+\]", " ", cleaned)
    cleaned = re.sub(r"\b\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?\b", " ", cleaned)
    words = cleaned.split()
    if len(words) <= max_words:
        return " ".join(words)
    return " ".join(words[:max_words]) + "..."


def is_wp_auth_error(err: Any) -> bool:
    """Check if an error string or exception indicates an authentication or credential failure."""
    err_str = str(err or "").lower()
    auth_keywords = [
        "401", "403", "unauthorized", "forbidden", "authentication failed",
        "invalid username", "application password", "rest_cannot_access",
        "rest_forbidden", "incorrect password", "invalid site url", "invalid_username",
        "credentials",
    ]
    return any(k in err_str for k in auth_keywords)


class WordPressClient:
    """Client for WordPress REST API using Application Passwords."""

    def __init__(self, site_url: str, username: str, password: str):
        url = (site_url or "").strip().rstrip("/")
        if url and not url.startswith(("http://", "https://")):
            url = f"https://{url}"
        if url.endswith("/wp-json/wp/v2"):
            url = url[:-14]
        elif url.endswith("/wp-json"):
            url = url[:-8]
        self.site_url = url.rstrip("/")
        self.username = username
        self.password = password.strip()
        self.api_base = f"{self.site_url}/wp-json/wp/v2"
        self._canonical_base_discovered = False

    def is_configured(self) -> bool:
        """Return True if site_url, username, and password are all non-empty and non-placeholder."""
        return bool(
            self.site_url
            and self.username
            and self.password
            and self.site_url.lower() not in ("https://example.com", "http://example.com", "example.com")
        )

    def _get_auth(self):
        return (self.username, self.password)

    def _ensure_canonical_base(self) -> None:
        """Lazily run canonical base discovery once on the first network call (never in __init__)."""
        if not getattr(self, "_canonical_base_discovered", False):
            self._canonical_base_discovered = True
            self._discover_canonical_base()

    def _discover_canonical_base(self) -> None:
        """Pre-detect canonical site URL and REST base to prevent redirect failures without leaking credentials."""
        if os.environ.get("RTVS_TEST_MODE") or "example.com" in self.site_url.lower():
            return
        import requests
        import urllib.parse
        try:
            current_url = f"{self.site_url}/wp-json/wp/v2/"
            current_auth = self._get_auth()
            resp = None
            for _ in range(5):
                resp = requests.get(current_url, auth=current_auth, timeout=5, allow_redirects=False)
                if resp.status_code in (301, 302, 303, 307, 308) and "Location" in resp.headers:
                    next_url = resp.headers["Location"]
                    if not next_url.startswith(("http://", "https://")):
                        next_url = urllib.parse.urljoin(current_url, next_url)
                    if not self._is_safe_redirect(current_url, next_url):
                        current_auth = None
                    current_url = next_url
                    continue
                break
            if resp is not None and resp.status_code == 200 and current_url:
                base = current_url.rstrip("/")
                if base.endswith("/wp-json/wp/v2"):
                    self.api_base = base
                    self.site_url = base[:-14].rstrip("/")
        except Exception:
            pass

    def _is_safe_redirect(self, current_url: str, next_url: str) -> bool:
        """Verify redirect does not cross domains or downgrade from HTTPS to HTTP."""
        import urllib.parse
        parsed_cur = urllib.parse.urlparse(current_url)
        parsed_next = urllib.parse.urlparse(next_url)
        if parsed_cur.scheme == "https" and parsed_next.scheme == "http":
            return False
        if parsed_cur.netloc.lower() != parsed_next.netloc.lower():
            return False
        return True

    def _get_request(self, url: str, params: dict | None = None, headers: dict | None = None, timeout: int = 30) -> Any:
        """Issue an HTTP GET with manual redirect protection and authentication."""
        self._ensure_canonical_base()
        import requests
        import urllib.parse
        current_url = url
        req_headers = dict(headers or {})
        req_headers["Accept"] = "application/json"
        current_params = params

        current_auth = self._get_auth()
        for _ in range(5):
            resp = requests.get(
                current_url,
                auth=current_auth,
                params=current_params,
                headers=req_headers,
                timeout=timeout,
                allow_redirects=False,
            )
            if resp.status_code in (301, 302, 303, 307, 308) and "Location" in resp.headers:
                next_url = resp.headers["Location"]
                if not next_url.startswith(("http://", "https://")):
                    next_url = urllib.parse.urljoin(current_url, next_url)
                if not self._is_safe_redirect(current_url, next_url):
                    current_auth = None
                parsed_next = urllib.parse.urlparse(next_url)
                if parsed_next.query:
                    current_params = None
                current_url = next_url
                continue
            return resp
        return resp

    def _post_request(self, url: str, json_data: dict | None = None, headers: dict | None = None, timeout: int = 30) -> Any:
        """Issue an HTTP POST with manual redirect protection to keep POST method & Auth header."""
        self._ensure_canonical_base()
        import requests
        import urllib.parse
        current_url = url
        req_headers = dict(headers or {})
        req_headers["Accept"] = "application/json"
        
        current_auth = self._get_auth()
        for _ in range(5):
            resp = requests.post(
                current_url,
                auth=current_auth,
                json=json_data,
                headers=req_headers,
                timeout=timeout,
                allow_redirects=False,
            )
            if resp.status_code in (301, 302, 303, 307, 308) and "Location" in resp.headers:
                next_url = resp.headers["Location"]
                if not next_url.startswith(("http://", "https://")):
                    next_url = urllib.parse.urljoin(current_url, next_url)
                if not self._is_safe_redirect(current_url, next_url):
                    raise RuntimeError(f"Refusing unsafe WordPress redirect from {current_url} to {next_url}")
                current_url = next_url
                continue
            return resp
        return resp

    def _post_multipart(self, url: str, path: Path, upload_filename: str, mime_type: str, timeout: int = 180) -> Any:
        """Issue a multipart file POST with manual redirect protection."""
        import requests
        import urllib.parse
        current_url = url
        
        current_auth = self._get_auth()
        for _ in range(5):
            with open(path, "rb") as f:
                resp = requests.post(
                    current_url,
                    auth=current_auth,
                    files={"file": (upload_filename, f, mime_type)},
                    headers={"Accept": "application/json"},
                    timeout=timeout,
                    allow_redirects=False,
                )
            if resp.status_code in (301, 302, 303, 307, 308) and "Location" in resp.headers:
                next_url = resp.headers["Location"]
                if not next_url.startswith(("http://", "https://")):
                    next_url = urllib.parse.urljoin(current_url, next_url)
                if not self._is_safe_redirect(current_url, next_url):
                    raise RuntimeError(f"Refusing unsafe WordPress redirect from {current_url} to {next_url}")
                current_url = next_url
                continue
            return resp
        return resp

    def test_connection(self) -> tuple[bool, str]:
        """Test credentials against /wp/v2/users/me or /wp/v2/posts."""
        self._ensure_canonical_base()
        import requests
        endpoints = [
            f"{self.api_base}/users/me",
            f"{self.api_base}/users/me/",
            f"{self.site_url}/?rest_route=/wp/v2/users/me",
        ]
        last_status = 0
        last_text = ""
        for url in endpoints:
            try:
                resp = self._get_request(url, timeout=12)
                if resp.status_code == 200:
                    user_data = resp.json()
                    name = user_data.get("name", self.username)
                    return True, f"Connected successfully as '{name}'."
                elif resp.status_code in (401, 403):
                    return False, f"Authentication failed (HTTP {resp.status_code}): Invalid username or application password."
                last_status = resp.status_code
                last_text = resp.text[:200]
            except Exception as exc:
                last_text = str(exc)
        return False, f"WordPress server returned HTTP {last_status}: {last_text}"

    def get_categories(self) -> list[dict]:
        """Fetch post categories from WordPress."""
        self._ensure_canonical_base()
        import requests
        endpoints = [
            f"{self.api_base}/categories",
            f"{self.api_base}/categories/",
            f"{self.site_url}/?rest_route=/wp/v2/categories",
        ]
        params = {"per_page": 100, "_fields": "id,name,slug,parent"}
        for url in endpoints:
            try:
                resp = self._get_request(url, params=params, timeout=15)
                if resp.status_code == 200:
                    return resp.json()
            except Exception:
                pass
        return []

    def resolve_or_create_tag_ids(self, tags: list[str | int] | None) -> list[int]:
        """Resolve tag names or integer IDs to WordPress term IDs via /wp/v2/tags.

        Matches existing tags case-insensitively (name or slug), creates missing
        tags when permissions allow, handles WordPress `term_exists` responses,
        caches results on the client instance, and skips unresolvable tags
        gracefully rather than aborting post publishing.
        """
        if not tags:
            return []
        self._ensure_canonical_base()

        cache: dict[str, int] = getattr(self, "_tag_id_cache", None)
        if not isinstance(cache, dict):
            cache = {}
            self._tag_id_cache = cache

        endpoints = [
            f"{self.api_base}/tags",
            f"{self.site_url}/?rest_route=/wp/v2/tags",
        ]

        resolved: list[int] = []
        seen_ids: set[int] = set()
        seen_names: set[str] = set()

        def _append_id(tid: Any) -> bool:
            try:
                iv = int(tid)
            except (TypeError, ValueError):
                return False
            if iv <= 0:
                return False
            if iv not in seen_ids:
                seen_ids.add(iv)
                resolved.append(iv)
            return True

        for raw in tags:
            if isinstance(raw, bool) or raw is None:
                continue
            if isinstance(raw, int):
                _append_id(raw)
                continue
            name = str(raw).strip()
            if not name:
                continue
            if name.isdigit():
                _append_id(int(name))
                continue

            key = name.casefold()
            if key in seen_names:
                continue
            seen_names.add(key)

            cached_id = cache.get(key)
            if cached_id:
                _append_id(cached_id)
                continue

            expected_slug = re.sub(r"[^a-z0-9]+", "-", key).strip("-")
            found_id: int | None = None

            # 1. Search existing tags
            for url in endpoints:
                try:
                    resp = self._get_request(
                        url,
                        params={"search": name, "per_page": 100, "_fields": "id,name,slug"},
                        timeout=15,
                    )
                    if resp.status_code == 200:
                        items = resp.json()
                        if isinstance(items, list):
                            for item in items:
                                if not isinstance(item, dict):
                                    continue
                                iname = html.unescape(str(item.get("name") or "")).strip().casefold()
                                islug = str(item.get("slug") or "").strip().casefold()
                                if iname == key or (expected_slug and islug == expected_slug):
                                    try:
                                        cid = int(item.get("id") or 0)
                                    except (TypeError, ValueError):
                                        cid = 0
                                    if cid > 0:
                                        found_id = cid
                                        break
                        break
                except Exception:
                    continue

            # 2. Create tag if it does not exist yet
            if not found_id:
                for url in endpoints:
                    try:
                        resp = self._post_request(url, json_data={"name": name}, timeout=15)
                        if resp.status_code in (200, 201):
                            data = resp.json()
                            if isinstance(data, dict) and data.get("id"):
                                found_id = int(data["id"])
                            break
                        if resp.status_code == 400:
                            try:
                                err_data = resp.json()
                            except Exception:
                                err_data = None
                            if isinstance(err_data, dict) and err_data.get("code") == "term_exists":
                                inner = err_data.get("data")
                                if isinstance(inner, dict) and inner.get("term_id"):
                                    found_id = int(inner["term_id"])
                                    break
                        if resp.status_code in (401, 403):
                            break
                    except Exception:
                        continue

            if found_id and found_id > 0:
                cache[key] = found_id
                _append_id(found_id)

        return resolved

    def get_authors(self) -> list[dict]:
        """Fetch PublishPress Authors profiles, including guest authors without users."""
        self._ensure_canonical_base()
        import requests

        authors: list[dict] = []
        seen: set[int] = set()

        def add_author(item: dict, default_guest: bool = False) -> None:
            try:
                term_id = int(item.get("term_id", item.get("id")))
            except (TypeError, ValueError):
                return
            if term_id in seen:
                return
            name = item.get("display_name") or item.get("name")
            if isinstance(name, dict):
                name = name.get("rendered", "")
            if not name:
                return
            try:
                user_id = int(item.get("user_id") or 0)
            except (TypeError, ValueError):
                user_id = 0
            is_guest = bool(item.get("is_guest", default_guest)) or user_id == 0
            seen.add(term_id)
            authors.append({
                "id": user_id or term_id,
                "term_id": term_id,
                "user_id": user_id,
                "name": str(name),
                "slug": item.get("slug", ""),
                "type": "Guest Author" if is_guest else "PublishPress Author",
                "is_guest": is_guest,
            })

        # PublishPress Authors is the authoritative source.
        try:
            for page in range(1, 11):
                resp = self._get_request(
                    f"{self.site_url}/wp-json/publishpress-authors/v1/authors",
                    params={"per_page": 100, "page": page}, timeout=15,
                )
                if resp.status_code != 200:
                    break
                data = resp.json()
                if isinstance(data, dict):
                    data = data.get("authors", data.get("data", []))
                if not isinstance(data, list) or not data:
                    break
                for item in data:
                    if isinstance(item, dict):
                        add_author(item)
                if len(data) < 100:
                    break
        except Exception:
            pass

        # Fallback for installations exposing the author taxonomy directly.
        if not authors:
            for taxonomy in ("author", "ppma_author"):
                try:
                    resp = self._get_request(
                        f"{self.api_base}/{taxonomy}",
                        params={"per_page": 100}, timeout=15,
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        if isinstance(data, list):
                            for item in data:
                                if isinstance(item, dict):
                                    add_author(item, default_guest=True)
                    if authors:
                        break
                except Exception:
                    continue

        # Final fallback for standard sites without PublishPress Authors.
        if not authors:
            try:
                resp = self._get_request(
                    f"{self.api_base}/users",
                    params={"per_page": 100, "_fields": "id,name,slug"}, timeout=15,
                )
                if resp.status_code == 200:
                    for u in resp.json():
                        try:
                            uid = int(u.get("id"))
                        except (TypeError, ValueError):
                            continue
                        authors.append({
                            "id": uid, "term_id": None, "user_id": uid,
                            "name": u.get("name", ""), "slug": u.get("slug", ""),
                            "type": "WP User", "is_guest": False,
                        })
            except Exception:
                pass
        return authors

    def upload_media(
        self,
        file_path: str,
        filename: str | None = None,
        caption: str | None = None,
        alt_text: str | None = None,
    ) -> dict:
        """Upload media using WordPress's standard multipart API, with raw fallback."""
        self._ensure_canonical_base()
        import mimetypes
        import requests
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"Media file not found: {file_path}")

        upload_filename = filename or path.name
        mime_type = mimetypes.guess_type(upload_filename)[0] or mimetypes.guess_type(path.name)[0] or "application/octet-stream"
        if path.suffix.lower() == ".mp3":
            mime_type = "audio/mpeg"
        elif path.suffix.lower() == ".wav":
            mime_type = "audio/wav"

        endpoints = [
            f"{self.api_base}/media",
            f"{self.api_base}/media/",
            f"{self.site_url}/?rest_route=/wp/v2/media",
        ]

        errors = []
        uploaded_item = None
        for url in endpoints:
            # Multipart upload with redirect protection
            try:
                resp = self._post_multipart(url, path, upload_filename, mime_type, timeout=180)
                if resp.status_code in (200, 201):
                    uploaded_item = resp.json()
                    break
                errors.append(f"multipart {url} HTTP {resp.status_code}: {resp.text[:300]}")
            except Exception as exc:
                errors.append(f"multipart {url} exception: {exc}")

            # Raw upload fallback (manual redirect handling preserves POST body & strips cross-domain auth)
            try:
                import urllib.parse
                headers = {
                    "Content-Disposition": f'attachment; filename="{upload_filename}"',
                    "Content-Type": mime_type,
                    "Content-Length": str(path.stat().st_size),
                    "Accept": "application/json",
                }
                raw_url = url
                raw_auth = self._get_auth()
                resp = None
                for _ in range(5):
                    with open(path, "rb") as f:
                        resp = requests.post(
                            raw_url,
                            auth=raw_auth,
                            data=f,
                            headers=headers,
                            timeout=180,
                            allow_redirects=False,
                        )
                    if resp.status_code in (301, 302, 303, 307, 308) and "Location" in resp.headers:
                        next_url = resp.headers["Location"]
                        if not next_url.startswith(("http://", "https://")):
                            next_url = urllib.parse.urljoin(raw_url, next_url)
                        if not self._is_safe_redirect(raw_url, next_url):
                            raw_auth = None
                        raw_url = next_url
                        continue
                    break
                if resp is not None and resp.status_code in (200, 201):
                    uploaded_item = resp.json()
                    break
                if resp is not None:
                    errors.append(f"raw {raw_url} HTTP {resp.status_code}: {resp.text[:300]}")
            except Exception as exc:
                errors.append(f"raw {url} exception: {exc}")

        if uploaded_item is None:
            raise RuntimeError("WordPress Media upload failed (" + "; ".join(errors) + ")")

        if isinstance(uploaded_item, dict) and uploaded_item.get("id") and (caption or alt_text):
            return self.update_media_metadata(
                int(uploaded_item["id"]),
                caption=caption if caption else None,
                alt_text=alt_text if alt_text else None,
            )
        return uploaded_item

    def update_media_metadata(
        self,
        media_id: int,
        caption: str | None = None,
        alt_text: str | None = None,
    ) -> dict:
        """Update caption and alt_text fields on an existing WordPress Media Library attachment."""
        payload: dict[str, Any] = {}
        if caption is not None:
            payload["caption"] = str(caption)
        if alt_text is not None:
            payload["alt_text"] = str(alt_text)
        if not payload:
            return {"id": int(media_id)}

        pid = int(media_id)
        endpoints = [
            f"{self.api_base}/media/{pid}",
            f"{self.site_url}/?rest_route=/wp/v2/media/{pid}",
        ]
        last_error = ""
        for url in endpoints:
            try:
                resp = self._post_request(url, json_data=payload, timeout=30)
                if resp.status_code in (200, 201):
                    return resp.json()
                last_error = f"HTTP {resp.status_code}: {resp.text[:300]}"
            except Exception as exc:
                last_error = str(exc)

        raise RuntimeError(f"WordPress Media metadata update failed ({last_error})")

    def get_podcast_feeds(self) -> list[dict]:
        """Fetch Seriously Simple Podcasting feeds/series or return default feed."""
        from plugins.wordpress.castos import fetch_castos_feeds
        return fetch_castos_feeds(self)

    def create_post(
        self,
        title: str,
        content: str,
        excerpt: str = "",
        status: str = "draft",
        category_ids: list[int] | None = None,
        author_ids: list[int] | None = None,
        author_term_ids: list[int] | None = None,
        featured_media_id: int | None = None,
        meta: dict[str, Any] | None = None,
        podcast_series: list[int] | None = None,
        date: str | None = None,
        slug: str | None = None,
        tag_ids: list[int] | None = None,
    ) -> dict:
        """Create a post in WordPress."""
        payload: dict[str, Any] = {
            "title": title,
            "content": content,
            "excerpt": excerpt,
            "status": status,
        }
        if date:
            clean_date = str(date).strip()
            payload["date"] = clean_date
            gmt_date = _local_iso_to_gmt_iso(clean_date)
            if gmt_date:
                payload["date_gmt"] = gmt_date
        if slug:
            payload["slug"] = str(slug).strip()
        if category_ids:
            payload["categories"] = category_ids
        clean_tag_ids = [int(t) for t in (tag_ids or []) if int(t) > 0]
        if clean_tag_ids:
            payload["tags"] = clean_tag_ids
        if author_ids:
            payload["author"] = author_ids[0]
        if author_term_ids:
            payload["ppma_author"] = [int(term_id) for term_id in author_term_ids]
        if featured_media_id:
            payload["featured_media"] = int(featured_media_id)
        if meta:
            # Ensure string types for known string schema fields in WordPress REST
            sanitized_meta = dict(meta)
            for s_key in ("filesize", "ss_podcast_filesize", "season", "ss_podcast_season", "episode_number", "ss_podcast_episode_number"):
                if s_key in sanitized_meta and sanitized_meta[s_key] is not None:
                    sanitized_meta[s_key] = str(sanitized_meta[s_key])
            payload["meta"] = sanitized_meta
        series_ids = []
        if podcast_series:
            series_ids = [int(x) for x in podcast_series if int(x) > 0]
            if series_ids:
                payload["series"] = series_ids

        endpoints = [
            f"{self.api_base}/posts",
            f"{self.site_url}/?rest_route=/wp/v2/posts",
        ]

        last_error = ""
        for url in endpoints:
            try:
                resp = self._post_request(url, json_data=payload, timeout=30)
                if resp.status_code in (200, 201):
                    post_json = resp.json()
                    created_id = post_json.get("id")
                    if created_id and meta:
                        att_id = meta.get("audio_file_id") or meta.get("ss_podcast_audio_file_id")
                        if att_id:
                            try:
                                self._post_request(f"{self.api_base}/media/{att_id}", json_data={"post": created_id}, timeout=10)
                            except Exception:
                                pass
                    return post_json
                if resp.status_code in (400, 403, 404):
                    # Guard against duplicate post creation:
                    # WordPress WP_REST_Posts_Controller inserts the post into the DB BEFORE
                    # validating meta schema. When meta validation fails with 400 Bad Request,
                    # the draft post ALREADY EXISTS in MySQL!
                    # Check if a post with this exact title was committed in the last 15 seconds.
                    committed_post = None
                    try:
                        recent_resp = self._get_request(f"{self.api_base}/posts?status=draft&per_page=3", timeout=10)
                        if recent_resp.status_code == 200 and recent_resp.json():
                            for candidate in recent_resp.json():
                                c_title = (candidate.get("title", {}).get("raw") or candidate.get("title", {}).get("rendered") or "").strip()
                                t_title = title.strip()
                                if c_title == t_title or c_title == t_title.replace("&", "&amp;"):
                                    committed_post = candidate
                                    break
                    except Exception:
                        committed_post = None

                    if committed_post:
                        created_id = committed_post.get("id")
                        # The post was already created in the DB!
                        # Do NOT issue another POST /posts which creates an orphaned duplicate.
                        update_payload: dict[str, Any] = {}
                        if series_ids:
                            update_payload["podcast_series"] = series_ids
                        if category_ids:
                            update_payload["category_ids"] = category_ids
                        if clean_tag_ids:
                            update_payload["tag_ids"] = clean_tag_ids
                        if author_ids:
                            update_payload["author_ids"] = author_ids
                        if author_term_ids:
                            update_payload["author_term_ids"] = [int(x) for x in author_term_ids]
                        if update_payload:
                            try:
                                self.update_post(created_id, **update_payload)
                            except Exception:
                                pass
                        if meta:
                            att_id = meta.get("audio_file_id") or meta.get("ss_podcast_audio_file_id")
                            if att_id:
                                try:
                                    self._post_request(f"{self.api_base}/media/{att_id}", json_data={"post": created_id}, timeout=10)
                                except Exception:
                                    pass
                        return committed_post

                    fallback_payload = dict(payload)
                    fallback_payload.pop("meta", None)
                    fallback_resp = self._post_request(url, json_data=fallback_payload, timeout=30)
                    if fallback_resp.status_code in (200, 201):
                        post_json = fallback_resp.json()
                        try:
                            created_id = post_json.get("id")
                            if created_id and meta:
                                for m_key, m_val in meta.items():
                                    try:
                                        self._post_request(f"{self.api_base}/posts/{created_id}", json_data={"meta": {m_key: m_val}}, timeout=10)
                                    except Exception:
                                        pass
                                att_id = meta.get("audio_file_id") or meta.get("ss_podcast_audio_file_id")
                                if att_id:
                                    try:
                                        self._post_request(f"{self.api_base}/media/{att_id}", json_data={"post": created_id}, timeout=10)
                                    except Exception:
                                        pass
                        except Exception:
                            pass
                        return post_json
                    elif fallback_resp.status_code in (400, 403, 404) and ("series" in fallback_payload or "ppma_author" in fallback_payload):
                        minimal_payload = dict(fallback_payload)
                        minimal_payload.pop("series", None)
                        minimal_payload.pop("podcast_series", None)
                        minimal_payload.pop("ppma_author", None)
                        min_resp = self._post_request(url, json_data=minimal_payload, timeout=30)
                        if min_resp.status_code in (200, 201):
                            post_json = min_resp.json()
                            try:
                                created_id = post_json.get("id")
                                if created_id:
                                    if series_ids:
                                        for s_key in ("series", "podcast_series"):
                                            try:
                                                r = self._post_request(f"{self.api_base}/posts/{created_id}", json_data={s_key: series_ids}, timeout=10)
                                                if r.status_code in (200, 201):
                                                    break
                                            except Exception:
                                                pass
                                    if author_term_ids:
                                        try:
                                            self._post_request(f"{self.api_base}/posts/{created_id}", json_data={"ppma_author": author_term_ids}, timeout=10)
                                        except Exception:
                                            pass
                                    if meta:
                                        for m_key, m_val in meta.items():
                                            try:
                                                self._post_request(f"{self.api_base}/posts/{created_id}", json_data={"meta": {m_key: m_val}}, timeout=10)
                                            except Exception:
                                                pass
                                        att_id = meta.get("audio_file_id") or meta.get("ss_podcast_audio_file_id")
                                        if att_id:
                                            try:
                                                self._post_request(f"{self.api_base}/media/{att_id}", json_data={"post": created_id}, timeout=10)
                                            except Exception:
                                                pass
                            except Exception:
                                pass
                            return post_json
                last_error = f"HTTP {resp.status_code}: {resp.text[:300]}"
            except Exception as exc:
                last_error = str(exc)

        raise RuntimeError(f"WordPress Post creation failed ({last_error})")

    def update_post(
        self,
        post_id: int,
        content: str | None = None,
        title: str | None = None,
        excerpt: str | None = None,
        status: str | None = None,
        category_ids: list[int] | None = None,
        featured_media_id: int | None = None,
        meta: dict[str, Any] | None = None,
        podcast_series: list[int] | None = None,
        author_ids: list[int] | None = None,
        author_term_ids: list[int] | None = None,
        date: str | None = None,
        slug: str | None = None,
        tag_ids: list[int] | None = None,
    ) -> dict:
        """Update an existing post in WordPress."""
        payload: dict[str, Any] = {}
        if content is not None:
            payload["content"] = content
        if title is not None:
            payload["title"] = title
        if excerpt is not None:
            payload["excerpt"] = excerpt
        if status is not None:
            payload["status"] = status
        if date:
            clean_date = str(date).strip()
            payload["date"] = clean_date
            gmt_date = _local_iso_to_gmt_iso(clean_date)
            if gmt_date:
                payload["date_gmt"] = gmt_date
        if slug:
            payload["slug"] = str(slug).strip()
        if category_ids is not None:
            payload["categories"] = category_ids
        if tag_ids is not None:
            payload["tags"] = [int(t) for t in tag_ids if int(t) > 0]
        if author_ids:
            payload["author"] = int(author_ids[0])
        if author_term_ids:
            payload["ppma_author"] = [int(term_id) for term_id in author_term_ids]
        if featured_media_id is not None:
            payload["featured_media"] = int(featured_media_id)
        if meta is not None:
            sanitized_meta = dict(meta)
            for s_key in ("filesize", "ss_podcast_filesize", "season", "ss_podcast_season", "episode_number", "ss_podcast_episode_number"):
                if s_key in sanitized_meta and sanitized_meta[s_key] is not None:
                    sanitized_meta[s_key] = str(sanitized_meta[s_key])
            payload["meta"] = sanitized_meta
        series_ids: list[int] = []
        if podcast_series is not None:
            series_ids = [int(x) for x in podcast_series if int(x) > 0]
            if series_ids:
                payload["series"] = series_ids
                payload["podcast_series"] = series_ids

        pid = int(post_id)
        endpoints = [
            f"{self.api_base}/posts/{pid}/",
            f"{self.api_base}/posts/{pid}",
            f"{self.site_url}/?rest_route=/wp/v2/posts/{pid}",
        ]

        last_error = ""
        for url in endpoints:
            try:
                resp = self._post_request(url, json_data=payload, timeout=30)
                if resp.status_code in (200, 201):
                    return resp.json()
                if resp.status_code in (400, 403, 404) and any(
                    k in payload for k in ("meta", "series", "podcast_series", "ppma_author")
                ):
                    fallback_payload = dict(payload)
                    fallback_payload.pop("meta", None)
                    fallback_resp = self._post_request(url, json_data=fallback_payload, timeout=30)
                    if fallback_resp.status_code in (200, 201):
                        return fallback_resp.json()
                    minimal_payload = dict(fallback_payload)
                    minimal_payload.pop("series", None)
                    minimal_payload.pop("podcast_series", None)
                    minimal_payload.pop("ppma_author", None)
                    min_resp = self._post_request(url, json_data=minimal_payload, timeout=30)
                    if min_resp.status_code in (200, 201):
                        post_json = min_resp.json()
                        if author_term_ids:
                            try:
                                self._post_request(
                                    f"{self.api_base}/posts/{pid}",
                                    json_data={"ppma_author": [int(t) for t in author_term_ids]},
                                    timeout=10,
                                )
                            except Exception:
                                pass
                        return post_json
                last_error = f"HTTP {resp.status_code}: {resp.text[:300]}"
            except Exception as exc:
                last_error = str(exc)

        raise RuntimeError(f"WordPress Post update failed ({last_error})")


class WordPressSettingsDialog(QDialog):
    """Dialog for entering and testing WordPress site credentials."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("WordPress Connection Settings")
        self.setMinimumWidth(480)
        self.resize(620, 640)
        from PySide6.QtCore import Qt
        from PySide6.QtWidgets import QFrame, QScrollArea
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowMaximizeButtonHint)
        self.settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)

        outer_layout = QVBoxLayout(self)
        outer_layout.setSpacing(10)

        scroll_area = QScrollArea(self)
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.Shape.NoFrame)
        scroll_body = QWidget(scroll_area)
        layout = QVBoxLayout(scroll_body)
        layout.setContentsMargins(0, 0, 6, 0)
        layout.setSpacing(12)
        scroll_area.setWidget(scroll_body)
        outer_layout.addWidget(scroll_area, 1)

        desc = QLabel(
            "Configure your WordPress site connection using an <b>Application Password</b>.<br>"
            "To generate one in WordPress: go to <i>Users &gt; Profile &gt; Application Passwords</i>."
        )
        desc.setWordWrap(True)
        layout.addWidget(desc)

        group = QGroupBox("WordPress Credentials")
        form = QFormLayout(group)

        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("https://yoursite.com")
        self.url_edit.setText(str(self.settings.value("wp_site_url", "") or ""))

        self.user_edit = QLineEdit()
        self.user_edit.setPlaceholderText("your_username")
        current_user = str(self.settings.value("wp_username", "") or "")
        self.user_edit.setText(current_user)

        self.pass_edit = QLineEdit()
        self.pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.pass_edit.setPlaceholderText("xxxx xxxx xxxx xxxx")
        if current_user:
            self.pass_edit.setText(_get_wp_password(current_user))

        form.addRow("Site URL:", self.url_edit)
        form.addRow("Username:", self.user_edit)
        form.addRow("App Password:", self.pass_edit)
        layout.addWidget(group)

        # Default Custom Header / Footer Text
        custom_group = QGroupBox("Default Custom Text / Disclaimer (Optional)")
        cg_layout = QVBoxLayout(custom_group)

        self.custom_text_edit = QTextEdit()
        self.custom_text_edit.setPlaceholderText(
            "e.g. Note: The following transcript was machine-generated and may contain some spelling errors or other inaccuracies."
        )
        self.custom_text_edit.setMaximumHeight(65)
        self.custom_text_edit.setPlainText(str(self.settings.value("wp_custom_text", "") or ""))
        cg_layout.addWidget(self.custom_text_edit)

        pos_row = QHBoxLayout()
        self.pos_button_group = QButtonGroup(self)
        self.rad_pos_top = QRadioButton("Place at top of post")
        self.rad_pos_bottom = QRadioButton("Place at bottom of post")
        self.pos_button_group.addButton(self.rad_pos_top)
        self.pos_button_group.addButton(self.rad_pos_bottom)
        saved_pos = str(self.settings.value("wp_custom_text_pos", "top") or "top").lower()
        if saved_pos == "bottom":
            self.rad_pos_bottom.setChecked(True)
        else:
            self.rad_pos_top.setChecked(True)
        pos_row.addWidget(self.rad_pos_top)
        pos_row.addWidget(self.rad_pos_bottom)
        pos_row.addStretch()
        cg_layout.addLayout(pos_row)

        opt_layout = QVBoxLayout()
        self.chk_no_snippet = QCheckBox("Hide from Google && search engine snippets (data-nosnippet)")
        self.chk_no_excerpt = QCheckBox("Exclude this text from WordPress post excerpts")
        self.chk_no_snippet.setChecked(
            str(self.settings.value("wp_custom_text_no_snippet", "true")).lower() in ("true", "1", "yes")
        )
        self.chk_no_excerpt.setChecked(
            str(self.settings.value("wp_custom_text_no_excerpt", "true")).lower() in ("true", "1", "yes")
        )
        opt_layout.addWidget(self.chk_no_snippet)
        opt_layout.addWidget(self.chk_no_excerpt)
        cg_layout.addLayout(opt_layout)

        layout.addWidget(custom_group)

        # YouTube Video Embed Defaults
        yt_group = QGroupBox("YouTube Video Embed Defaults")
        ytg_layout = QVBoxLayout(yt_group)
        self.chk_wp_yt_stop_at_end = QCheckBox("Default: Stop embedded YouTube videos at the end of each story in WordPress exports")
        self.chk_wp_yt_stop_at_end.setChecked(
            str(self.settings.value("wp_yt_stop_at_story_end", "false")).lower() in ("true", "1", "yes")
        )
        ytg_layout.addWidget(self.chk_wp_yt_stop_at_end)

        yt_pos_row = QHBoxLayout()
        yt_pos_lbl = QLabel("Default YouTube Video Embed Placement in WordPress Posts:")
        self.wp_yt_pos_button_group = QButtonGroup(self)
        self.rad_wp_yt_pos_top = QRadioButton("Place at top of post (above transcript)")
        self.rad_wp_yt_pos_bottom = QRadioButton("Place at bottom of post (below transcript)")
        self.wp_yt_pos_button_group.addButton(self.rad_wp_yt_pos_top)
        self.wp_yt_pos_button_group.addButton(self.rad_wp_yt_pos_bottom)
        saved_yt_pos = str(self.settings.value("wp_yt_embed_placement", "top") or "top").lower()
        if saved_yt_pos == "bottom":
            self.rad_wp_yt_pos_bottom.setChecked(True)
        else:
            self.rad_wp_yt_pos_top.setChecked(True)
        yt_pos_row.addWidget(yt_pos_lbl)
        yt_pos_row.addWidget(self.rad_wp_yt_pos_top)
        yt_pos_row.addWidget(self.rad_wp_yt_pos_bottom)
        yt_pos_row.addStretch()
        ytg_layout.addLayout(yt_pos_row)
        layout.addWidget(yt_group)

        # Export View Layout Preference
        layout_group = QGroupBox("Export Configuration View Layout")
        lg_layout = QVBoxLayout(layout_group)
        layout_desc = QLabel(
            "Choose how WordPress post fields (title, excerpt, authors, categories, featured image, "
            "and podcast feeds) are arranged in the export window:"
        )
        layout_desc.setWordWrap(True)
        lg_layout.addWidget(layout_desc)

        lg_form = QFormLayout()
        self.layout_style_combo = QComboBox()
        self.layout_style_combo.addItem("Tabs: Post Content | Authors & Taxonomy | Media | Publishing & Formatting (Recommended)", "tabs")
        self.layout_style_combo.addItem("Split Two-Column: Post Content & Thumbnail | Authors & Categories", "split")
        self.layout_style_combo.addItem("Classic Vertical Accordion", "classic")

        saved_layout = str(self.settings.value("wordpress_layout_style", "tabs") or "tabs").lower().strip()
        idx = self.layout_style_combo.findData(saved_layout)
        self.layout_style_combo.setCurrentIndex(max(0, idx))
        lg_form.addRow("View Layout:", self.layout_style_combo)
        lg_layout.addLayout(lg_form)

        self.chk_wp_show_preflight = QCheckBox("Show pre-flight checklist before WordPress export")
        self.chk_wp_show_preflight.setToolTip(
            "When enabled, runs a fast check before uploading to WordPress and prompts only if commonly missed items "
            "(such as ID3 tags, generic speaker labels, local MP3 copy, or immediate publish status) are detected."
        )
        self.chk_wp_show_preflight.setChecked(
            str(self.settings.value("wp_show_preflight_checks", "true") or "true").strip().lower() not in ("false", "0", "no", "off")
        )
        lg_layout.addWidget(self.chk_wp_show_preflight)

        self.chk_wp_show_tags_field = QCheckBox("Show per-post Tags field in WordPress Export", layout_group)
        self.chk_wp_show_tags_field.setToolTip(
            "Optional: display a comma-separated Tags input in the WordPress tab (Authors & Taxonomy) "
            "so you can view or customize tags per post. Off by default; Show Profile default tags still apply."
        )
        self.chk_wp_show_tags_field.setChecked(
            str(self.settings.value("wp_show_tags_field", "false") or "false").strip().lower() in ("true", "1", "yes", "on")
        )
        lg_layout.addWidget(self.chk_wp_show_tags_field)
        layout.addWidget(layout_group)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        outer_layout.addWidget(self.status_label)

        btn_box = QHBoxLayout()
        self.test_btn = QPushButton("Test Connection")
        self.save_btn = QPushButton("Save")
        self.cancel_btn = QPushButton("Cancel")

        btn_box.addWidget(self.test_btn)
        btn_box.addStretch()
        btn_box.addWidget(self.save_btn)
        btn_box.addWidget(self.cancel_btn)
        outer_layout.addLayout(btn_box)

        self.test_btn.clicked.connect(self._test_connection)
        self.save_btn.clicked.connect(self._save_settings)
        self.cancel_btn.clicked.connect(self.reject)

    def _test_connection(self):
        url = self.url_edit.text().strip()
        user = self.user_edit.text().strip()
        pwd = self.pass_edit.text().strip()
        if not url or not user or not pwd:
            QMessageBox.warning(self, "Incomplete Settings", "Please enter Site URL, Username, and Password first.")
            return

        if getattr(self, "_conn_test_worker", None) is not None:
            try:
                if self._conn_test_worker.isRunning():
                    return
            except RuntimeError:
                pass

        self.test_btn.setEnabled(False)
        self.status_label.setText("Testing connection...")
        self.status_label.setStyleSheet("color: #888888;")

        if os.environ.get("RTVS_TEST_MODE") and os.environ.get("RTVS_FORCE_WP_ASYNC") != "1":
            client = WordPressClient(url, user, pwd)
            ok, msg = client.test_connection()
            self._on_test_connection_done(ok, msg)
            return

        from plugins.wordpress.wp_workers import WordPressConnectionTestWorker
        worker = WordPressConnectionTestWorker(url, user, pwd, parent=self)
        self._conn_test_worker = worker
        worker.finished_signal.connect(self._on_test_connection_done)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _on_test_connection_done(self, ok: bool, msg: str):
        self._conn_test_worker = None
        try:
            self.test_btn.setEnabled(True)
            if ok:
                self.status_label.setText(f"✓ {msg}")
                self.status_label.setStyleSheet("color: #2ea44f; font-weight: bold;")
            else:
                self.status_label.setText(f"✗ {msg}")
                self.status_label.setStyleSheet("color: #e06c75;")
        except RuntimeError:
            pass

    def _cleanup_workers(self):
        worker = getattr(self, "_conn_test_worker", None)
        self._conn_test_worker = None
        if worker is not None:
            try:
                worker.finished_signal.disconnect(self._on_test_connection_done)
            except Exception:
                pass
            try:
                if worker.isRunning():
                    worker.requestInterruption()
                    worker.setParent(None)
                    _DETACHED_WP_CLIENT_WORKERS.add(worker)
                    worker.finished.connect(lambda *_, w=worker: _DETACHED_WP_CLIENT_WORKERS.discard(w))
                    worker.finished.connect(worker.deleteLater)
            except RuntimeError:
                pass

    def accept(self):
        self._cleanup_workers()
        super().accept()

    def reject(self):
        self._cleanup_workers()
        super().reject()

    def closeEvent(self, event):
        self._cleanup_workers()
        super().closeEvent(event)

    def _save_settings(self):
        url = self.url_edit.text().strip()
        user = self.user_edit.text().strip()
        pwd = self.pass_edit.text().strip()

        self.settings.setValue("wp_site_url", url)
        self.settings.setValue("wp_username", user)
        self.settings.setValue("wp_custom_text", self.custom_text_edit.toPlainText())
        self.settings.setValue("wp_custom_text_pos", "bottom" if self.rad_pos_bottom.isChecked() else "top")
        self.settings.setValue("wp_custom_text_no_snippet", self.chk_no_snippet.isChecked())
        self.settings.setValue("wp_custom_text_no_excerpt", self.chk_no_excerpt.isChecked())
        if hasattr(self, "chk_wp_yt_stop_at_end"):
            self.settings.setValue("wp_yt_stop_at_story_end", self.chk_wp_yt_stop_at_end.isChecked())
        if hasattr(self, "rad_wp_yt_pos_bottom"):
            self.settings.setValue("wp_yt_embed_placement", "bottom" if self.rad_wp_yt_pos_bottom.isChecked() else "top")

        if hasattr(self, "layout_style_combo") and self.layout_style_combo:
            style_val = self.layout_style_combo.currentData() or "tabs"
            self.settings.setValue("wordpress_layout_style", style_val)
        if hasattr(self, "chk_wp_show_preflight"):
            self.settings.setValue("wp_show_preflight_checks", "true" if self.chk_wp_show_preflight.isChecked() else "false")
        if hasattr(self, "chk_wp_show_tags_field"):
            self.settings.setValue("wp_show_tags_field", "true" if self.chk_wp_show_tags_field.isChecked() else "false")
        if user and pwd:
            saved_in_keyring = _set_wp_password(user, pwd)
            if not saved_in_keyring:
                QMessageBox.warning(
                    self,
                    "System Credential Storage Unavailable",
                    "Your operating system's secure credential storage (keyring) is not "
                    "available on this machine, so the WordPress application password has "
                    "been saved locally instead, encrypted with a key derived from this "
                    "machine.",
                )

        self.accept()


_DETACHED_WP_CLIENT_WORKERS: set = set()


def get_wp_client() -> WordPressClient | None:
    """Instantiate WordPressClient from stored settings if configured."""
    settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
    url = str(settings.value("wp_site_url", "") or "").strip()
    user = str(settings.value("wp_username", "") or "").strip()
    pwd = _get_wp_password(user) if user else ""
    if url and user and pwd:
        return WordPressClient(url, user, pwd)
    return None


class WordPressPreferencesPage(QWidget):
    """Preferences page widget for WordPress integration inside the application Preferences dialog."""

    def __init__(self, parent: Any = None, app: Any = None):
        super().__init__(parent)
        self.app = app
        self.settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
        self.setup_ui()

    def setup_ui(self):
        layout = QVBoxLayout(self)
        desc = QLabel(
            "Configure your WordPress site connection using an <b>Application Password</b>.<br>"
            "To generate one in WordPress: go to <i>Users &gt; Profile &gt; Application Passwords</i>."
        )
        desc.setWordWrap(True)
        layout.addWidget(desc)

        self.orig_url = str(self.settings.value("wp_site_url", "") or "").strip()
        self.orig_user = str(self.settings.value("wp_username", "") or "").strip()
        self.orig_pwd = _get_wp_password(self.orig_user) if self.orig_user else ""

        cred_group = QGroupBox("WordPress Credentials")
        form = QFormLayout(cred_group)
        self.url_edit = QLineEdit(self.orig_url)
        self.url_edit.setPlaceholderText("https://yoursite.com")
        self.user_edit = QLineEdit(self.orig_user)
        self.user_edit.setPlaceholderText("your_username")
        self.pass_edit = QLineEdit()
        self.pass_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.pass_edit.setPlaceholderText("xxxx xxxx xxxx xxxx")
        if self.orig_pwd:
            self.pass_edit.setText(self.orig_pwd)

        form.addRow("Site URL:", self.url_edit)
        form.addRow("Username:", self.user_edit)
        form.addRow("App Password:", self.pass_edit)
        layout.addWidget(cred_group)

        custom_group = QGroupBox("Default Custom Text / Disclaimer (Optional)")
        cg_layout = QVBoxLayout(custom_group)
        self.custom_text_edit = QTextEdit()
        self.custom_text_edit.setPlaceholderText(
            "e.g. Note: The following transcript was machine-generated and may contain some spelling errors or other inaccuracies."
        )
        self.custom_text_edit.setMaximumHeight(65)
        self.custom_text_edit.setPlainText(str(self.settings.value("wp_custom_text", "") or ""))
        cg_layout.addWidget(self.custom_text_edit)

        pos_row = QHBoxLayout()
        self.pos_button_group = QButtonGroup(self)
        self.rad_pos_top = QRadioButton("Place at top of post")
        self.rad_pos_bottom = QRadioButton("Place at bottom of post")
        self.pos_button_group.addButton(self.rad_pos_top)
        self.pos_button_group.addButton(self.rad_pos_bottom)
        saved_pos = str(self.settings.value("wp_custom_text_pos", "top") or "top").lower()
        if saved_pos == "bottom":
            self.rad_pos_bottom.setChecked(True)
        else:
            self.rad_pos_top.setChecked(True)
        pos_row.addWidget(self.rad_pos_top)
        pos_row.addWidget(self.rad_pos_bottom)
        pos_row.addStretch()
        cg_layout.addLayout(pos_row)

        opt_layout = QVBoxLayout()
        self.chk_no_snippet = QCheckBox("Hide from Google && search engine snippets (data-nosnippet)")
        self.chk_no_snippet.setToolTip(
            "Wraps custom text in data-nosnippet and Google search engine directives so search engines index the story but exclude this notice from search result summaries."
        )
        self.chk_no_excerpt = QCheckBox("Exclude this text from WordPress post excerpts")
        self.chk_no_excerpt.setToolTip(
            "Prevents this notice from appearing in automated WordPress theme excerpts or post list teasers."
        )
        self.chk_no_snippet.setChecked(
            str(self.settings.value("wp_custom_text_no_snippet", "true")).lower() in ("true", "1", "yes")
        )
        self.chk_no_excerpt.setChecked(
            str(self.settings.value("wp_custom_text_no_excerpt", "true")).lower() in ("true", "1", "yes")
        )
        opt_layout.addWidget(self.chk_no_snippet)
        opt_layout.addWidget(self.chk_no_excerpt)
        cg_layout.addLayout(opt_layout)

        layout.addWidget(custom_group)

        # YouTube Video Embed Defaults
        yt_group = QGroupBox("YouTube Video Embed Defaults")
        ytg_layout = QVBoxLayout(yt_group)
        self.chk_wp_yt_stop_at_end = QCheckBox("Default: Stop embedded YouTube videos at the end of each story in WordPress exports")
        self.chk_wp_yt_stop_at_end.setChecked(
            str(self.settings.value("wp_yt_stop_at_story_end", "false")).lower() in ("true", "1", "yes")
        )
        ytg_layout.addWidget(self.chk_wp_yt_stop_at_end)

        yt_pos_row = QHBoxLayout()
        yt_pos_lbl = QLabel("Default YouTube Video Embed Placement in WordPress Posts:")
        self.wp_yt_pos_button_group = QButtonGroup(self)
        self.rad_wp_yt_pos_top = QRadioButton("Place at top of post (above transcript)")
        self.rad_wp_yt_pos_bottom = QRadioButton("Place at bottom of post (below transcript)")
        self.wp_yt_pos_button_group.addButton(self.rad_wp_yt_pos_top)
        self.wp_yt_pos_button_group.addButton(self.rad_wp_yt_pos_bottom)
        saved_yt_pos = str(self.settings.value("wp_yt_embed_placement", "top") or "top").lower()
        if saved_yt_pos == "bottom":
            self.rad_wp_yt_pos_bottom.setChecked(True)
        else:
            self.rad_wp_yt_pos_top.setChecked(True)
        yt_pos_row.addWidget(yt_pos_lbl)
        yt_pos_row.addWidget(self.rad_wp_yt_pos_top)
        yt_pos_row.addWidget(self.rad_wp_yt_pos_bottom)
        yt_pos_row.addStretch()
        ytg_layout.addLayout(yt_pos_row)
        layout.addWidget(yt_group)

        # Export View Layout Preference
        layout_group = QGroupBox("Export Configuration View Layout")
        lg_layout = QVBoxLayout(layout_group)
        layout_desc = QLabel(
            "Choose how WordPress post fields (title, excerpt, authors, categories, featured image, "
            "and podcast feeds) are arranged in the export window:"
        )
        layout_desc.setWordWrap(True)
        lg_layout.addWidget(layout_desc)

        lg_form = QFormLayout()
        self.layout_style_combo = QComboBox()
        self.layout_style_combo.addItem("Tabs: Post Content | Authors & Taxonomy | Media | Publishing & Formatting (Recommended)", "tabs")
        self.layout_style_combo.addItem("Split Two-Column: Post Content & Thumbnail | Authors & Categories", "split")
        self.layout_style_combo.addItem("Classic Vertical Accordion", "classic")

        saved_layout = str(self.settings.value("wordpress_layout_style", "tabs") or "tabs").lower().strip()
        idx = self.layout_style_combo.findData(saved_layout)
        self.layout_style_combo.setCurrentIndex(max(0, idx))
        lg_form.addRow("View Layout:", self.layout_style_combo)
        lg_layout.addLayout(lg_form)

        self.chk_wp_show_preflight = QCheckBox("Show pre-flight checklist before WordPress export")
        self.chk_wp_show_preflight.setToolTip(
            "When enabled, runs a fast check before uploading to WordPress and prompts only if commonly missed items "
            "(such as ID3 tags, generic speaker labels, local MP3 copy, or immediate publish status) are detected."
        )
        self.chk_wp_show_preflight.setChecked(
            str(self.settings.value("wp_show_preflight_checks", "true") or "true").strip().lower() not in ("false", "0", "no", "off")
        )
        lg_layout.addWidget(self.chk_wp_show_preflight)

        self.chk_wp_show_tags_field = QCheckBox("Show per-post Tags field in WordPress Export", layout_group)
        self.chk_wp_show_tags_field.setToolTip(
            "Optional: display a comma-separated Tags input in the WordPress tab (Authors & Taxonomy) "
            "so you can view or customize tags per post. Off by default; Show Profile default tags still apply."
        )
        self.chk_wp_show_tags_field.setChecked(
            str(self.settings.value("wp_show_tags_field", "false") or "false").strip().lower() in ("true", "1", "yes", "on")
        )
        lg_layout.addWidget(self.chk_wp_show_tags_field)
        layout.addWidget(layout_group)

        self.status_label = QLabel("")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.test_btn = QPushButton("Test Connection")
        self.test_btn.clicked.connect(self._test_connection)
        layout.addWidget(self.test_btn)
        layout.addStretch()

    def _test_connection(self):
        url = self.url_edit.text().strip()
        user = self.user_edit.text().strip()
        pwd = self.pass_edit.text().strip()
        if not url or not user or not pwd:
            QMessageBox.warning(self, "Incomplete Settings", "Please enter Site URL, Username, and Password first.")
            return
        if getattr(self, "_conn_test_worker", None) is not None:
            try:
                if self._conn_test_worker.isRunning():
                    return
            except RuntimeError:
                pass
        self.test_btn.setEnabled(False)
        self.status_label.setText("Testing connection...")
        self.status_label.setStyleSheet("color: #888888;")
        if os.environ.get("RTVS_TEST_MODE") and os.environ.get("RTVS_FORCE_WP_ASYNC") != "1":
            client = WordPressClient(url, user, pwd)
            ok, msg = client.test_connection()
            self._on_test_connection_done(ok, msg)
            return
        from plugins.wordpress.wp_workers import WordPressConnectionTestWorker
        worker = WordPressConnectionTestWorker(url, user, pwd, parent=self)
        self._conn_test_worker = worker
        worker.finished_signal.connect(self._on_test_connection_done)
        worker.finished.connect(worker.deleteLater)
        worker.start()

    def _on_test_connection_done(self, ok: bool, msg: str):
        self._conn_test_worker = None
        try:
            self.test_btn.setEnabled(True)
            if ok:
                self.status_label.setText(f"✓ {msg}")
                self.status_label.setStyleSheet("color: #2ea44f; font-weight: bold;")
            else:
                self.status_label.setText(f"✗ {msg}")
                self.status_label.setStyleSheet("color: #e06c75;")
        except RuntimeError:
            pass

    def _cleanup_workers(self):
        worker = getattr(self, "_conn_test_worker", None)
        self._conn_test_worker = None
        if worker is not None:
            try:
                worker.finished_signal.disconnect(self._on_test_connection_done)
            except Exception:
                pass
            try:
                if worker.isRunning():
                    worker.requestInterruption()
                    worker.setParent(None)
                    _DETACHED_WP_CLIENT_WORKERS.add(worker)
                    worker.finished.connect(lambda *_, w=worker: _DETACHED_WP_CLIENT_WORKERS.discard(w))
                    worker.finished.connect(worker.deleteLater)
            except RuntimeError:
                pass

    def closeEvent(self, event):
        self._cleanup_workers()
        super().closeEvent(event)

    def save_preferences(self, dialog=None):
        wp_url = self.url_edit.text().strip()
        wp_user = self.user_edit.text().strip()
        wp_pwd = self.pass_edit.text().strip()

        if wp_url != self.orig_url:
            self.settings.setValue("wp_site_url", wp_url)
        if wp_user != self.orig_user:
            self.settings.setValue("wp_username", wp_user)

        self.settings.setValue("wp_custom_text", self.custom_text_edit.toPlainText())
        self.settings.setValue("wp_custom_text_pos", "bottom" if self.rad_pos_bottom.isChecked() else "top")
        self.settings.setValue("wp_custom_text_no_snippet", self.chk_no_snippet.isChecked())
        self.settings.setValue("wp_custom_text_no_excerpt", self.chk_no_excerpt.isChecked())
        if hasattr(self, "chk_wp_yt_stop_at_end"):
            self.settings.setValue("wp_yt_stop_at_story_end", self.chk_wp_yt_stop_at_end.isChecked())
        if hasattr(self, "rad_wp_yt_pos_bottom"):
            self.settings.setValue("wp_yt_embed_placement", "bottom" if self.rad_wp_yt_pos_bottom.isChecked() else "top")

        if hasattr(self, "layout_style_combo") and self.layout_style_combo:
            style_val = self.layout_style_combo.currentData() or "tabs"
            self.settings.setValue("wordpress_layout_style", style_val)
        if hasattr(self, "chk_wp_show_preflight"):
            self.settings.setValue("wp_show_preflight_checks", "true" if self.chk_wp_show_preflight.isChecked() else "false")
        if hasattr(self, "chk_wp_show_tags_field"):
            self.settings.setValue("wp_show_tags_field", "true" if self.chk_wp_show_tags_field.isChecked() else "false")

        if wp_user and wp_pwd and (wp_user != self.orig_user or wp_pwd != self.orig_pwd):
            saved_in_keyring = _set_wp_password(wp_user, wp_pwd)
            if not saved_in_keyring and dialog:
                QMessageBox.warning(
                    dialog,
                    "System Credential Storage Unavailable",
                    "Your operating system's secure credential storage (keyring) is not "
                    "available on this machine, so the WordPress application password has "
                    "been saved locally instead, encrypted with a key derived from this "
                    "machine.",
                )


def _group_segments_into_paragraphs(segments: list, min_words: int = 65) -> list:
    """Group consecutive segments with same speaker into natural paragraph blocks."""
    if not segments:
        return []
    blocks = []
    curr_words = []
    curr_speaker = None

    try:
        from core_utils import is_sentence_end
    except ImportError:
        def is_sentence_end(w: str, next_word: str = None, language: str = None) -> bool:  # type: ignore
            clean = str(w or "").strip().rstrip("\"'’”»)")
            return bool(clean and clean[-1] in ".?!")

    def flush():
        nonlocal curr_words, curr_speaker
        if not curr_words:
            return
        p_text = " ".join(curr_words).strip()
        if p_text:
            blocks.append({
                "speaker": curr_speaker or "",
                "text": p_text,
                "is_speaker_change": True,
            })
        curr_words = []

    non_empty_segs = []
    for seg in segments:
        t = (seg.get("text") or "").strip()
        if t:
            non_empty_segs.append(((seg.get("speaker") or "").strip(), t))

    for seg_i, (spk, text) in enumerate(non_empty_segs):
        # Inherit current speaker over short unassigned gaps
        if not spk and curr_speaker:
            spk = curr_speaker

        if curr_speaker is None:
            curr_speaker = spk
        if spk != curr_speaker:
            flush()
            curr_speaker = spk

        words = text.split()
        next_seg_first_word = None
        if seg_i + 1 < len(non_empty_segs):
            nxt_spk, nxt_text = non_empty_segs[seg_i + 1]
            eff_nxt_spk = nxt_spk or spk
            if eff_nxt_spk == curr_speaker:
                nxt_parts = nxt_text.split()
                if nxt_parts:
                    next_seg_first_word = nxt_parts[0]

        for w_idx, w in enumerate(words):
            curr_words.append(w)
            next_w = words[w_idx + 1] if (w_idx + 1) < len(words) else next_seg_first_word
            if len(curr_words) >= min_words and is_sentence_end(w, next_word=next_w):
                flush()

    flush()
    return blocks


def _build_audio_fade_filter(
    duration: float,
    fade_in: float = 0.0,
    fade_out: float = 0.0,
    fade_curve: str = "linear",
) -> list[str]:
    """Construct FFmpeg afade audio filter chain for story clips."""
    try:
        from export.audio import build_audio_fade_filter
        return build_audio_fade_filter(duration, fade_in, fade_out, fade_curve)
    except Exception:
        pass
    filters = []
    dur = max(0.0, float(duration))
    fin = max(0.0, min(float(fade_in or 0.0), dur))
    fout = max(0.0, min(float(fade_out or 0.0), max(0.0, dur - fin)))
    curve_map = {
        "linear": "tri",
        "exponential": "log",
        "logarithmic": "log",
        "s_curve": "qsin",
    }
    c_param = curve_map.get(str(fade_curve).lower(), "tri")
    if fin > 0:
        filters.append(f"afade=t=in:ss=0:d={fin:.3f}:curve={c_param}")
    if fout > 0:
        fout_start = max(0.0, dur - fout)
        filters.append(f"afade=t=out:st={fout_start:.3f}:d={fout:.3f}:curve={c_param}")
    return filters


def execute_wordpress_upload(
    main_window: Any,
    client: WordPressClient,
    post_title: str = "Draft Story",
    post_excerpt: str = "",
    start: float | None = None,
    end: float | None = None,
    task_label: str = "Draft Story",
    include_english: bool = True,
    include_spanish: bool = False,
    spanish_presentation: str = "accordion",
    primary_language: str = "en",
    author_ids: list[int] | None = None,
    author_term_ids: list[int] | None = None,
    category_ids: list[int] | None = None,
    show_completion_dialog: bool = False,
    media_filename: str | None = None,
    progress_callback=None,
    featured_image_path: str | None = None,
    parent_episode_info: dict | None = None,
    link_parent_episode: bool = True,
    parent_episode_template: str = "",
    parent_episode_pos: str = "top",
    include_audio: bool = True,
    fade_in: float = 0.0,
    fade_out: float = 0.0,
    fade_curve: str = "linear",
    apply_fades: bool = True,
    accordion_pos: str = "top",
    is_podcast: bool = False,
    podcast_feed: str = "default",
    podcast_feed_id: int | None = None,
    podcast_feed_ids: list[int] | None = None,
    podcast_feeds: list[str] | None = None,
    podcast_episode_type: str = "full",
    podcast_season: str | int | None = None,
    podcast_episode_number: str | int | None = None,
    youtube_url: str = "",
    youtube_stop_at_end: bool = False,
    youtube_placement: str = "top",
    youtube_use_story_time: bool = True,
    existing_post_id: int | None = None,
    replace_existing_audio_and_podcast: bool = True,
    update_scope: str = "full",
    post_status: str = "draft",
    publication_date: str | None = None,
    post_slug: str | None = None,
    featured_image_caption: str = "",
    featured_image_alt_text: str = "",
    custom_notice: str | None = None,
    notice_placement: str | None = None,
    save_local_mp3_dir: str | Path | None = None,
    mp3_quality: str | None = None,
    tags: list[str | int] | None = None,
    tag_ids: list[int] | None = None,
) -> dict:
    """Extract media clip, upload to WordPress media library, and create or update a post."""
    def report_progress(step: int, description: str) -> None:
        if progress_callback:
            try:
                progress_callback(step, 4, description)
            except Exception:
                pass

    is_updating_existing = bool(existing_post_id and int(existing_post_id) > 0)
    eff_update_scope = str(update_scope or "full").strip().lower() if is_updating_existing else "full"
    if eff_update_scope not in ("full", "transcript_only", "audio_only"):
        eff_update_scope = "full"
    if eff_update_scope == "transcript_only":
        skip_audio_for_existing = True
        include_audio = False
    elif eff_update_scope == "audio_only":
        skip_audio_for_existing = False
        include_audio = True
        replace_existing_audio_and_podcast = True
    else:
        skip_audio_for_existing = bool(is_updating_existing and not replace_existing_audio_and_podcast)

    audio_src = getattr(main_window, "audio_file", None)
    if include_audio and not skip_audio_for_existing and (not audio_src or not Path(audio_src).exists()):
        raise RuntimeError("No media file is loaded in the active project to export.")

    media_url = ""
    featured_media_id = None
    media_attachment_id = None
    media_filesize = None
    saved_local_mp3_path: Optional[str] = None

    # Upload featured image if selected (skip in transcript_only / audio_only modes)
    if eff_update_scope == "full" and featured_image_path and Path(featured_image_path).is_file():
        try:
            report_progress(1, "Uploading featured image…")
            img_item = client.upload_media(featured_image_path, filename=Path(featured_image_path).name)
            if isinstance(img_item, dict):
                featured_media_id = img_item.get("id")
        except Exception as exc:
            if hasattr(main_window, "log_activity"):
                main_window.log_activity(f"[WORDPRESS WARNING] Failed to upload featured image: {exc}")

        img_caption = str(featured_image_caption or "").strip()
        img_alt = str(featured_image_alt_text or "").strip()
        if featured_media_id and (img_caption or img_alt) and hasattr(client, "update_media_metadata"):
            try:
                client.update_media_metadata(
                    int(featured_media_id),
                    caption=img_caption or None,
                    alt_text=img_alt or None,
                )
            except Exception as meta_exc:
                if hasattr(main_window, "log_activity"):
                    main_window.log_activity(
                        f"[WORDPRESS WARNING] Featured image uploaded (ID {featured_media_id}), but setting caption/alt text failed: {meta_exc}"
                    )

    # Prepare media file (if include_audio enabled, audio exists, and not preserving existing post audio)
    if skip_audio_for_existing:
        report_progress(1, "Preserving existing episode audio & podcast metadata…")
    elif include_audio and audio_src and Path(audio_src).exists():
        report_progress(1, "Preparing audio for WordPress…")
        temp_audio = None
        temp_dir = None
        try:
            target_media = str(audio_src)
            source_suffix = Path(audio_src).suffix.lower()
            needs_clip = (start is not None and end is not None)
            needs_mp3 = source_suffix == ".wav"
            clip_dur = max(0.0, float(end) - float(start or 0.0)) if needs_clip else (
                float(getattr(main_window, "duration", 0.0) or 0.0)
            )
            fin = float(fade_in or 0.0) if apply_fades else 0.0
            fout = float(fade_out or 0.0) if apply_fades else 0.0
            has_fades = bool(apply_fades and (fin > 0.0 or fout > 0.0) and clip_dur > 0.0)

            if needs_clip or needs_mp3 or has_fades:
                status_desc = "Rendering audio clip with fades for WordPress…" if has_fades else "Converting audio to MP3…"
                report_progress(1, status_desc)
                temp_dir = Path(tempfile.mkdtemp(prefix="rtvs_wp_"))
                base = Path(safe_filename(media_filename or post_title or "audio_clip")).stem
                if needs_clip:
                    temp_audio = temp_dir / f"{base}_{int(start or 0)}_{int(end or 0)}.mp3"
                else:
                    temp_audio = temp_dir / f"{base}.mp3"
                ff = ffmpeg_path()
                if not ff:
                    raise RuntimeError("FFmpeg is required to convert audio for WordPress export, but FFmpeg was not found.")
                cmd = [str(ff), "-y"]
                if needs_clip:
                    cmd.extend(["-ss", str(max(0.0, float(start or 0.0)))])
                cmd.extend(["-i", str(audio_src)])
                if needs_clip and end is not None:
                    cmd.extend(["-t", str(clip_dur)])

                if has_fades:
                    af_chain = _build_audio_fade_filter(clip_dur, fin, fout, fade_curve)
                    if af_chain:
                        cmd.extend(["-af", ",".join(af_chain)])

                from export.mp3_quality import build_mp3_ffmpeg_codec_args
                mp3_codec_args = build_mp3_ffmpeg_codec_args(
                    mp3_quality,
                    settings_store=getattr(main_window, "settings_store", None),
                )
                cmd.extend(["-vn", *mp3_codec_args, str(temp_audio)])
                flags = subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0
                res = subprocess.run(
                    cmd,
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    timeout=120,
                    creationflags=flags,
                )
                if res.returncode != 0 or not temp_audio.exists() or temp_audio.stat().st_size == 0:
                    raw_err = res.stderr.strip() if res.stderr else "Unknown error"
                    err_lines = [ln.strip() for ln in raw_err.splitlines() if ln.strip()]
                    compact_err = " | ".join(err_lines[-3:]) if err_lines else raw_err[:300]
                    raise RuntimeError(f"FFmpeg audio preparation failed: {compact_err}")
                target_media = str(temp_audio)

            # Embed project ID3 tags (title, artist, show/album, artwork, and full-episode chapters)
            # into prepared MP3s before saving local copies or uploading—without mutating the source file.
            if Path(target_media).suffix.lower() == ".mp3" and Path(target_media).is_file():
                try:
                    from id3_tags import (
                        apply_mp3_export_id3_tags,
                        build_chapters_from_stories,
                        get_project_id3_tags,
                        has_any_id3_tags,
                    )

                    proj_id3 = get_project_id3_tags(main_window)
                    chapters = None
                    if not needs_clip:
                        stories_list = getattr(main_window, "stories", None) or []
                        if stories_list:
                            chapters = build_chapters_from_stories(stories_list)

                    if temp_audio is None and (has_any_id3_tags(proj_id3) or chapters):
                        temp_dir = Path(tempfile.mkdtemp(prefix="rtvs_wp_"))
                        base = Path(safe_filename(media_filename or post_title or "audio")).stem
                        temp_audio = temp_dir / f"{base}.mp3"
                        shutil.copy2(str(target_media), str(temp_audio))
                        target_media = str(temp_audio)

                    if temp_audio is not None and Path(target_media).is_file():
                        pf = getattr(main_window, "project_file", None)
                        fallback_album = Path(str(pf)).stem if pf else ""
                        apply_mp3_export_id3_tags(
                            target_media,
                            proj_id3,
                            fallback_title=str(post_title or "").strip(),
                            fallback_album=fallback_album,
                            is_story_clip=bool(needs_clip),
                            default_empty_title=str(post_title or "").strip(),
                            chapters=chapters,
                            log_cb=getattr(main_window, "log_activity", None),
                        )
                except Exception as id3_exc:
                    if hasattr(main_window, "log_activity"):
                        main_window.log_activity(
                            f"[WORDPRESS WARNING] ID3 tagging skipped for '{post_title}': {id3_exc}",
                            "warning",
                        )

            # Upload Media to WordPress
            report_progress(2, "Uploading audio to WordPress media library…")
            upload_name = media_filename or f"{safe_filename(post_title or 'audio')}.mp3"

            # Optional: save a local copy of the prepared MP3 before temp cleanup
            if save_local_mp3_dir and Path(target_media).is_file():
                try:
                    dest_dir = Path(save_local_mp3_dir)
                    dest_dir.mkdir(parents=True, exist_ok=True)
                    src_path = Path(target_media)
                    base_name = Path(upload_name).name or src_path.name
                    if not Path(base_name).suffix and src_path.suffix:
                        base_name = f"{base_name}{src_path.suffix}"
                    dest_path = dest_dir / base_name
                    if src_path.resolve() != dest_path.resolve():
                        shutil.copy2(str(src_path), str(dest_path))
                    if dest_path.is_file() and dest_path.stat().st_size > 0:
                        saved_local_mp3_path = str(dest_path)
                        if hasattr(main_window, "log_activity"):
                            main_window.log_activity(f"[WORDPRESS] Saved local MP3 copy: {dest_path}")
                except Exception as copy_exc:
                    if hasattr(main_window, "log_activity"):
                        main_window.log_activity(
                            f"[WORDPRESS WARNING] Failed to save local MP3 copy for '{post_title}': {copy_exc}",
                            "warning",
                        )
            media_attachment_id = None
            media_filesize = None
            try:
                media_item = client.upload_media(target_media, filename=upload_name)
                media_url = ""
                if isinstance(media_item, dict):
                    media_attachment_id = media_item.get("id")
                    media_details = media_item.get("media_details")
                    if isinstance(media_details, dict):
                        media_filesize = media_details.get("filesize")
                    if not media_filesize and Path(target_media).exists():
                        media_filesize = Path(target_media).stat().st_size
                    guid_data = media_item.get("guid")
                    guid_url = ""
                    if isinstance(guid_data, dict):
                        guid_url = guid_data.get("rendered", "")
                    elif isinstance(guid_data, str):
                        guid_url = guid_data
                    media_url = media_item.get("source_url") or guid_url
            except Exception as media_exc:
                if hasattr(main_window, "log_activity"):
                    main_window.log_activity(f"[WORDPRESS WARNING] Audio upload failed for '{post_title}': {media_exc}", "warning")
                media_url = ""
        finally:
            if temp_dir and temp_dir.exists():
                shutil.rmtree(temp_dir, ignore_errors=True)
    else:
        report_progress(1, "Text and image export mode (audio upload skipped)…")

    # 3. Prepare Post Content
    report_progress(3, "Preparing post content and formatting transcript…")
    content_parts = []
    is_video = bool(getattr(main_window, "current_media_is_video", False))
    if media_url:
        if is_podcast:
            # Podcast Episode: Seriously Simple Podcasting (Castos) dynamically injects
            # the rich Castos player (with series artwork, episode title, dark mode skin,
            # and controls) via its the_content filter based on the post's podcast metadata.
            # Omitting manual audio / shortcode blocks ensures SSP displays its rich player
            # rather than falling back to the legacy compact [ss_player] HTML5 bar.
            pass
        elif is_video:
            content_parts.append(
                f'<!-- wp:video -->\n<figure class="wp-block-video"><video controls src="{media_url}"></video></figure>\n<!-- /wp:video -->'
            )
        else:
            content_parts.append(
                f'<!-- wp:audio -->\n<figure class="wp-block-audio"><audio controls src="{media_url}"></audio></figure>\n<!-- /wp:audio -->'
            )

    # Optional YouTube Video Embed Block
    yt_embed_block = ""
    if youtube_url:
        from plugins.wordpress.youtube_embed import build_youtube_embed_block, extract_youtube_video_id
        vid_id, url_t = extract_youtube_video_id(youtube_url)
        if vid_id:
            st_param = None
            if youtube_use_story_time and start is not None:
                st_param = float(start)
            elif url_t is not None and url_t > 0:
                st_param = float(url_t)

            en_param = float(end) if (youtube_stop_at_end and end is not None) else None
            yt_embed_block = build_youtube_embed_block(
                video_id=vid_id,
                start_sec=st_param,
                end_sec=en_param,
                stop_at_end=youtube_stop_at_end,
            )
            # If top placement, insert player at top of content_parts (immediately following any local audio/video player)
            if youtube_placement != "bottom":
                content_parts.append(yt_embed_block)

    # Parent Episode Cross-Linking Notice (if provided and enabled)
    parent_notice_html = ""
    if parent_episode_info and link_parent_episode:
        ep_title = parent_episode_info.get("title") or "Full Episode"
        ep_url = parent_episode_info.get("link") or ""
        parent_notice_html = format_parent_episode_notice(
            episode_title=ep_title,
            episode_url=ep_url,
            template=parent_episode_template,
        )

    # Transcript extraction
    raw_transcript = getattr(main_window, "transcript", None)
    if isinstance(raw_transcript, dict):
        full_transcript = raw_transcript.get("segments", []) or []
    elif isinstance(raw_transcript, list):
        full_transcript = raw_transcript
    else:
        full_transcript = []

    clip_transcript = []
    if hasattr(main_window, "transcript_for_range") and callable(main_window.transcript_for_range):
        try:
            clip_transcript = main_window.transcript_for_range(start, end)
        except Exception:
            clip_transcript = []

    if not clip_transcript and full_transcript:
        for idx, seg in enumerate(full_transcript):
            if not isinstance(seg, dict):
                continue
            seg_start = float(seg.get("start", 0.0))
            seg_end = float(seg.get("end", seg_start))
            if start is not None and end is not None:
                if seg_end <= start or seg_start >= end:
                    continue
                c_seg = dict(seg)
                c_seg["_source_index"] = idx
                clip_transcript.append(c_seg)
            else:
                c_seg = dict(seg)
                c_seg["_source_index"] = idx
                clip_transcript.append(c_seg)

    # Optional plain text fallback when no segments are available
    plain_text = ""
    if not clip_transcript:
        if isinstance(raw_transcript, dict) and raw_transcript.get("text"):
            plain_text = str(raw_transcript.get("text", "")).strip()
        elif isinstance(raw_transcript, str):
            plain_text = raw_transcript.strip()
        elif hasattr(main_window, "_get_transcript_text_slice") and callable(main_window._get_transcript_text_slice):
            try:
                plain_text = str(main_window._get_transcript_text_slice(start, end) or "").strip()
            except Exception:
                plain_text = ""
        elif hasattr(main_window, "transcript_view") and hasattr(main_window.transcript_view, "toPlainText"):
            # Guard against touching QTextEdit off the Qt GUI thread (WordPressUploadWorker runs on a background QThread).
            _app = QApplication.instance() if QApplication is not None else None
            if _app is None or QThread.currentThread() == _app.thread():
                plain_text = str(main_window.transcript_view.toPlainText() or "").strip()

    src_code = main_window.source_language_code() if hasattr(main_window, "source_language_code") else "en"

    # Robust detection of whether the source audio/transcript is Spanish vs English
    source_is_spanish = (src_code == "es")

    translations_dict = getattr(main_window, "translations", {}) or {}
    if not isinstance(translations_dict, dict):
        translations_dict = {}

    # Spanish translation source (when source audio/transcript is English)
    spanish_segments = []
    if include_spanish and not source_is_spanish:
        es_item = translations_dict.get("en-es") or translations_dict.get("en_es")
        if not es_item and hasattr(main_window, "get_translation_item") and callable(main_window.get_translation_item):
            es_item = main_window.get_translation_item("en", "es")
        if isinstance(es_item, dict):
            spanish_segments = es_item.get("segments", []) or []

    # English translation source (when source audio/transcript is Spanish)
    english_segments = []
    if include_english and source_is_spanish:
        en_item = translations_dict.get("es-en") or translations_dict.get("es_en")
        if not en_item and hasattr(main_window, "get_translation_item") and callable(main_window.get_translation_item):
            en_item = main_window.get_translation_item("es", "en")
        if isinstance(en_item, dict):
            english_segments = en_item.get("segments", []) or []

    def language_blocks(lang_code: str):
        blocks = []
        if clip_transcript:
            lang_segs = []
            for idx, seg in enumerate(clip_transcript):
                if not isinstance(seg, dict):
                    continue
                text = ""
                s_idx = seg.get("_source_index", idx)
                if lang_code == "en":
                    if source_is_spanish:
                        # Original is Spanish; English is in the translation
                        if isinstance(seg.get("translations"), dict):
                            text = str(seg.get("translations", {}).get("en", "") or "").strip()
                        if not text and english_segments and 0 <= s_idx < len(english_segments):
                            t_seg = english_segments[s_idx]
                            if isinstance(t_seg, dict):
                                text = str(t_seg.get("text", "") or "").strip()
                    else:
                        # Original is English
                        text = str(seg.get("text", "") or "").strip()
                elif lang_code == "es":
                    if source_is_spanish:
                        # Original is Spanish
                        text = str(seg.get("text", "") or "").strip()
                    else:
                        # Original is English; Spanish is in the translation
                        if isinstance(seg.get("translations"), dict):
                            text = str(seg.get("translations", {}).get("es", "") or "").strip()
                        if not text and spanish_segments and 0 <= s_idx < len(spanish_segments):
                            t_seg = spanish_segments[s_idx]
                            if isinstance(t_seg, dict):
                                text = str(t_seg.get("text", "") or "").strip()
                if not text:
                    continue

                speaker = ""
                if hasattr(main_window, "get_effective_speaker_name") and callable(main_window.get_effective_speaker_name):
                    speaker = main_window.get_effective_speaker_name(s_idx, seg)
                elif hasattr(main_window, "speaker_for_segment") and callable(main_window.speaker_for_segment):
                    speaker = main_window.speaker_for_segment(seg)
                if not speaker:
                    speaker = str(seg.get("speaker", "") or "").strip()

                is_source_lang = (lang_code == ("es" if source_is_spanish else "en"))
                lang_segs.append({
                    "speaker": speaker,
                    "text": text,
                    "start": seg.get("start"),
                    "end": seg.get("end"),
                    "_source_index": s_idx,
                    "words": seg.get("words", []) if is_source_lang else [],
                })

            if lang_segs:
                if hasattr(main_window, "build_story_blocks") and callable(main_window.build_story_blocks):
                    para_blocks = main_window.build_story_blocks(lang_segs)
                else:
                    para_blocks = _group_segments_into_paragraphs(lang_segs)

                last_speaker = None
                for block in para_blocks:
                    spk = (block.get("speaker") or "").strip()
                    raw_p = (block.get("text") or "").strip()
                    if not raw_p:
                        continue
                    # Clean internal newlines to prevent wpautop from injecting stray line breaks
                    clean_p = " ".join(raw_p.split())
                    if not clean_p:
                        continue
                    is_change = block.get("is_speaker_change", (spk != last_speaker))
                    prefix = f"<strong>{html.escape(spk)}:</strong> " if (spk and is_change and spk != last_speaker) else ""
                    if spk:
                        last_speaker = spk
                    formatted_text = format_rich_text_to_html(clean_p)
                    blocks.append(f"<!-- wp:paragraph -->\n<p>{prefix}{formatted_text}</p>\n<!-- /wp:paragraph -->")
        elif plain_text and lang_code == ("es" if source_is_spanish else "en"):
            clean_plain = [p.strip() for p in plain_text.split("\n\n") if p.strip()]
            for p_chunk in clean_plain:
                clean_chunk = " ".join(p_chunk.split())
                if clean_chunk:
                    formatted_text = format_rich_text_to_html(clean_chunk)
                    blocks.append(f"<!-- wp:paragraph -->\n<p>{formatted_text}</p>\n<!-- /wp:paragraph -->")
        return blocks

    en_blocks = language_blocks("en") if include_english else []
    es_blocks = language_blocks("es") if include_spanish else []

    if en_blocks and es_blocks:
        # Determine primary vs secondary blocks based on user-selected primary_language
        if primary_language == "es":
            primary_blocks = es_blocks
            secondary_blocks = en_blocks
            btn_text = "Read in English"
            secondary_heading = "English"
        else:
            primary_blocks = en_blocks
            secondary_blocks = es_blocks
            btn_text = "Leer en Español"
            secondary_heading = "Español"

        if spanish_presentation == "accordion":
            summary_btn_style = (
                "display: inline-block; padding: 8px 18px; background-color: #0073aa; "
                "color: #ffffff; border-radius: 4px; font-weight: bold; cursor: pointer; "
                "margin-bottom: 16px; user-select: none; list-style: none; outline: none;"
            )
            # Wrap styled <details>/<summary> in a Custom HTML block so WordPress
            # preserves the blue button styling without Gutenberg block validation warnings.
            secondary_inner_html = []
            for blk in secondary_blocks:
                clean_blk = re.sub(r"<!--\s*/?wp:paragraph(?:\s+\{.*?\})?\s*-->", "", blk).strip()
                if clean_blk:
                    secondary_inner_html.append(clean_blk)
            accordion_html = (
                f'<!-- wp:html -->\n'
                f'<details class="rtvs-language-accordion" style="margin-top: 24px; margin-bottom: 24px;">\n'
                f'<summary role="button" style="{summary_btn_style}">{btn_text}</summary>\n'
                + "\n".join(secondary_inner_html)
                + '\n</details>\n<!-- /wp:html -->'
            )
            accordion_blocks = [accordion_html]

            pos_choice = str(accordion_pos or "top").strip().lower()
            if pos_choice == "bottom":
                # Primary story blocks placed first, accordion toggle below transcript
                content_parts.extend(primary_blocks)
                content_parts.extend(accordion_blocks)
            else:
                # Accordion toggle placed at top before the transcript blocks
                content_parts.extend(accordion_blocks)
                content_parts.extend(primary_blocks)
        elif spanish_presentation == "es_first":
            # User explicitly chose Spanish first
            content_parts.extend(es_blocks)
            content_parts.append('<!-- wp:heading -->\n<h2 class="wp-block-heading">English</h2>\n<!-- /wp:heading -->')
            content_parts.extend(en_blocks)
        elif spanish_presentation == "en_first":
            # User explicitly chose English first
            content_parts.extend(en_blocks)
            content_parts.append('<!-- wp:heading -->\n<h2 class="wp-block-heading">Español</h2>\n<!-- /wp:heading -->')
            content_parts.extend(es_blocks)
        else:
            # Default to primary language first
            content_parts.extend(primary_blocks)
            content_parts.append(f'<!-- wp:heading -->\n<h2 class="wp-block-heading">{secondary_heading}</h2>\n<!-- /wp:heading -->')
            content_parts.extend(secondary_blocks)
    elif en_blocks:
        content_parts.extend(en_blocks)
    elif es_blocks:
        content_parts.extend(es_blocks)

    # If bottom placement, append YouTube video embed block after transcript
    if yt_embed_block and youtube_placement == "bottom":
        content_parts.append(yt_embed_block)

    # Calculate top media players offset for header notices
    top_media_offset = 0
    if media_url:
        top_media_offset += 1
    if yt_embed_block and youtube_placement != "bottom":
        top_media_offset += 1

    # Optional Custom Notice Text
    settings = QSettings(INTERNAL_APP_ID, INTERNAL_APP_ID)
    if custom_notice is not None:
        custom_text = str(custom_notice or "").strip()
    else:
        custom_text = str(
            settings.value("wp_custom_text", "")
            or settings.value("wp_custom_notice", "")
            or ""
        ).strip()
    if notice_placement is not None:
        custom_pos = str(notice_placement or "top").strip().lower()
    else:
        custom_pos = str(
            settings.value("wp_custom_text_pos", "")
            or settings.value("wp_notice_placement", "top")
            or "top"
        ).strip().lower()
    no_snippet = str(settings.value("wp_custom_text_no_snippet", "true")).lower() in ("true", "1", "yes")

    if custom_text:
        text_formatted = format_rich_text_to_html(custom_text).replace("\n\n", "</p><p>").replace("\n", "<br/>")
        inner_html = f'<p style="margin: 0;">{text_formatted}</p>'
        snippet_attr = ' data-nosnippet="true"' if no_snippet else ""
        google_wrap_start = "<!--googleoff: all-->\n" if no_snippet else ""
        google_wrap_end = "\n<!--googleon: all-->" if no_snippet else ""
        custom_html = (
            f'<!-- wp:html -->\n'
            f'<div{snippet_attr} class="rtvs-custom-notice" style="margin: 24px 0 18px 0; padding-top: 12px; border-top: 1px solid rgba(128, 128, 128, 0.14); font-size: 0.85em; font-style: italic; opacity: 0.7;">\n'
            f'{google_wrap_start}{inner_html}{google_wrap_end}\n'
            f'</div>\n<!-- /wp:html -->'
        )
        if custom_pos == "top":
            insert_idx = min(len(content_parts), top_media_offset)
            content_parts.insert(insert_idx, custom_html)
        else:
            content_parts.append(custom_html)

    # Insert Parent Episode Link Notice if top or bottom
    if parent_notice_html:
        if parent_episode_pos == "bottom":
            content_parts.append(parent_notice_html)
        else:
            # Place right after media player(s) (and custom top notice if any)
            insert_idx = min(len(content_parts), top_media_offset)
            if custom_text and custom_pos == "top" and len(content_parts) > insert_idx:
                insert_idx += 1
            content_parts.insert(insert_idx, parent_notice_html)

    full_content = "\n".join(part.strip() for part in content_parts if part and str(part).strip())

    # Fallback: if post excerpt is empty, generate from primary language blocks
    if not post_excerpt:
        clean_para_texts = []
        for b in (primary_blocks if (en_blocks and es_blocks) else (en_blocks or es_blocks)):
            m = re.search(r"<p>(?:<strong>.*?</strong>\s*)?(.*?)</p>", b, re.DOTALL)
            if m:
                raw_b = re.sub(r"<[^>]+>", "", m.group(1)).strip()
                if raw_b:
                    clean_para_texts.append(raw_b)
        if clean_para_texts:
            post_excerpt = generate_wp_excerpt(" ".join(clean_para_texts), 55)

    # 4. Create or Update Post
    from plugins.wordpress.episode_updater import normalize_wp_iso_date
    iso_date = normalize_wp_iso_date(publication_date) if publication_date else None
    effective_status = (post_status or ("publish" if is_updating_existing else "draft")).strip() or "draft"

    castos_meta = None
    podcast_series_ids: list[int] = []
    if not skip_audio_for_existing:
        if is_podcast and media_url:
            from plugins.wordpress.castos import build_castos_post_meta
            clip_duration = clip_dur if "clip_dur" in locals() else float(getattr(main_window, "duration", 0.0) or 0.0)
            castos_meta = build_castos_post_meta(
                audio_url=media_url,
                attachment_id=media_attachment_id,
                duration_seconds=clip_duration,
                filesize_bytes=media_filesize,
                feed_slug=podcast_feed,
                episode_type=podcast_episode_type,
                season=podcast_season,
                episode_number=podcast_episode_number,
            )

        # Resolve podcast_series_ids (supports multiple series selection)
        if podcast_feed_ids:
            podcast_series_ids = [int(x) for x in podcast_feed_ids if int(x) > 0]
        elif podcast_feed_id and int(podcast_feed_id) > 0:
            podcast_series_ids = [int(podcast_feed_id)]

        if is_podcast and not podcast_series_ids and podcast_feed:
            try:
                from plugins.wordpress.castos import fetch_castos_feeds
                feeds = fetch_castos_feeds(client)
                for f in feeds:
                    if isinstance(f, dict) and f.get("slug") == podcast_feed and f.get("id"):
                        podcast_series_ids = [int(f["id"])]
                        break
            except Exception:
                pass

    resolved_tag_ids: list[int] = []
    if eff_update_scope == "full" and (tag_ids or tags):
        seen_tids: set[int] = set()
        for tid in (tag_ids or []):
            try:
                iv = int(tid)
            except (TypeError, ValueError):
                continue
            if iv > 0 and iv not in seen_tids:
                seen_tids.add(iv)
                resolved_tag_ids.append(iv)
        if tags:
            try:
                if hasattr(client, "resolve_or_create_tag_ids") and callable(client.resolve_or_create_tag_ids):
                    for tid in (client.resolve_or_create_tag_ids(list(tags)) or []):
                        iv = int(tid)
                        if iv > 0 and iv not in seen_tids:
                            seen_tids.add(iv)
                            resolved_tag_ids.append(iv)
                else:
                    for raw_t in tags:
                        try:
                            iv = int(raw_t)
                        except (TypeError, ValueError):
                            continue
                        if iv > 0 and iv not in seen_tids:
                            seen_tids.add(iv)
                            resolved_tag_ids.append(iv)
            except Exception as tag_exc:
                if hasattr(main_window, "log_activity"):
                    main_window.log_activity(
                        f"[WORDPRESS WARNING] Could not resolve tags for '{post_title}': {tag_exc}",
                        "warning",
                    )

    if is_updating_existing and eff_update_scope in ("transcript_only", "audio_only"):
        from plugins.wordpress.episode_lookup import (
            replace_wp_audio_in_content,
            resolve_wp_post_from_url,
            splice_wp_transcript_into_content,
        )
        existing_html = ""
        try:
            fetched_post = resolve_wp_post_from_url(client, str(existing_post_id))
            if isinstance(fetched_post, dict):
                existing_html = str(fetched_post.get("raw_content") or "")
        except Exception:
            existing_html = ""

        if eff_update_scope == "transcript_only":
            # Build transcript-only HTML (exclude audio, YouTube embeds, custom notices, and parent links)
            tr_only_parts = []
            for p in content_parts:
                if "rtvs-custom-notice" in p or (parent_notice_html and p == parent_notice_html):
                    continue
                if "rtvs-language-accordion" in p or "<!-- wp:paragraph -->" in p or "wp-block-heading" in p:
                    tr_only_parts.append(p)
            new_tr_html = "\n".join(part.strip() for part in tr_only_parts if part and str(part).strip())
            if not new_tr_html:
                new_tr_html = "\n".join(part.strip() for part in (en_blocks or es_blocks) if part and str(part).strip())
            final_content = splice_wp_transcript_into_content(existing_html, new_tr_html)
            report_progress(4, f"Updating transcript on WordPress Post #{existing_post_id}…")
            post_data = client.update_post(post_id=int(existing_post_id), content=final_content)
        else:
            # audio_only
            audio_block_html = (
                f'<!-- wp:audio -->\n<figure class="wp-block-audio"><audio controls src="{media_url}"></audio></figure>\n<!-- /wp:audio -->'
                if media_url else ""
            )
            final_content = replace_wp_audio_in_content(existing_html, media_url, new_audio_block=audio_block_html)
            report_progress(4, f"Updating audio on WordPress Post #{existing_post_id}…")
            audio_update_kwargs: dict[str, Any] = {
                "post_id": int(existing_post_id),
                "content": final_content,
            }
            if castos_meta:
                audio_update_kwargs["meta"] = castos_meta
            if podcast_series_ids:
                audio_update_kwargs["podcast_series"] = podcast_series_ids
            post_data = client.update_post(**audio_update_kwargs)
        full_content = final_content
    elif is_updating_existing:
        report_progress(4, f"Updating WordPress Post #{existing_post_id}…")
        update_kwargs: dict[str, Any] = {
            "post_id": int(existing_post_id),
            "title": post_title,
            "content": full_content,
            "excerpt": post_excerpt,
            "status": effective_status,
        }
        if category_ids:
            update_kwargs["category_ids"] = category_ids
        if resolved_tag_ids:
            update_kwargs["tag_ids"] = resolved_tag_ids
        if author_ids:
            update_kwargs["author_ids"] = author_ids
        if author_term_ids:
            update_kwargs["author_term_ids"] = author_term_ids
        if featured_media_id is not None:
            update_kwargs["featured_media_id"] = featured_media_id
        if iso_date:
            update_kwargs["date"] = iso_date
        if post_slug:
            update_kwargs["slug"] = post_slug
        if replace_existing_audio_and_podcast:
            if castos_meta:
                update_kwargs["meta"] = castos_meta
            if podcast_series_ids:
                update_kwargs["podcast_series"] = podcast_series_ids
        post_data = client.update_post(**update_kwargs)
    else:
        report_progress(4, "Creating WordPress draft…")
        create_kwargs: dict[str, Any] = {
            "title": post_title,
            "content": full_content,
            "excerpt": post_excerpt,
            "status": effective_status,
            "category_ids": category_ids,
            "author_ids": author_ids,
            "author_term_ids": author_term_ids,
            "featured_media_id": featured_media_id,
        }
        if resolved_tag_ids:
            create_kwargs["tag_ids"] = resolved_tag_ids
        if iso_date:
            create_kwargs["date"] = iso_date
        if post_slug:
            create_kwargs["slug"] = post_slug
        if castos_meta:
            create_kwargs["meta"] = castos_meta
        if podcast_series_ids:
            create_kwargs["podcast_series"] = podcast_series_ids
        post_data = client.create_post(**create_kwargs)

    if isinstance(post_data, dict):
        post_data["_generated_content"] = full_content
        post_data["_is_podcast"] = is_podcast
        post_data["_podcast_feed"] = podcast_feed
        post_data["_media_attachment_id"] = media_attachment_id
        post_data["_media_url"] = media_url
        post_data["_updated_existing"] = is_updating_existing
        post_data["_status"] = effective_status
        if saved_local_mp3_path:
            post_data["_local_mp3_path"] = saved_local_mp3_path
        if castos_meta:
            post_data["_castos_meta"] = castos_meta

    post_id = post_data.get("id") if isinstance(post_data, dict) else ("Updated" if is_updating_existing else "Draft")
    if hasattr(main_window, "log_activity"):
        pod_note = f" [Podcast: {podcast_feed}]" if is_podcast and not skip_audio_for_existing else ""
        action_word = f"Updated Existing Post #{post_id} ({effective_status})" if is_updating_existing else f"Created Post #{post_id} ({effective_status})"
        main_window.log_activity(f"[WORDPRESS] {action_word}{pod_note}: '{post_title}'")
    return post_data
