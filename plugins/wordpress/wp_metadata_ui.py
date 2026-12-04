"""UI helper for populating WordPress author, category, and podcast feed lists."""
from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QListWidgetItem


def apply_wp_metadata_lists(tab: Any, categories: list, authors: list, podcast_feeds: list) -> None:
    """Populate author, category, and Castos feed widgets from metadata dicts."""
    tab.wp_cached_authors_data = authors or []
    tab.wp_cached_categories_data = categories or []
    tab.wp_cached_podcast_feeds = podcast_feeds or [{"id": 0, "name": "Default Podcast Feed", "slug": "default"}]

    from plugins.wordpress.castos import populate_castos_feeds_combo

    populate_castos_feeds_combo(tab, tab.wp_cached_podcast_feeds)

    tab.wp_author_list.blockSignals(True)
    tab.wp_author_list.clear()
    for author in tab.wp_cached_authors_data:
        if isinstance(author, dict):
            slug = author.get("slug", "")
            slug_str = f" (@{slug})" if slug else ""
            auth_type = author.get("type", "Guest Author" if author.get("is_guest") else "WP User")
            item = QListWidgetItem(f"{author.get('name', 'Unknown Author')}{slug_str} [{auth_type}]")
            item.setData(Qt.ItemDataRole.UserRole, author)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            tab.wp_author_list.addItem(item)
    tab.wp_author_list.blockSignals(False)

    tab.wp_category_list.blockSignals(True)
    tab.wp_category_list.clear()
    for cat in tab.wp_cached_categories_data:
        if isinstance(cat, dict):
            item = QListWidgetItem(cat.get("name", "Unnamed Category"))
            item.setData(Qt.ItemDataRole.UserRole, cat.get("id"))
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            tab.wp_category_list.addItem(item)
    tab.wp_category_list.blockSignals(False)
