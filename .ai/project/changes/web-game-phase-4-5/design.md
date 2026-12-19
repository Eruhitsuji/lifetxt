# Design

Extend the existing pure game projection. Match project and tag values in rule order, allocating each event once. Build an index of visible, in-scope unique IDs and traverse parent, dependency and incoming block links with cycle detection. Show resolved task counts and unresolved references.

Weekly totals use the workspace date and a Monday boundary. Rewards use cumulative XP thresholds and explicit local claim dates. A small fixed set of SVG avatars uses reduced-motion-aware animation on claim.

Settings and claims use browser storage partitioned by scope and, when available, authenticated workspace and principal. A failed session lookup blocks access to stored settings. The existing API continues to enforce access; local scope is a display filter. Legacy installations retain their existing browser settings.

Rollback is a code revert. Existing records and server permissions remain unchanged.

Shared card styles render progress rings, metrics and expandable evidence on Game and Desk. The Game Desk preset combines progress, weekly targets, areas, goals, quests, tasks, focus, habits and calendar.
