---
name: new-project
description: "Scaffold a new tracked project from the bundled template (README, PROGRESS.md, work-logs) and fill in its placeholders with the user. Use when the user wants to start, create, set up or add a new project to the tracker."
argument-hint: "<slug> [display name]"
disable-model-invocation: true
allowed-tools: Bash(bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" *)
version: 1.0.0
author: Perseon Labs
license: MIT
tags:
  - project-tracker
  - scaffold
---

# New project

Arguments: `$ARGUMENTS`.

1. **Collect the essentials.** You need a slug (lowercase letters, digits and hyphens, for example `spring-campaign`), a display name, the owner, and a one-line mission. Take whatever the arguments already give you, and ask for the rest in one question.
2. **Scaffold it** with the app's own command, so the shape stays the one the parser and validator expect:

   ```bash
   bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --new-project <slug> --name "<Name>" --owner "<Owner>" --mission "<mission>" [--into <folder>]
   ```

   Without `--into`, the project goes into the saved projects folder. If no folder is saved yet, ask where the user keeps projects. Pass that folder as `--into`, and offer `--set-default-root <folder>` so it's remembered.
3. **Fill the open placeholders.** The command lists the markers it couldn't fill. Ask about them and edit the files directly. Placeholders the user doesn't need, like the external task id, are fine to remove.
4. **Make Phase 1 real.** The scaffold has placeholder tasks. Offer `/project-tracker:plan <goal>` to replace them, or write two or three checkable first tasks with the user now.
5. Run `bash "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.sh" --validate <new folder>` and make sure it's clean. If the command printed a "Link it into the app" line, offer to run that too, so the dashboard shows the project.
