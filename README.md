<!--
# SPDX-License-Identifier: Apache-2.0
# SPDX-FileCopyrightText: 2025 The Linux Foundation
-->

# 🛠️ Repository Metadata

Gathers comprehensive metadata about the GitHub repository, including
repository information, commit details, branch/tag information, pull request
context, event detection, and more for use in other actions and workflows.

## repository-metadata-action

This action provides a rich set of metadata outputs to help you make
intelligent decisions in your GitHub Actions workflows. It automatically
detects which event triggered the workflow and extracts relevant
information.

## Features

- 📦 **Repository Information**: Owner, name, visibility
- 🔀 **Branch/Tag Detection**: Identify branches, tags, and default branch
- 📝 **Commit Metadata**: SHA, message, author
- 🔄 **Pull Request Context**: PR number, source/target branches, fork
  detection
- 🏃 **Workflow Run**: Run ID, attempt, number, workflow, job and run URL,
  so later runs can find this run's artefacts
- 🎯 **Event Type Detection**: Automatically detect push, PR, release,
  schedule, etc.
- 🔑 **Cache Key Generation**: Smart cache keys for workflow optimization
- 📄 **Changed Files**: List of files changed in PRs and pushes
- 📋 **JSON Output**: All metadata in a single JSON object
- 📄 **YAML Output**: All metadata in YAML format
- 🔍 **Debug Mode**: Verbose logging for troubleshooting
- 📋 **Gerrit Integration**: Automatic detection and processing of
  Gerrit change metadata
- 📦 **Dependency Change Detection**: Opt-in verdict on whether the change
  touched dependency files, for gating Grype scans

## Usage Example

```yaml
steps:
    - name: "Checkout repository"
      uses: actions/checkout@v4
      with:
        fetch-depth: 0  # Required for changed files detection

    - name: "Repository metadata"
      id: repository-metadata
      uses: lfreleng-actions/repository-metadata-action@main
      with:
        debug: false  # Set to true for verbose output
        github_token: ${{ secrets.GITHUB_TOKEN }}  # For changed files

    - name: "Use metadata"
      run: |
        echo "Repo: ${{ steps.repository-metadata.outputs.repository_full_name }}"
        echo "Branch: ${{ steps.repository-metadata.outputs.branch_name }}"
        echo "Commit: ${{ steps.repository-metadata.outputs.commit_sha_short }}"
        echo "Is PR: ${{ steps.repository-metadata.outputs.is_pull_request }}"
        echo "Cache: ${{ steps.repository-metadata.outputs.cache_key }}"
```

## Inputs

<!-- markdownlint-disable MD013 -->

| Variable Name                  | Description                                                                                           | Required | Default             |
| ------------------------------ | ----------------------------------------------------------------------------------------------------- | -------- | ------------------- |
| debug                          | Enable debug mode for verbose output                                                                  | No       | false               |
| github_token                   | GitHub token for API access (changed files)                                                           | No       | ${{ github.token }} |
| github_summary                 | Generate GitHub execution environment summary in GITHUB_STEP_SUMMARY                                  | No       | false               |
| gerrit_summary                 | Generate Gerrit parameters summary in GITHUB_STEP_SUMMARY (independent of github_summary)             | No       | true                |
| files_summary                  | Generate changed files summary in GITHUB_STEP_SUMMARY (independent of github_summary)                 | No       | false               |
| gerrit_include_comment         | Include Gerrit comment in summaries and JSON/YAML outputs (may contain sensitive data; use with care) | No       | false               |
| artifact_upload                | Upload metadata as workflow artifact                                                                  | No       | true                |
| artifact_formats               | Comma-separated list of formats to upload (json, yaml)                                                | No       | json,yaml           |
| change_detection               | Changed files detection method: 'git' or 'github_api'                                                 | No       | (auto)              |
| git_fetch_depth                | Depth for git fetch --deepen in shallow clones                                                        | No       | 15                  |
| dependency_change              | Detect dependency file changes: 'true' or 'false' (see Dependency Change Detection)                   | No       | false               |
| dependency_ecosystems          | Comma-separated dependency-change-action presets; empty means every preset                            | No       | (all presets)       |
| dependency_patterns            | Extra dependency file patterns, one per line                                                          | No       | ''                  |
| dependency_path_prefix         | Project directory within the repository, for dependency change detection                              | No       | .                   |
| dependency_extra_path_prefixes | JSON array of further project directories, relative to the repository root                            | No       | ''                  |
| dependency_extra_files         | JSON array of files, relative to the repository root, that count as dependency files                  | No       | ''                  |
| gerrit_refspec                 | Set when the checkout is a Gerrit change; the base is then the change's parent                        | No       | ''                  |
| dependency_base                | Explicit base commit for dependency change detection                                                  | No       | ''                  |

