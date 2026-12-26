# Traceability record fragments

This directory stores new traceability records independently so parallel PRs do
not all edit the large legacy index at .ai/project/TRACEABILITY.yml.

Add one YAML file per record:

- Requirement chain: <requirement-id>.yml
- Approved exception: exception-<issue-number>-<short-name>.yml

Use the existing schema wrapper:

    schema_version: 1
    traceability:
      chains:
        - requirement_id: req-example
          capability_id: cap-example
          task_issue: https://github.com/Eruhitsuji/lifetxt/issues/123
          pull_request: https://github.com/Eruhitsuji/lifetxt/pull/456
          tests_or_evidence:
            - tests.test_example
          status: in_review

An exception file uses traceability.exceptions with one exception record.
Keep the issue and PR URLs specific to the record. Preserve the legacy index;
new work should not append to it. CI reads both forms and checks the PR's added
record, evidence, requirement mapping, and remap safety.
