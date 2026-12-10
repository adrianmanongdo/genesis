# GENESIS / Autonomous Engineering Platform

**Release 1.0 — cloud-first, free-resource constrained.** An actual Python orchestration engine, not a visual mockup. 49 specialist role policies in five departments are dynamically grouped into planning, implementation and independent AI review calls. GitHub Actions executes development cycles and stores versioned project source and decision history. The browser dashboard reads real status; it cannot run jobs by itself.

## Start here (no local Python, Node, or Docker needed)

1. Create a **public** GitHub repository named `genesis`, using `main` as the default branch. Use it only for nonconfidential projects. Extract this archive and upload **all contents** (including hidden `.github/` and `.gitignore`) to the repository. The repository root must contain `genesis/`, `.github/`, `qa/`, `docs/`, and `projects/`. If the GitHub web uploader skips hidden directories, create `.github/workflows/genesis.yml` using **Add file → Create new file**, then paste the supplied workflow. Do not upload the ZIP as a single file. Alternatively use GitHub Desktop or git.
2. Create an OpenRouter account and a free API key at <https://openrouter.ai/keys>. Do not add credits or a payment method if your budget is strictly zero. In GitHub go to **Settings → Secrets and variables → Actions → New repository secret**, name it `OPENROUTER_API_KEY`, and paste the key there. Never put it in a source file, prompt, dashboard, or commit.
3. In **Settings → Actions → General**, allow the required actions and ensure the workflow may write repository contents (the release job explicitly requests `contents: write`). Keep GitHub Actions enabled. Repository rules must allow the bot to push to `main`; do not disable protections on a valuable existing repository just to run this experiment. Use a dedicated disposable repository.
4. Open **Actions → Genesis development cycle → Run workflow**, choose branch `main`, and enter an ID such as `pixel-world`, your brief, runtime `web`, action `develop`. A first cycle plans one task, generates a candidate, reviews it and attempts sandboxed QA. If quota runs out, the project is saved as deferred for the next run. You can inspect the Actions log. You do not need to leave your PC on.
5. Optional dashboard: **Settings → Pages → Deploy from a branch → main → /docs**. Once the initial site is available, visit `https://YOUR-USERNAME.github.io/genesis/`. The dashboard fetches the latest `docs/status.json` directly from your public repository, so it does not rely on automated Pages rebuilds. Or open `docs/index.html` locally and enter `owner/repository`. This browser UI is read-only; its cloud-controls link opens the real workflow form for launch/pause/resume.
6. Continuous mode: after each recorded cycle the release job immediately requests the next workflow run, if an active project and at least three free-budget calls remain and no provider cooldown is active. The oldest active project is selected. A 15-minute watchdog (UTC minutes 7, 22, 37, 52) recovers from missed dispatches and resumes after quota replenishment; GitHub may delay jobs. This is not a mandatory wait between successful cycles. The preflight skips QA/release when there is no eligible work. Provider deferrals trigger a 15-minute global cooldown (60 minutes for missing credentials). Resume also queues a cycle when eligible. For an explicit manual iteration, run with the ID and a blank brief. Pause/resume via the same workflow's `action` control. Manual `develop` with a specific ID can run one iteration even if paused. Stop entirely by disabling the workflow in Actions.

## Supported runtimes and quality evidence

| Runtime | Output | Execution gate |
|---|---|---|
| `web` | HTML/CSS/JS, local SVG and procedural art, root `index.html` | Actual Chromium browser smoke at desktop and mobile sizes, checks title, visible content, horizontal overflow, JS errors and remote requests; optional owner-defined interactions. |
| `python` | Standard-library command-line app, root `app.py` | Python syntax/heuristic safety scan and sandboxed `--self-test`; optional owner-defined CLI cases. |
| `node` | Node built-in command-line app, root `app.mjs` | Node syntax and sandboxed `--self-test`; optional owner-defined CLI cases. |

No package installation from generated source, external libraries, native Android/desktop packaging, paid inference, production service provisioning, binary assets, or external networking in candidate tests. Large apps eventually exceed the configured file/context limit (60 files, 32 KB/file, 180 KB total, bounded context). Game animation and original artwork are authored as SVG, CSS, JS canvas or procedural assets; these are text-model outputs, not separate image/video/audio generation services. No real humans or separate persistent AI workers are employed. Model quality varies and independent role prompts are not necessarily independent underlying models.

## Architecture & trust model

```text
Owner prompt / schedule → pick project + immutable brief + state
  → PLAN (leadership, architect, domain specialists)
  → BUILD (engineers, UI / creative / animation as relevant)
  → REVIEW (QA, security, regression, release)
  → Candidate artifact (text files only; validated paths and size)
  → Separate read-only-token QA job / disposable Docker container
  → Hash-bound report → release job (write token, no code execution)
  → Git commit of accepted source + state; otherwise retain last stable source
  → Dashboard, persistent backlog, next scheduled iteration
```