<!-- markdownlint-enable MD013 -->

## Outputs

### Repository Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name          | Description                                    |
| ---------------------- | ---------------------------------------------- |
| repository_owner       | Name of the GitHub organization                |
| repository_name        | Name of the GitHub repository                  |
| repository_full_name   | Full repository name (owner/name)              |
| is_public              | Returns true if the repository is public       |
| is_private             | Returns true if the repository is private      |

<!-- markdownlint-enable MD013 -->

### Event Type Detection Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name        | Description                                            |
| -------------------- | ------------------------------------------------------ |
| event_name           | The name of the event that triggered the workflow      |
| tag_push_event       | Returns true if a version tag push triggered the event |
| is_tag_push          | Returns true if the event is a tag push                |
| is_branch_push       | Returns true if the event is a branch push             |
| is_pull_request      | Returns true if the event is a pull request            |
| is_release           | Returns true if the event is a release                 |
| is_schedule          | Returns true if the event runs on a schedule           |
| is_workflow_dispatch | Returns true if the event is manually triggered        |

<!-- markdownlint-enable MD013 -->

### Branch and Tag Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name      | Description                                         |
| ------------------ | --------------------------------------------------- |
| branch_name        | Returns the branch name (empty for tag pushes)      |
| tag_name           | Returns the tag name (empty if not a tag)           |
| is_default_branch  | Returns true if running on the default branch       |
| is_main_branch     | Returns true if running on main or master branch    |

<!-- markdownlint-enable MD013 -->

### Commit Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name     | Description                              |
| ----------------- | ---------------------------------------- |
| commit_sha        | Full commit SHA                          |
| commit_sha_short  | Short commit SHA (first 7 characters)    |
| commit_message    | Commit message title                     |
| commit_author     | Commit author name                       |

<!-- markdownlint-enable MD013 -->

### Pull Request Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name      | Description                                       |
| ------------------ | ------------------------------------------------- |
| pr_number          | Pull request number (empty if not a PR)           |
| pr_source_branch   | Pull request source branch (head ref)             |
| pr_target_branch   | Pull request target branch (base ref)             |
| is_fork            | Returns true if pull request is from a fork       |
| pr_commits_count   | Number of commits in the pull request             |

<!-- markdownlint-enable MD013 -->

### Workflow Run Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name | Description                                                |
| ------------- | ---------------------------------------------------------- |
| run_id        | Workflow run ID                                            |
| run_attempt   | Workflow run attempt (1 for the first attempt)             |
| run_number    | Workflow run number                                        |
| workflow      | Workflow name                                              |
| workflow_ref  | Workflow file reference (owner/repo/path@ref)              |
| job           | Job ID of the job that ran the action                      |
| run_url       | URL of the workflow run (names the attempt after a re-run) |

<!-- markdownlint-enable MD013 -->

These come from the runner's `GITHUB_*` environment, need no inputs, and
also appear under `workflow_run` in `metadata_json` and `metadata_yaml`.
`run_url` ends in `/attempts/<n>` when `run_attempt` is greater than 1.

### Actor Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name | Description                                    |
| ------------- | ---------------------------------------------- |
| actor         | GitHub actor (user who triggered the workflow) |
| actor_id      | GitHub actor ID                                |

<!-- markdownlint-enable MD013 -->

### Cache Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name     | Description                                        |
| ----------------- | -------------------------------------------------- |
| cache_key         | Generated cache key based on repository and commit |
| cache_restore_key | Generated cache restore key prefix                 |

<!-- markdownlint-enable MD013 -->

### Changed Files Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name                | Description                                |
| ---------------------------- | ------------------------------------------ |
| changed_files                | List of changed files (newline-separated)  |
| changed_files_count          | Number of changed files                    |
| changed_files_added          | List of added files (newline-separated)    |
| changed_files_added_count    | Number of added files                      |
| changed_files_modified       | List of modified files (newline-separated) |
| changed_files_modified_count | Number of modified files                   |
| changed_files_removed        | List of removed files (newline-separated)  |
| changed_files_removed_count  | Number of removed files                    |

<!-- markdownlint-enable MD013 -->

The `changed_files*` outputs populate for `push`, `pull_request` and
`pull_request_target` events. For any other event, including
`workflow_dispatch`, they are empty and the counts are `0`.

