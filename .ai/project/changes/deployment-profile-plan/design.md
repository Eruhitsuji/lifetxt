# Read-only deployment profiles

Reuse server-init configuration validation, build_plan and annotate_plan for dedicated Ubuntu. Only artifact counts and static guidance are returned. Never call run_server_init or execute plan steps.

The local profile points to the existing script. Cloud and team profiles remain unsupported. Existing configuration and deployment commands are unchanged.
