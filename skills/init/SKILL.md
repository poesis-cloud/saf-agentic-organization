---
name: init
description: 'Initialise the current Git repository as a SAF workspace of the poesis-saf-agentic-organization framework: checks Git and the Git identity, writes the workspace marker .saf/workspace.yaml and the repository plugin settings .claude/settings.json, then commits both. Use when an orchestrator reports that this folder is not a SAF workspace, or when the user asks to initialise, set up or bootstrap a SAF workspace.'
---

<!-- Copyright 2026 Poesis Cloud and contributors

     Licensed under the Apache License, Version 2.0 (the "License");
     you may not use this file except in compliance with the License.
     You may obtain a copy of the License at

         http://www.apache.org/licenses/LICENSE-2.0

     Unless required by applicable law or agreed to in writing, software
     distributed under the License is distributed on an "AS IS" BASIS,
     WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
     See the License for the specific language governing permissions and
     limitations under the License. -->

# Initialise a SAF workspace

A folder is a **SAF workspace** when its Git top-level holds `.saf/workspace.yaml`, committed
in `HEAD`. The SAF harness governs only such a folder. This skill makes the current repository
one, for the framework `poesis-saf-agentic-organization`. Run the steps in order and stop at the first refusal,
telling the user exactly what to do. Never write anything outside the Git top-level.

## 1. Check Git

1. Run `git --version`. Git 2.38 or later is required; if it is missing or older, stop and
   say so.
2. Run `git rev-parse --show-toplevel` in the current folder. If it fails, this folder is not
   a Git repository: ask the user whether to run `git init` here. Run it only on a yes;
   otherwise stop. Every later path is relative to the top-level this command prints.
3. Run `git config user.name` and `git config user.email`. If either is empty, stop and tell
   the user to set them (`git config --global user.name "<name>"` and
   `git config --global user.email "<email>"`). Never set the identity yourself.

## 2. Check the marker

Run `git show HEAD:.saf/workspace.yaml` (it fails in a repository with no commit yet, which is
fine).

- It names `framework: poesis-saf-agentic-organization`: the workspace is already initialised. Read
  `.claude/settings.json` and check it against step 3. If it holds every entry, say so and
  stop. Otherwise do not try to write it: the harness lets no agent write a SAF workspace
  outside a workflow step. Show the user the entries to add, tell them to add them in their
  editor and commit the file themselves (`git commit -m "Update the SAF workspace settings"
  -- .claude/settings.json`), then to start a new session, and stop.
- It names another framework: stop. A workspace belongs to one framework; do not overwrite it.

## 3. Prepare the repository plugin settings

`.claude/settings.json` at the top-level recommends the SAF marketplace and enables both SAF
plugins for everyone who opens the repository. It also turns Claude Code's background tasks
off in the workspace: the harness evaluates a step when its dispatch returns, and Claude Code
otherwise runs a subagent in the background and returns at once, so no step could run. This
plugin comes from the **poesis-saf-preview** channel, so the file must hold at least:

```json
{
    "extraKnownMarketplaces": {
        "poesis-saf-preview": {
            "source": {"source": "github", "repo": "poesis-cloud/saf-marketplace", "ref": "preview"}
        }
    },
    "enabledPlugins": {
        "poesis-saf-agentic-harness@poesis-saf-preview": true,
        "poesis-saf-agentic-organization@poesis-saf-preview": true
    },
    "env": {
        "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1"
    }
}
```

If the file already exists, read it now and keep every other key and entry it holds: add or
replace only the marketplace entry under `extraKnownMarketplaces`, the two entries under
`enabledPlugins` and the `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS` entry under `env`. Prepare the
final content before step 4; do not write it yet.

## 4. Write and commit the marker and the settings

**Write both files and commit them in ONE `Bash` command.** The harness denies every tool call,
shell commands included, while `.saf/workspace.yaml` exists but is not committed in `HEAD`, so
writing the marker with a file tool and committing it in a later call is denied. Write the
marker last before `git add`. If the command fails after writing the marker, remove the marker
in the same command so the folder is not left half-initialised.

The marker holds exactly these two properties (the harness marker schema allows no other):

```yaml
framework: poesis-saf-agentic-organization
root: portfolio
```

For example, from the top-level, with the settings content prepared in step 3:

```sh
mkdir -p .claude .saf && cat > .claude/settings.json <<'JSON' && printf 'framework: poesis-saf-agentic-organization\nroot: portfolio\n' > .saf/workspace.yaml && git add .saf/workspace.yaml .claude/settings.json && git commit -m "Initialise the SAF workspace (poesis-saf-agentic-organization)" -- .saf/workspace.yaml .claude/settings.json || { rm -f .saf/workspace.yaml; exit 1; }
<the settings content>
JSON
```

If the commit fails (a pre-commit hook, for example), report its output and stop.

## 5. Hand over

Tell the user the workspace is initialised and that the harness reads the marker, and Claude
Code the settings, when a session opens: they must **start a new session** in this folder and select an orchestrator
again (`claude --agent <orchestrator>`, one of `poesis-saf-agentic-organization:release-train-engineer, poesis-saf-agentic-organization:scrum-master, poesis-saf-agentic-organization:solution-train-engineer, poesis-saf-agentic-organization:value-management-officer`), with the same plugin options
as this session (the same `--plugin-dir` arguments when the plugins are not installed).
