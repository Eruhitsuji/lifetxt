# Browser login admission

A bounded sliding window counts admitted attempts by peer and in aggregate.
Web and Remote login share one limiter per application process. Rejected
attempts do not add state.
