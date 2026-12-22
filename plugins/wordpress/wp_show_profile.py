"""WordPress Show Profile sparse default resolution and application helpers.

Applies optional WordPress defaults (categories, tags, authors, podcast episode
status & feed) from a Unified Show Profile onto WordPress export post items.
Fields left blank/None in the Show Profile are always skipped so rotating hosts
and episode-specific metadata remain untouched.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple


def resolve_wp_category_ids(
    wp_cfg: Dict[str, Any],
    cached_categories: Optional[List[Dict[str, Any]]] = None,
) -> List[int]:
    """Resolve WordPress category IDs from profile IDs and/or category names."""
    out: List[int] = []
    seen: set[int] = set()
    for cid in wp_cfg.get("category_ids") or []:
        try:
            iv = int(cid)
        except (TypeError, ValueError):
            continue
        if iv > 0 and iv not in seen:
            seen.add(iv)
            out.append(iv)

    names = [str(n or "").strip().casefold() for n in (wp_cfg.get("category_names") or []) if str(n or "").strip()]
    if names and cached_categories:
        by_name: Dict[str, int] = {}
        for cat in cached_categories:
            if not isinstance(cat, dict):
                continue
            cname = str(cat.get("name") or "").strip().casefold()
            cslug = str(cat.get("slug") or "").strip().casefold()
            try:
                cid = int(cat.get("id") or 0)
            except (TypeError, ValueError):
                cid = 0
            if cid > 0:
                if cname:
                    by_name[cname] = cid
                if cslug:
                    by_name.setdefault(cslug, cid)
        for name_cf in names:
            matched_id = by_name.get(name_cf)
            if matched_id and matched_id not in seen:
                seen.add(matched_id)
                out.append(matched_id)
    return out


def resolve_wp_author_ids(
    wp_cfg: Dict[str, Any],
    cached_authors: Optional[List[Dict[str, Any]]] = None,
) -> Tuple[List[int], List[int]]:
    """Resolve WordPress `(author_ids, author_term_ids)` from profile IDs and/or names."""
    author_ids: List[int] = []
    term_ids: List[int] = []
    seen_a: set[int] = set()
    seen_t: set[int] = set()

    for aid in wp_cfg.get("author_ids") or []:
        try:
            iv = int(aid)
        except (TypeError, ValueError):
            continue
        if iv > 0 and iv not in seen_a:
            seen_a.add(iv)
            author_ids.append(iv)

    for tid in wp_cfg.get("author_term_ids") or []:
        try:
            iv = int(tid)
        except (TypeError, ValueError):
            continue
        if iv > 0 and iv not in seen_t:
            seen_t.add(iv)
            term_ids.append(iv)

    names = [str(n or "").strip().casefold() for n in (wp_cfg.get("author_names") or []) if str(n or "").strip()]
    if names and cached_authors:
        for auth in cached_authors:
            if not isinstance(auth, dict):
                continue
            aname = str(auth.get("name") or auth.get("display_name") or "").strip().casefold()
            if not aname or aname not in names:
                continue
            try:
                aid = int(auth.get("id") or 0)
            except (TypeError, ValueError):
                aid = 0
            try:
                tid = int(auth.get("term_id") or 0)
            except (TypeError, ValueError):
                tid = 0
            if aid > 0 and aid not in seen_a:
                seen_a.add(aid)
                author_ids.append(aid)
            if tid > 0 and tid not in seen_t:
                seen_t.add(tid)
                term_ids.append(tid)

    return author_ids, term_ids


def resolve_wp_podcast_feeds(
    wp_cfg: Dict[str, Any],
    cached_feeds: Optional[List[Dict[str, Any]]] = None,
) -> Tuple[List[int], List[str]]:
    """Resolve `(podcast_feed_ids, podcast_feeds_slugs)` from profile config."""
    feed_ids: List[int] = []
    feed_slugs: List[str] = []
    seen_ids: set[int] = set()
    seen_slugs: set[str] = set()

    for fid in wp_cfg.get("podcast_feed_ids") or []:
        try:
            iv = int(fid)
        except (TypeError, ValueError):
            continue
        if iv > 0 and iv not in seen_ids:
            seen_ids.add(iv)
            feed_ids.append(iv)

    for slug in wp_cfg.get("podcast_feeds") or []:
        s = str(slug or "").strip()
        if s and s.casefold() not in seen_slugs:
            seen_slugs.add(s.casefold())
            feed_slugs.append(s)

    names = [str(n or "").strip().casefold() for n in (wp_cfg.get("podcast_feed_names") or []) if str(n or "").strip()]
    if cached_feeds and (names or feed_ids or feed_slugs):
        for feed in cached_feeds:
            if not isinstance(feed, dict):
                continue
            fname = str(feed.get("name") or "").strip().casefold()
            fslug = str(feed.get("slug") or "").strip()
            try:
                fid = int(feed.get("id") or 0)
            except (TypeError, ValueError):
                fid = 0
            matched = (
                (fid > 0 and fid in seen_ids)
                or (fslug and fslug.casefold() in seen_slugs)
                or (fname and fname in names)
            )
            if matched:
                if fid > 0 and fid not in seen_ids:
                    seen_ids.add(fid)
                    feed_ids.append(fid)
                if fslug and fslug.casefold() not in seen_slugs:
                    seen_slugs.add(fslug.casefold())
                    feed_slugs.append(fslug)

    return feed_ids, feed_slugs


def apply_wp_show_profile_to_posts(
    post_items: List[Dict[str, Any]],
    profile: Optional[Dict[str, Any]],
    *,
    cached_categories: Optional[List[Dict[str, Any]]] = None,
    cached_authors: Optional[List[Dict[str, Any]]] = None,
    cached_feeds: Optional[List[Dict[str, Any]]] = None,
    only_if_empty: bool = False,
) -> Dict[str, Any]:
    """Sparsely apply WordPress defaults from `profile` onto `post_items` in place.

    Any field left empty/None in `profile["wordpress"]` is skipped completely.
    Returns a summary of which fields were applied and which post indices changed.
    """
    summary: Dict[str, Any] = {
        "changed_indices": [],
        "categories_applied": False,
        "tags_applied": False,
        "authors_applied": False,
        "podcast_applied": False,
    }
    if not post_items or not isinstance(profile, dict):
        return summary

    wp_cfg = profile.get("wordpress")
    if not isinstance(wp_cfg, dict):
        return summary

    cat_ids = resolve_wp_category_ids(wp_cfg, cached_categories)
    author_ids, author_term_ids = resolve_wp_author_ids(wp_cfg, cached_authors)
    tags = [str(t or "").strip() for t in (wp_cfg.get("tags") or []) if str(t or "").strip()]
    is_podcast = wp_cfg.get("is_podcast")
    feed_ids, feed_slugs = resolve_wp_podcast_feeds(wp_cfg, cached_feeds)

    has_parent = any(
        bool(p.get("is_parent_episode") or p.get("task_label") == "Full Episode" or p.get("start") is None)
        for p in post_items
    )

    changed: List[int] = []
    for idx, post in enumerate(post_items):
        if not isinstance(post, dict):
            continue
        post_changed = False

        if cat_ids:
            if not only_if_empty or not (post.get("category_ids") or []):
                post["category_ids"] = list(cat_ids)
                summary["categories_applied"] = True
                post_changed = True

        if tags:
            if not only_if_empty or not (post.get("tags") or []):
                post["tags"] = list(tags)
                summary["tags_applied"] = True
                post_changed = True

        if author_ids or author_term_ids:
            if not only_if_empty or (not (post.get("author_ids") or []) and not (post.get("author_term_ids") or [])):
                post["author_ids"] = list(author_ids)
                post["author_term_ids"] = list(author_term_ids)
                summary["authors_applied"] = True
                post_changed = True

        is_parent = bool(
            post.get("is_parent_episode") or post.get("task_label") == "Full Episode" or post.get("start") is None
        )
        podcast_target = is_parent or not has_parent
        if podcast_target and (is_podcast is not None or feed_ids or feed_slugs):
            if is_podcast is not None:
                if not only_if_empty or not post.get("is_podcast"):
                    post["is_podcast"] = bool(is_podcast)
                    summary["podcast_applied"] = True
                    post_changed = True
            if feed_ids or feed_slugs:
                has_existing_feed = bool(post.get("podcast_feed_ids")) or (
                    bool(post.get("podcast_feed")) and str(post.get("podcast_feed")) != "default"
                )
                if not only_if_empty or not has_existing_feed:
                    if feed_ids:
                        post["podcast_feed_ids"] = list(feed_ids)
                        post["podcast_feed_id"] = feed_ids[0]
                    if feed_slugs:
                        post["podcast_feeds"] = list(feed_slugs)
                        post["podcast_feed"] = feed_slugs[0]
                    summary["podcast_applied"] = True
                    post_changed = True

        if post_changed:
            changed.append(idx)

    summary["changed_indices"] = changed
    return summary


def apply_wp_show_profile_to_tab(
    tab_widget: Any,
    profile: Optional[Dict[str, Any]],
    *,
    only_if_empty: bool = False,
) -> Dict[str, Any]:
    """Apply Show Profile WordPress defaults to a live `WordPressExportTabWidget`."""
    if tab_widget is None:
        return {"changed_indices": []}
    posts = getattr(tab_widget, "wp_post_items", None) or []
    summary = apply_wp_show_profile_to_posts(
        posts,
        profile,
        cached_categories=getattr(tab_widget, "wp_cached_categories_data", None),
        cached_authors=getattr(tab_widget, "wp_cached_authors_data", None),
        cached_feeds=getattr(tab_widget, "wp_cached_podcast_feeds", None),
        only_if_empty=only_if_empty,
    )
    changed = summary.get("changed_indices") or []
    if changed:
        for idx in changed:
            if callable(getattr(tab_widget, "_update_post_list_item_label", None)):
                tab_widget._update_post_list_item_label(idx)
            if callable(getattr(tab_widget, "_sync_post_to_project", None)):
                tab_widget._sync_post_to_project(idx, log_reason=False)
        cur_idx = int(getattr(tab_widget, "_current_post_index", 0) or 0)
        if 0 <= cur_idx < len(posts) and callable(getattr(tab_widget, "_load_post_editor_state", None)):
            tab_widget._load_post_editor_state(cur_idx)
    return summary


__all__ = [
    "apply_wp_show_profile_to_posts",
    "apply_wp_show_profile_to_tab",
    "resolve_wp_author_ids",
    "resolve_wp_category_ids",
    "resolve_wp_podcast_feeds",
]