The system caps its own counted calls at 40/day (UTC), up to 5 per cycle, normally 3. Automatic cycles require at least 3 remaining calls; the final 1–2 are left unused to avoid partial runs. Immediate dispatch requires the workflow token actions: write permission; if disabled, the watchdog is the fallback. There is no persistent 24/7 runner, and the free quota may be consumed early in the day. The default uses `openrouter/free`; set repository variable `GENESIS_MODEL` to a currently available `provider/model:free` if preferred. No paid-model fallback is allowed by the code. Provider quotas are authoritative, may use a different reset time, and the local ledger is best-effort: cancelled jobs or failed pushes can lose usage accounting. Free-only endpoints are the primary financial guard; use an uncredited account. Public-repo standard hosted runners are free under GitHub's applicable terms. No workflow runs on private repositories or non-main branches. Avoid excessive usage, and review changing provider terms. Free providers may process or retain prompts/code; never submit confidential data, employer data, keys, personal information, or proprietary assets.

QA is separated from inference and release; generated files cannot change workflow, harness, owner contracts, root engine or spending rules. Docker candidate execution is network-disabled, resource-limited, non-root and read-only with temporary space; no API secrets, GitHub tokens or Docker socket are mounted. The runner may pull trusted runtime images and install the pinned Playwright dependency before sandbox execution. Docker is not a perfect security boundary. The static scan is heuristic, AI review is fallible, and CLI self-tests can be insufficient or dishonest. A passing result is **not** evidence of complete functional correctness, security, accessibility, or performance. The engine does not automatically deploy generated apps, execute them on your PC, or rewrite its own protected controller. Review source before distributing or running it outside the test sandbox. To harden for adversarial/production use: pin all GitHub actions to reviewed commit SHAs and container images to verified digests, use stronger isolated execution, expand independent contracts and manual release approval. This starter uses version tags and mutable image tags for ease of setup.

## Add independent acceptance tests (recommended)

Create `qa/contracts/PROJECT-ID.json` yourself in the trusted repository root. It is never editable by the AI. Browser example:

```json
{"browser":[{"action":"visible","selector":"#count"},{"action":"click","selector":"#increment"},{"action":"contains","selector":"#count","value":"1"}]}
```

Browser steps: `visible`, `click`, `fill`, `contains`. CLI example:

```json
{"cli":[{"args":["add","2","3"],"exit":0,"stdout":"5"}]}
```

Use `contains` instead of `stdout` for substring checks. Contracts are smoke/functional examples, not coverage measurement. Add regression assertions as the project grows. The QA gate fails closed if Docker or the browser package is unavailable. Generated self-tests cannot alter owner contracts; a malicious candidate may still attempt to game externally observable tests. Keep review human-supervised for high-risk apps.

## Project files & recovery

- `projects/ID/project.json`: immutable original brief, runtime, active flag.
- `projects/ID/src/`: most recent accepted source only.
- `projects/ID/state.json`: version, attempts, backlog, review/QA history.
- `docs/status.json`: portfolio summary and usage ledger.
- `genesis/roles.py`: 49 specialist instructions (not 49 concurrent inference calls).
- `genesis/core.py`: provider, budget, scheduler, planning, patch validation, release.
- `genesis/quality.py`, `qa/`: independent gates, browser and CLI harnesses.

Rejected/deferred cycles keep the previous version. Restore an older source version via Git history (pause the project first; restore only `projects/ID/src`, then resume; version number remains a monotonically increasing release count). To change the original goal, create a new project ID. If a push races with another commit, it fails rather than overwriting history; rerun. GitHub scheduled workflows may be disabled after 60 days of inactivity. A project that keeps passing can still add unnecessary features; curate the brief, pause it when satisfied and add owner tests. Genesis does not promise useful improvements forever.

## Local developer verification (optional)

Python 3.10+; no Python package dependencies for the engine.

```sh
python -m unittest discover -s tests -v
python -m genesis.core generate --out proposal.json --project demo --prompt "Make a simple counter" --runtime web
python -m genesis.quality --proposal proposal.json --out report.json --static-only
```

Set the API key as an environment variable using your shell's secure method for live calls. `--static-only` is intentionally unable to authorize a release. Do not fabricate QA reports for real releases. The test suite uses a fake provider and simulated isolated reports to exercise state transitions. Cloud runs, live API calls, and Docker execution are not validated by that suite. Use `python -m http.server 8080 --directory docs` to view the initial dashboard locally without a repository.

## Provider references
- <https://openrouter.ai/collections/free-models/> — free models and free router, current quotas.
- <https://docs.github.com/en/actions/concepts/billing-and-usage> — Actions billing rules.
- <https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows> — schedule disable behavior.
- <https://docs.github.com/en/actions/reference/security/secure-use> — workflow security guidance.
