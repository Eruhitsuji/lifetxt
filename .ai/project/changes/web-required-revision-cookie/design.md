# Revision discovery cookie in required mode

Use the effective revision mode already resolved on the FastAPI app to
gate the two existing discovery responses. The persistent revision
middleware continues to enforce preconditions in required mode. Observe
mode continues to opt browsers into strict writes during discovery.

Exercise both routes and both modes with a temporary life.txt file. Check
valid and rejected writes in required mode with a previously issued cookie.

Revert the implementation PR to restore the previous issuance behavior.
Deployment and its acceptance remain tracked in #291.