### Last Commit Changed Files Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name                            | Description                                               |
| ---------------------------------------- | --------------------------------------------------------- |
| changed_files_last_commit                | List of changed files in last commit (newline-separated)  |
| changed_files_last_commit_count          | Number of changed files in last commit                    |
| changed_files_last_commit_added          | List of added files in last commit (newline-separated)    |
| changed_files_last_commit_added_count    | Number of added files in last commit                      |
| changed_files_last_commit_modified       | List of modified files in last commit (newline-separated) |
| changed_files_last_commit_modified_count | Number of modified files in last commit                   |
| changed_files_last_commit_removed        | List of removed files in last commit (newline-separated)  |
| changed_files_last_commit_removed_count  | Number of removed files in last commit                    |

<!-- markdownlint-enable MD013 -->

The `changed_files_last_commit*` outputs diff the checked-out `HEAD`
against its first parent, so they work for any event type, including
`workflow_dispatch`. The parent commit must be present in the checkout:
use `fetch-depth: 2` or deeper. See
[Changed Files for a Gerrit Change](#changed-files-for-a-gerrit-change).

All file list outputs separate entries with newlines, not spaces, so
paths containing spaces survive intact. Split them on newlines, for
example with `while IFS= read -r file` or `mapfile -t`.

### Artifact Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name   | Description                                                |
| --------------- | ---------------------------------------------------------- |
| artifact_path   | Path to the metadata artifact files (if uploaded)          |
| artifact_suffix | Unique 4-character alphanumeric suffix for artifact naming |

<!-- markdownlint-enable MD013 -->

**Note**: Changed files detection requires checking out the repository
with git history. For pull requests, it works best with the `github_token`
input provided.

### Gerrit Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name | Description                                                                  |
| ------------- | ---------------------------------------------------------------------------- |
| gerrit_json   | Gerrit metadata as JSON (from input or built from gerrit_to_platform inputs) |

<!-- markdownlint-enable MD013 -->

**Note:** Gerrit outputs populate when the workflow triggers via
`workflow_dispatch` with Gerrit inputs.

The `gerrit_json` output provides a consistent JSON structure regardless of
input method:

- If `gerrit_json` input contains valid JSON, it passes through (with the
  `comment` field removed unless you enable `gerrit_include_comment`)
- If `gerrit_json` input contains invalid or missing JSON, the action builds
  JSON from gerrit_to_platform inputs
- Downstream consumers always reference the same output

**Example gerrit_json:**

```json
{
  "branch": "main",
  "change_id": "I1234567890abcdef1234567890abcdef12345678",
  "change_number": "12345",
  "change_url": "https://gerrit.example.com/r/c/test-project/+/12345",
  "event_type": "patchset-created",
  "patchset_number": "3",
  "patchset_revision": "abcdef1234567890abcdef1234567890abcdef12",
  "project": "test-project",
  "refspec": "refs/changes/45/12345/3",
}
```

### Dependency Change Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name            | Description                                                   |
| ------------------------ | ------------------------------------------------------------- |
| dependencies_changed     | `true`, `false`, or empty when unresolved or detection is off |
| dependency_change_reason | The detector's one-line reason; empty when detection is off   |
| dependency_change_base   | The commit compared against; empty when unresolved or off     |

<!-- markdownlint-enable MD013 -->

These stay empty unless `dependency_change` is `'true'`; see
[Dependency Change Detection](#dependency-change-detection).

### JSON and YAML Outputs

<!-- markdownlint-disable MD013 -->

| Variable Name | Description                        |
| ------------- | ---------------------------------- |
| metadata_json | All metadata as a JSON object      |
| metadata_yaml | All metadata as a YAML object      |

<!-- markdownlint-enable MD013 -->

Both JSON and YAML outputs contain all metadata in structured formats:

**JSON Format:**

```json
{
  "repository": {
    "owner": "owner-name",
    "name": "repo-name",
    "full_name": "owner-name/repo-name",
    "is_public": true,
    "is_private": false
  },
  "event": {
    "name": "push",
    "is_tag_push": false,
    "is_branch_push": true,
    "is_pull_request": false,
    "is_release": false,
    "is_schedule": false,
    "is_workflow_dispatch": false,
    "tag_push_event": false
  },
  "ref": {
    "branch_name": "main",
    "tag_name": null,
    "is_default_branch": true,
    "is_main_branch": true
  },
  "commit": {
    "sha": "abc123...",
    "sha_short": "abc123",
    "message": "Commit message",
    "author": "Author Name"
  },
  "pull_request": {
    "number": null,
    "source_branch": null,
    "target_branch": null,
    "commits_count": null,
    "is_fork": false
  },
  "actor": {
    "name": "username",
    "id": 12345
  },
  "cache": {
    "key": "owner-repo-main-abc123",
    "restore_key": "owner-repo-main-"
  },
  "changed_files": {
    "count": 0,
    "files": null
  },
  "workflow_run": {
    "run_id": 1234567890,
    "run_attempt": 1,
    "run_number": 42,
    "workflow": "CI",
    "workflow_ref": "owner-name/repo-name/.github/workflows/ci.yaml@refs/heads/main",
    "job": "build",
    "run_url": "https://github.com/owner-name/repo-name/actions/runs/1234567890"
  }
}
```

**YAML Format:**

```yaml
repository:
  owner: owner-name
  name: repo-name
  full_name: owner-name/repo-name
  is_public: true
  is_private: false
event:
  name: push
  is_tag_push: false
  is_branch_push: true
  is_pull_request: false
  is_release: false
  is_schedule: false
  is_workflow_dispatch: false
  tag_push_event: false
ref:
  branch_name: main
  tag_name: null
  is_default_branch: true
  is_main_branch: true
commit:
  sha: abc123...
  sha_short: abc123
  message: Commit message
  author: Author Name
pull_request:
  number: null
  source_branch: null
  target_branch: null
  commits_count: null
  is_fork: false
actor:
  name: username
  id: 12345
cache:
  key: owner-repo-main-abc123
  restore_key: owner-repo-main-
changed_files:
  count: 0
  files: null
workflow_run:
  run_id: 1234567890
  run_attempt: 1
  run_number: 42
  workflow: CI
  workflow_ref: owner-name/repo-name/.github/workflows/ci.yaml@refs/heads/main
  job: build
  run_url: https://github.com/owner-name/repo-name/actions/runs/1234567890
```

## Artifact Upload

By default, the action uploads metadata as a workflow artifact. Each invocation
generates a unique artifact name to avoid conflicts when calling the action
more than once in the same workflow.

**Artifact Naming Format**: `repository-metadata-<job-name>-<suffix>`

Where `<suffix>` is a randomly generated 4-character alphanumeric string
(e.g., `a3f9`, `x2k5`).

**Examples**:

- `repository-metadata-tests-a3f9`
- `repository-metadata-build-x2k5`
- `repository-metadata-deploy-7n4m`

The artifact contains (by default):

- `repository-metadata.json` - Compact JSON format
- `repository-metadata-pretty.json` - Pretty-printed JSON for human readability
- `repository-metadata.yaml` - YAML format

**Customize artifact formats:**

```yaml
# Upload JSON format
- uses: lfreleng-actions/repository-metadata-action@main
  with:
    artifact_formats: json

# Upload YAML format
- uses: lfreleng-actions/repository-metadata-action@main
  with:
    artifact_formats: yaml

# Upload both (default)
- uses: lfreleng-actions/repository-metadata-action@main
  with:
    artifact_formats: json,yaml
```

**Disable artifact upload:**

```yaml
- uses: lfreleng-actions/repository-metadata-action@main
  with:
    artifact_upload: false
```

## Changed Files Detection

The action supports two methods for detecting changed files in pull requests:

### Automatic (Default)

When you provide `github_token`, the action uses the GitHub API. Otherwise,
it falls back to git-based detection.

### Explicit Method Selection

You can force a specific detection method using the `change_detection` input:

**Git-based detection** (works offline, requires git history):

```yaml
- uses: actions/checkout@v4
  with:
    fetch-depth: 0  # Required for git-based detection

- uses: lfreleng-actions/repository-metadata-action@main
  with:
    change_detection: git
```

Git-derived metadata (changed files, commit message and author, Gerrit
Change-Id) comes from the repository at `GITHUB_WORKSPACE`. Check out
the repository to the workspace root, not to a `path:` subdirectory.

**GitHub API-based detection** (requires token):

```yaml
- uses: lfreleng-actions/repository-metadata-action@main
  with:
    change_detection: github_api
    github_token: ${{ secrets.GITHUB_TOKEN }}
```

The action automatically handles shallow clones by fetching the base branch
when needed for accurate file change detection.

### Which git the action runs

The action runs git in two places besides dependency change detection:
GitPython in the metadata step, and the package build of the action
itself. On every run, whatever `dependency_change` says, the action
applies the `git` check that
[Dependency Change Detection](#dependency-change-detection) describes,
and runs no `git` but the one it approves:

- The metadata step drops the caller's `GIT_*` variables, points
  GitPython at the approved `git` by its resolved path and stops
  GitPython from falling back to a `PATH` lookup. A caller's
  `GIT_DIR` cannot redirect the git-derived outputs away from the
  workspace checkout.
- The package build gets its version without running git.

When no `git` passes the check, or the approved `git` fails to start,
the metadata step logs one warning naming the problem and runs no git.
The other outputs still work, and the git-derived outputs stay empty:
the commit message and author, the `changed_files_last_commit*`
outputs, the Gerrit Change-Id read from the commit message, and the
changed files of a push. With `github_token` set, pull request changed
files still come from the GitHub API.

### Git Fetch Depth Configuration

When using git-based detection with shallow clones, the action may need to
fetch more history to find the common ancestor between the PR branch
and the base branch. You can configure the fetch depth:

```yaml
- uses: lfreleng-actions/repository-metadata-action@main
  with:
    change_detection: git
    git_fetch_depth: 15  # Default: 15 commits
```

**When to adjust**:

- **Increase** (e.g., 30-50) if you have PRs with more than 15 commits
- **Decrease** (e.g., 5-10) for faster fetches if PRs are typically small
- Most PRs have fewer than 15 commits, making the default appropriate for
  most use cases

## Advanced Examples

### Conditional Job Execution Based on Event Type

```yaml
jobs:
  metadata:
    runs-on: ubuntu-latest
    outputs:
      is_release: ${{ steps.meta.outputs.is_release }}
      is_main_branch: ${{ steps.meta.outputs.is_main_branch }}
    steps:
      - uses: actions/checkout@v4
      - id: meta
        uses: lfreleng-actions/repository-metadata-action@main

  deploy:
    needs: metadata
    if: needs.metadata.outputs.is_release == 'true'
    runs-on: ubuntu-latest
    steps:
      - run: echo "Deploying release..."

  build:
    needs: metadata
    if: needs.metadata.outputs.is_main_branch == 'true'
    runs-on: ubuntu-latest
    steps:
      - run: echo "Building from main branch..."
```

### Using Cache Keys

```yaml
steps:
  - uses: actions/checkout@v4

  - id: metadata
    uses: lfreleng-actions/repository-metadata-action@main

  - uses: actions/cache@v4
    with:
      path: ~/.cache/pip
      key: ${{ steps.metadata.outputs.cache_key }}-pip
      restore-keys: |
        ${{ steps.metadata.outputs.cache_restore_key }}-pip
```

### Processing Changed Files

```yaml
steps:
  - uses: actions/checkout@v4
    with:
      fetch-depth: 0

  - id: metadata
    uses: lfreleng-actions/repository-metadata-action@main
    with:
      github_token: ${{ secrets.GITHUB_TOKEN }}

  - name: "Check if docs changed"
    if: steps.metadata.outputs.is_pull_request == 'true'
    run: |
      changed="${{ steps.metadata.outputs.changed_files }}"
      if echo "$changed" | grep -q "docs/"; then
        echo "This PR modifies documentation files"
      fi

  - name: "Check PR commit count"
    if: steps.metadata.outputs.is_pull_request == 'true'
    run: |
      commit_count="${{ steps.metadata.outputs.pr_commits_count }}"
      if [ "$commit_count" -gt 10 ]; then
        echo "⚠️ This PR has $commit_count commits - consider squashing"
      else
        echo "✅ This PR has $commit_count commits"
      fi
```

### Using JSON Output for Complex Logic

```yaml
steps:
  - uses: actions/checkout@v4

  - id: metadata
    uses: lfreleng-actions/repository-metadata-action@main

  - name: "Process metadata with jq"
    env:
      METADATA: ${{ steps.metadata.outputs.metadata_json }}
    run: |
      echo "$METADATA" | jq '.repository.owner'
      echo "$METADATA" | jq '.commit.sha_short'
      echo "$METADATA" | jq '.event | to_entries[] | select(.value == true)'
```

### Using YAML Output

```yaml
steps:
  - uses: actions/checkout@v4

  - id: metadata
    uses: lfreleng-actions/repository-metadata-action@main

  - name: "Process metadata with yq"
    env:
      METADATA: ${{ steps.metadata.outputs.metadata_yaml }}
    run: |
      echo "$METADATA" | yq eval '.repository.owner'
      echo "$METADATA" | yq eval '.commit.sha_short'
      echo "$METADATA" | yq eval '.ref.branch_name'
```

### Debug Mode

Enable debug mode to see detailed information about the metadata extraction:

```yaml
steps:
  - id: metadata
    uses: lfreleng-actions/repository-metadata-action@main
    with:
      debug: true
```

## Dependency Change Detection

Set `dependency_change: 'true'` and the action runs
[`dependency-change-action`](https://github.com/lfreleng-actions/dependency-change-action)
against the caller's checkout, before any step that could change it,
and reports whether the change touched dependency files. That action's README
describes how it chooses the base commit and how patterns match. With
the default `'false'` nothing extra runs and the outputs below stay
empty. Any other value fails the step.

<!-- markdownlint-disable MD013 -->

| Input                            | Default   | Meaning                                                                               |
| -------------------------------- | --------- | ------------------------------------------------------------------------------------- |
| `dependency_change`              | `'false'` | `'true'` runs detection; any value other than `true` or `false` fails the step        |
| `dependency_ecosystems`          | `''`      | Comma-separated presets; empty means every preset                                     |
| `dependency_patterns`            | `''`      | Extra patterns, one per line, passed through as `patterns`                            |
| `dependency_path_prefix`         | `'.'`     | Passed through as `path-prefix`                                                       |
| `dependency_extra_path_prefixes` | `''`      | JSON array of further project directories, passed through as `extra-path-prefixes`    |
| `dependency_extra_files`         | `''`      | JSON array of files matched by full path, passed through as `extra-files`             |
| `gerrit_refspec`                 | `''`      | Set when the caller's checkout is a Gerrit change; passed through as `gerrit-refspec` |
| `dependency_base`                | `''`      | Explicit base commit, passed through as `base`; for tests and special cases           |

| Output                     | Value                                                         |
| -------------------------- | ------------------------------------------------------------- |
| `dependencies_changed`     | `true`, `false`, or empty when unresolved or detection is off |
| `dependency_change_reason` | The detector's one-line reason; empty when detection is off   |
| `dependency_change_base`   | The commit compared against; empty when unresolved or off     |

<!-- markdownlint-enable MD013 -->

`dependency_extra_path_prefixes` and `dependency_extra_files` serve a
project whose build reads directories or files outside
`dependency_path_prefix`: the detector treats each extra directory as it
treats `path-prefix`, and counts each named file as a dependency file
whatever its name. Paths are relative to the repository root, and the
detector validates both.

An empty `dependency_ecosystems` selects every preset: `node`, `python`,
`go`, `maven`, `gradle`, `rust` and `docker`. Matching too much costs one
strict scan; matching too little lets a finding the change introduced
pass as a warning.

The checkout needs a depth of 2 or more so the base commit is present;
`fetch-depth: 0` fetches full history. `gerrit_refspec` is an explicit
input because the caller alone knows whether its checkout step checked
out the Gerrit change.

The detector writes a sidecar, `.repository-metadata-dependency-change.json`,
in the working directory, and the action removes it once it has read
the result. When a file already exists at that path, the action leaves
it untouched, skips detection and reports an unresolved result with a
warning. When detection is on, the step summary records
`Dependency change: <reason>` whatever the summary inputs say.

The detector sets up its own Python 3.13 with `actions/setup-python`,
leaving `PATH` and the caller's Python variables untouched, and runs
that interpreter by its absolute path in isolated mode. With detection
on, a job sets up Python 3.13 as well as the action's own Python 3.11,
downloading it where the runner's tool cache lacks it. The action
finds the `git` it passes the detector on `PATH`, and checks `git` on
every run, since the metadata step runs the same approved `git`; see
[Which git the action runs](#which-git-the-action-runs). A caller's
earlier step can put a checkout directory such as `.venv/bin` or `bin/`
first on `PATH`, where the change under review could supply either
`python3` or `git`. So the action sets up its own interpreter before
detection, checks that `python3` resolves to it, and clears
`PYTHONEXECUTABLE` and `__PYVENV_LAUNCHER__` for both that check and
the detector, since they can redirect Python on macOS even in isolated
mode. The action passes the detector, through its
`git` input, the first executable `git` on `PATH`, the one a `PATH`
lookup would run; the detector runs that one file and never searches
`PATH`, so a first `git` that fails to start gives an unresolved result
rather than a later one running. As defence in depth the action checks
every executable `git` on `PATH`, in order, not the first alone: it
resolves each through any symbolic links and requires it to lie outside
both `GITHUB_WORKSPACE` and `RUNNER_TEMP`. A `PATH` entry in either
directory that holds no `git` is fine. A relative `PATH` entry, empty
ones included, fails the check outright, since it resolves against the
detector's working directory. The action compares filesystem identities,
not path text, so a differently cased spelling of the workspace on a
case-insensitive volume still counts as inside it. A `python3` lookup or
`git` candidate whose path holds a line break fails its check outright,
as does a chosen `git` whose path is not UTF-8, so the action never
validates or passes a cleaned path that differs from the one the
detector runs. When either check fails, the action skips detection and
reports an unresolved result, which gates, with a warning naming the
path.

The detector runs git without any of the caller's `GIT_*` variables,
and itself sets `GIT_NO_REPLACE_OBJECTS=1` and
`GIT_GRAFT_FILE=/dev/null`, so replace refs and a grafts file in the
clone cannot hide a commit's changes or move the base.

These checks cover what the checkout and `PATH` contain when the action
starts, not what an earlier step did elsewhere on the runner. Run this
action before any step in the job that executes untrusted code, such
as the change's build or tests: such a step could replace `git` outside
the workspace or rewrite the clone.

`dependencies_changed` is empty unless the detector resolved the
change. `grype-scan-action` gates on an empty value, so a
skipped or failed metadata job keeps the full gate, provided the Grype
job still runs. GitHub skips a job whose `needs` failed or skipped
unless its `if:` says otherwise, so the Grype job needs a condition
that tolerates the metadata job's result while still requiring the
SBOM. A failed job can still expose outputs that its earlier steps
wrote, so a verdict of `false` could outlive a later failure in the
metadata job. Forward the verdict when that job succeeded, and pass
an empty value otherwise. A workflow wires it through a job
output:

<!-- markdownlint-disable MD013 -->

```yaml
repository-metadata:
  outputs:
    dependencies_changed: ${{ steps.repo-metadata.outputs.dependencies_changed }}
  steps:
    # existing checkout steps (fetch-depth 0, or the Gerrit change)
    - id: repo-metadata
      uses: lfreleng-actions/repository-metadata-action@<sha>
      with:
        dependency_change: 'true'
        gerrit_refspec: ${{ inputs.gerrit_refspec }}

grype:
  needs: [sbom, repository-metadata]
  # Run even when repository-metadata failed or skipped; empty gates
  if: ${{ !cancelled() && needs.sbom.result == 'success' }}
  steps:
    - uses: lfreleng-actions/grype-scan-action@<sha>
      with:
        gate-when: 'dependencies-changed'
        # An empty value unless repository-metadata succeeded; it gates
        dependencies-changed: ${{ needs.repository-metadata.result == 'success' && needs.repository-metadata.outputs.dependencies_changed || '' }}
```

<!-- markdownlint-enable MD013 -->

## Gerrit Integration

This action provides comprehensive support for Gerrit-triggered workflows
through automatic detection and processing of Gerrit change metadata.

### Quick Start

```yaml
on:
  workflow_dispatch:
    inputs:
      gerrit_json:
        description: 'Consolidated Gerrit metadata'
        required: false
        type: string

jobs:
  process-change:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4

      - name: 'Gather metadata'
        id: metadata
        uses: lfreleng-actions/repository-metadata-action@main
        with:
          gerrit_summary: 'true'
          github_summary: 'true'
          gerrit_include_comment: 'false'

      - name: 'Use Gerrit data'
        run: |
          echo "Change: ${{ steps.metadata.outputs.gerrit_json }}"
```

### Changed Files for a Gerrit Change

`gerrit_to_platform` dispatches a Gerrit change as a `workflow_dispatch`
event, so the `changed_files*` outputs are empty. Use the
`changed_files_last_commit*` outputs instead. A Gerrit change is always a
single commit, so diffing `HEAD` against its parent yields the
files the change touches. `checkout-gerrit-change-action` fetches with
`fetch-depth: 2` by default, which provides that parent.

```yaml
steps:
  # Configure the checkout inputs as that action's README describes
  - name: 'Checkout Gerrit change'
    uses: lfreleng-actions/checkout-gerrit-change-action@main

  - name: 'Gather metadata'
    id: metadata
    uses: lfreleng-actions/repository-metadata-action@main

  - name: 'List files in the change'
    env:
      CHANGED: ${{ steps.metadata.outputs.changed_files_last_commit }}
    run: |
      while IFS= read -r file; do
        if [ -n "$file" ]; then
          echo "Changed: $file"
        fi
      done <<< "$CHANGED"
```

### Gerrit Features

- ✅ **Dual Input Support**: Accepts both consolidated `gerrit_json` and
  legacy gerrit_to_platform inputs
- ✅ **Automatic Detection**: Reads from workflow event payload - no manual
  configuration needed
- ✅ **Priority Handling**: `gerrit_json` takes precedence over individual
  variables
- ✅ **Fallback Support**: Falls back to legacy variables if JSON is invalid
- ✅ **Independent Summary Controls**: Enable or disable `github_summary`,
  `gerrit_summary`, and `files_summary` independently to control what appears
  in GITHUB_STEP_SUMMARY
- ✅ **JSON/YAML Export**: Includes Gerrit metadata in artifact outputs
  (all fields always present, even if empty)
- ✅ **Secure by Default**: Comment field excluded from outputs unless
  explicitly enabled with `gerrit_include_comment: 'true'`

### Summary Output Control

The action provides three independent summary controls:

- **`github_summary`**: Controls GitHub execution environment summary (repository,
  event, commit, PR, actor, cache). Default: `false`
- **`gerrit_summary`**: Controls Gerrit parameters summary (change info, patchset
  details). Default: `true`
- **`files_summary`**: Controls changed files summary (added/modified/removed files).
  Default: `false`

**Smart Filtering**: All summaries automatically filter out empty values. Tables
display rows with populated data, and the action hides entire sections when all
values are empty. This keeps the output clean and relevant to your workflow
context.

You can enable them independently or together:

```yaml
# GitHub summary alone
with:
  github_summary: 'true'

# Gerrit summary alone
with:
  gerrit_summary: 'true'

# Files summary alone
with:
  files_summary: 'true'

# All summaries
with:
  github_summary: 'true'
  gerrit_summary: 'true'
  files_summary: 'true'
```

**Note**: For backward compatibility, the action also supports the deprecated
`GENERATE_SUMMARY` environment variable name as a fallback when
`GITHUB_SUMMARY` is not set. We recommend using the `github_summary`
input in your workflows going forward.

## Notes

- The action uses `set -euo pipefail` for robust error handling
- The action starts Python through the absolute interpreter that
  `actions/setup-python` reports, in isolated mode (`-I`), so caller
  settings such as `UV_PYTHON`, `VIRTUAL_ENV` or `PYTHONPATH` cannot
  choose it. The action checks the `python3` and `git` it finds on
  `PATH` and refuses ones from the workspace or `RUNNER_TEMP`, but
  trusts `PATH` for every other tool, `bash` included: a caller step
  that puts a directory from its checkout on `PATH` controls the tools
  every `shell: bash` step starts, and no composite action can defend
  against that
- For pull requests, changed files detection works best when you check out
  the repository with full git history (`fetch-depth: 0`)
- The `tag_push_event` output specifically detects version tags that start
  with 'v' followed by numbers (e.g., v1.0.0, v2.1.3)
- Repository visibility detection requires the `GITHUB_REPOSITORY_VISIBILITY`
  environment variable, which may not be available in all contexts
- The `github_token` input is optional but recommended for pull request
  changed files detection
- Exclude sensitive Gerrit inputs (e.g., comment) from summaries and JSON/YAML
  outputs by default. To include them, set `gerrit_include_comment: 'true'` in
  trusted contexts.
- For testing, inject mock workflow payloads by setting
  `GITHUB_EVENT_PATH_OVERRIDE` to a JSON file path in tests. Do not use this in
  production workflows; use this in CI/testing to simulate
  `workflow_dispatch` inputs.

## License

Apache-2.0

## Contributing

Contributions are welcome! Please ensure all changes pass the pre-commit
hooks and tests.

### Fuzzing

Two [Atheris](https://github.com/google/atheris) harnesses under `fuzz/`
check the input validators (`fuzz/fuzz_validators.py`) and the output
sanitizer and step summary tables (`fuzz/fuzz_summaries.py`) against
their documented contracts. An organisation-wide job runs them daily.
`tests/test_fuzz_harnesses.py` replays every seed without Atheris.

To fuzz by hand from the repository root on Linux x86_64:

```bash
uv sync --extra dev
uv pip install atheris
uv run --no-sync python fuzz/fuzz_validators.py -max_total_time=60
uv run --no-sync python fuzz/fuzz_summaries.py crash-file
```

With no file argument a harness fuzzes from its built-in seeds; given a
file, it replays that input once.
