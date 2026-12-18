# Decisions

Keep existing credentials and session contracts. Apply limits to successful
and failed attempts. Operators should configure ingress limits for distributed
deployments. Revert the change to restore the previous limiter behavior.
