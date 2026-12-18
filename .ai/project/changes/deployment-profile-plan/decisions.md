# Decisions

Plan output omits paths, generated content and command arguments because they may contain secrets. Target symlinks and non-regular files are treated as conflicts. Live deployment, external services and migrations remain outside scope.

Revert the PR to remove the new command.
