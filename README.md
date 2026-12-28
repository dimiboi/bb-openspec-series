# OpenSpec Series for bb

Plan a multi-step feature and deliver it **one OpenSpec change and one pull request at a time**. A [bb](https://getbb.app/) thread coordinates the work, delegates focused assignments to child threads and waits for a human to merge each PR. The next change starts from the verified result of the previous one.

| Skill | When to use it | What you get |
| --- | --- | --- |
| [`/openspec-plan-series`](skills/openspec-plan-series/SKILL.md) | Split a large goal into independently reviewable changes. | A private checklist with dependencies, acceptance tests, exclusions and a handoff for another thread. |
| [`/openspec-deliver-series`](skills/openspec-deliver-series/SKILL.md) | Execute an agreed plan or resume an interrupted series. | A coordinator that assigns workers, tracks evidence, handles review feedback and verifies each merge. |

For a single proposal, implementation or verification, use the corresponding native [OpenSpec](https://github.com/Fission-AI/OpenSpec) skill.

## Install both skills

Review the source before installation. bb plugins run with full trust. This package has no npm dependencies. Its [server entry](server.ts) registers no hooks. bb reads the two skill folders from [package.json](package.json). Installing the package starts no workers or watchers.

From a terminal connected to your bb server, run

```sh
bb plugin install https://github.com/dimiboi/bb-openspec-series
bb skill list
```

Check for `openspec-plan-series` and `openspec-deliver-series`. Open a fresh thread in the project you want to work on and type `/openspec-`. If discovery differs by project, run `bb skill list --project "$BB_PROJECT_ID" --environment "$BB_ENVIRONMENT_ID"` inside that thread. Project and user skills with the same names take precedence over plugin skills. Check their source before troubleshooting an older version.

The GitHub URL tracks the default branch. Review changes before running `bb plugin update openspec-series`. To pin a reviewed revision, install with `bb plugin install git:https://github.com/dimiboi/bb-openspec-series.git@COMMIT_SHA`, replacing `COMMIT_SHA` with the full commit ID.

### Project-only installation

To use just the [Agent Skills](https://agentskills.io/specification) files, copy the complete skill directories into a target project's `.bb/skills/`. Run this from the target repository on a POSIX host. The example uses a temporary checkout and stops if either destination exists.

```sh
(
  set -eu
  source_dir=$(mktemp -d)
  git clone --depth 1 https://github.com/dimiboi/bb-openspec-series.git "$source_dir"
  mkdir -p .bb/skills
  for name in openspec-plan-series openspec-deliver-series; do
    if [ -e ".bb/skills/$name" ] || [ -L ".bb/skills/$name" ]; then
      echo "Already exists: .bb/skills/$name" >&2
      exit 1
    fi
  done
  cp -R "$source_dir/skills/openspec-plan-series" "$source_dir/skills/openspec-deliver-series" .bb/skills/
)
```

Review and commit those directories in the target project if workers need them in fresh worktrees. For a server-wide file installation, copy them under the bb server's `<dataDir>/skills/` instead. See [bb skill discovery](https://github.com/get-bb/bb/blob/main/docs/configuration.md#skills). The separate `bb skill install` command requires a skills.sh registry ID. The GitHub installation above works independently of registry listing.

## Before you start

- **Planning** needs a bb thread with a checkout and an initialized OpenSpec project or selected store. Install the OpenSpec CLI and the native OpenSpec skills for your provider. Confirm `openspec list --json` resolves the intended root.
- **Delivery** also needs Git, an agreed base branch, the repository's test tools and access to its PR and CI system. Ensure the native Explore, Propose, Update, Apply, Verify, Sync and Archive skills are available. For child workers, check provider access, capacity and permission to create managed worktrees.
- **Separate stores** can write outside the application worktree. Confirm which checkout owns each change and how it will be reviewed. If one PR cannot cover the required writes, revise the plan before changing the store.
- **Model selection** uses Python 3 and the bb CLI on the worker host. The [selector](skills/openspec-deliver-series/scripts/roles.py) reads the live catalog and recommends routine, technical and escalation roles. The current provider is the default. Recommendations use capability descriptions. Pricing is unknown, and you can specify permitted providers and models. For manual discovery see [worker selection](skills/openspec-deliver-series/references/workers.md).
- **Optional GitHub.com monitoring** needs a running POSIX host, private thread storage, Python 3, authenticated GitHub CLI with `gh event listen --follow`, and permission to notify the owning bb thread. Without monitoring, resume manually at the recorded checkpoint.

Development checks used bb 0.52.0, OpenSpec 2.3.0, Python 3.12 and GitHub CLI 2.106.1 on Linux. Check feature availability on your own host.

## Example workflow

### 1. Plan

> /openspec-plan-series Add opt-in JSON export to our CLI, then a consumer that reads the exported format. Preserve the default output. Give each change its own PR. Save a private plan and handoff. Planning only.

Review the [plan](skills/openspec-plan-series/assets/series.md). The first change defines and tests the format. The consumer waits until that contract has landed and passed the base branch checks. Planning grants no authority to implement or publish.

### 2. Deliver

Continue in the same thread or attach the reviewed plan to a new one. A path in another thread's storage may be inaccessible. Adapt the permissions to the intended scope. This example stops at the first draft.

> /openspec-deliver-series Deliver the attached plan in order. Use bb child workers on my current provider. I authorize a fresh worktree, implementation, tests, native spec sync and archive, topic commits, a topic push and one draft PR for the first change. Stop at that draft for my review. Leave all merges to humans.

For a whole series, specify whether workers may update PRs, mark them ready, reply to reviews, resolve addressed threads and monitor for a human merge. Specify the endpoint, for example “Continue automatically after each verified merge and passing base checks, through verification of the final merge.” Automatic continuation during pending CI needs an authorized CI listener or delayed check. The PR watcher exits after notifying the coordinator of a merge.

The coordinator uses one writer at a time, independent proposal and implementation review, and fresh checks after a revision. Native OpenSpec confirmations still apply. Some versions require a new request between Propose and Apply. An agent follows these instructions, so keep repository protections and required checks enabled.

### 3. Resume

> /openspec-deliver-series Resume from the attached plan and tracker under the original limits. Confirm the current PR head, worker status and archive state before continuing.

The [tracker](skills/openspec-deliver-series/assets/state.md) records the current writer, branch, candidate, checks, review threads and next action. A [watcher](skills/openspec-deliver-series/references/handoff.md) can notify the coordinator of PR changes. Every notification triggers a fresh check. A notification alone never authorizes advancement. Host loss or a failed notification can require manual recovery.

Keep plans, trackers, provider output, watcher files and terminal logs in private storage. These can contain internal identifiers, branch names and review metadata. Share only the evidence intended for the PR.

## Development

The canonical sources are in `skills/`. The `.bb/skills` link lets bb discover them in this checkout. The plugin and project-copy instructions use the source directories directly.

```sh
bb plugin build .
python3 -B -m unittest discover -s tests -v
```

The offline tests check packaging, critical workflow instructions, model selection and watcher behavior with simulated GitHub and bb operations. They do not publish PRs or validate live CI. When changing a protected instruction, review the corresponding test and use the [behavioral scenarios](tests/workflow-evals.md) to check agent decisions and side effects separately.

[MIT license](LICENSE)
