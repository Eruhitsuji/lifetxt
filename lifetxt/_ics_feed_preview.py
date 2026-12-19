"""Convert a complete, already fetched feed into an unapplied merge preview."""

from ._ics_feed_items import _ics_feed_items
from ._ics_feed_merge import _merge_ics_feed


def _ics_merge_preview(ics_text, existing_text, *, feed_name, timezone_name,
                       tags=(), complete=False):
    """Reject incomplete downloads. Never write files or cancel missing events.

    The caller must establish transport completeness and file ownership before
    using the returned text in any separately authorized mutation.
    """
    if complete is not True:
        raise ValueError("A complete feed snapshot is required.")
    items = _ics_feed_items(
        ics_text, feed_name=feed_name, timezone_name=timezone_name, tags=tags
    )
    return _merge_ics_feed(existing_text, items, feed_name=feed_name)
