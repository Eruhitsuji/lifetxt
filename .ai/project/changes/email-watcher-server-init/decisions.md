# Decisions

Activation is opt-in and follows the existing systemd enable/start flags.
Explicit disable requires an unchanged generated unit and leaves files and
state intact. SMTP uses certificate-verified STARTTLS. Live delivery and
deployment require separate approval. Delivery followed by a failed state
write can produce duplicates.
