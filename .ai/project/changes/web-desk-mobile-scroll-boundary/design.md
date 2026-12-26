# Design

## Summary

Track whether each mobile Desk column scroll surface is already at its lower
boundary. When the shared `#cols` viewport container changes size, restore only
those surfaces to their new lower boundary. This accounts for iOS viewport
changes that resize the available column height without moving the user's
scroll position. Surfaces away from the boundary are left alone.

## Interfaces and Contracts

This is an internal browser behavior change. It does not change API, stored
layout data, widget content, or navigation.

The scroll tracker watches `#cols` and its `.col` children. A bottom distance
of at most the smaller of 32px or 2.5% of the scroller height, with an 8px
minimum, counts as already at the bottom. A ResizeObserver on `#cols` schedules
a bottom clamp on the next animation frame only for tracked surfaces, and
rechecks the condition before applying it.

The behavior is limited to coarse-pointer viewports at or below 720px. Existing
expanded-widget content is outside this patch.

## Alternatives

- Calling `scrollIntoView` on the last widget would move content even when the
  user was reading elsewhere and would target widget content rather than the
  scroll surface.
- Always forcing all mobile columns to their bottom on resize would interrupt
  reading.
- Adding a fixed spacer would mask the dock overlap but would not preserve a
  scroll boundary when viewport height changes.

## Risks and Compatibility

ResizeObserver callbacks may occur for non-viewport layout changes. The stored
bottom state limits clamping to columns that were already at the boundary.
The check runs only on small coarse-pointer screens; desktop and expanded
widget paths remain unchanged.

No operation, security, storage, or release migration impact. Reverting the
implementation removes the behavior without data recovery.
