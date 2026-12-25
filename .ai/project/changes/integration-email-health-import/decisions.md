# Decisions

- Preserve existing `eml` subject-only and `apple-health-xml` inventory-only adapter contracts; add `eml-text` and `apple-health-daily` for data-bearing candidates.
- Use per-record start date as written with its UTC offset; group only records sharing type, day and unit.
- Numeric quantity records use deterministic sum, mean, minimum and maximum; other records expose only count and total duration.
- Do not persist raw Health samples, category values, source/device metadata or sample IDs.
- A one-sample quantity bucket's aggregate can equal that sample's value; user documentation must state this explicitly.
- The owner selected daily summaries as Note candidates. Accepted summaries become normal workspace data and inherit its backup/disclosure/deletion policies.
- Keep direct providers, background processing and automatic sync outside standard support.
- Required tests, High-assurance independent privacy review and GitHub CI evidence remain pending.
