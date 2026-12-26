# Decisions

## D1: Preserve the lower boundary only when already pinned

Decision: Track each Desk scroll surface's recent bottom state and restore only
surfaces that were at the bottom when `#cols` changes size.

Reason: A viewport resize can change a column's visible height without changing
the user's intended reading position. A conditional clamp preserves that intent
at both the bottom and elsewhere.

## D2: Limit the behavior to small coarse-pointer viewports

Decision: Apply the clamp only when the viewport is at most 720px wide and has
a coarse pointer.

Reason: The report concerns iPhone mobile behavior. Desktop and expanded-widget
scrolling stay outside this change.

## D3: Keep the threshold adaptive and avoid new dependencies

Decision: Treat the smaller of 32px and 2.5% of scroller height, with an 8px
minimum, as the bottom-pinned range. Use native ResizeObserver.

Reason: The threshold scales down for short viewports while allowing small
rounding or viewport changes near the end. Native browser APIs are sufficient.

## D4: Keep device acceptance separate from CI

Decision: Browser regression coverage and CI can verify the scroll-container
behavior; final iPhone 12 Safari acceptance remains pending until the Owner
checks the actual device.

Reason: Chromium emulation does not establish actual iOS Safari behavior.

## D5: Keep the recording private

Decision: Describe the observed behavior in the public issue without attaching
or linking the uploaded recording.

Reason: The recording was provided for this investigation and is not explicitly
authorized for public repository disclosure.

## D6: Do not bypass clone certificate validation

Decision: Use the connected GitHub repository tools after local cloning failed
certificate validation.

Reason: Disabling TLS verification would weaken transport security.
