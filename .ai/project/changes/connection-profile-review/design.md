# Connection profile review

The private evaluator checks declared application configuration and proxy facts. It returns reason codes and outstanding runtime checks without returning input values. A clean result is still review-required and never authorizes deployment.

The model conservatively requires loopback application binding, an exact immediate proxy peer, explicit host and origin restrictions, and declared authentication, TLS and firewall controls for external browser access. VPN listeners require an address and startup-order declaration.
