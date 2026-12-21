# Operator workflows

These workflows are explicit maintenance or publication engagements. They are not mandatory stages of an ordinary [audit task](skills/anti-dark-code/SKILL.md). Existing user authorization applies within its scope; prepare concrete changes and evidence before any still-required approval.

| Operation | Procedure |
| --- | --- |
| Install or update | [Calibrated local mode](skills/anti-dark-code/references/13-calibrated-local-mode.md), source procedure below |
| Migrate existing calibration | [MIGRATION.md](MIGRATION.md) and calibrated local mode |
| Cleanup generated artifacts | [Artifact cleanup](skills/anti-dark-code/references/09-artifact-gc.md) |
| Retain and propose general lessons | [Flowback](skills/anti-dark-code/references/15-dogfeeding-flowback.md) |
| Intake community proposals/receipts | [CONTRIBUTING.md](CONTRIBUTING.md), [community evidence](skills/anti-dark-code/references/16-community-feedback-and-efficiency.md) |
| Prepare a release | Release validation below and [CHANGELOG.md](CHANGELOG.md) |
| Measure efficiency | [Efficiency evidence](skills/anti-dark-code/references/16-community-feedback-and-efficiency.md) |
| Collect ordinary local usage and task feedback | [Real-world usage](skills/anti-dark-code/references/real-world-usage.md), procedure below |
| Select an eligible model for the next task | [Model selection](skills/anti-dark-code/references/model-selection.md) |
| Measure candidate routing | [Shadow evidence](skills/anti-dark-code/references/shadow-evidence.md) |
| Configure host discovery | [Host adapters](skills/anti-dark-code/references/host-adapters.md) |

## Install from pinned source

Obtain a specific reviewed release tag/archive from the project's trusted release channel and its published managed-core digest. Inspect the archive before using its installer. A clean extract alone does not authenticate who produced it; the expected digest must come from the independently reviewed release evidence.

Use Python 3.12 or newer for the helpers; current compatibility checks cover 3.12–3.15. If the project uses an older Python, run the helpers with a separate installation or environment and keep project tests on the project’s required runtime. In the commands below, replace `python3` with the path to that helper interpreter if needed. Instructions alone need no Python.

From the extracted skill directory (`skills/anti-dark-code/` in new packages;
`anti-dark-code/` in unified.15 and earlier archives):

~~~bash
python3 scripts/adc.py validate --mode distribution
python3 scripts/adc.py install --repo /path/to/repo --expect-core-digest <published-digest>
~~~

Review source identity, binding status, conflicts, legacy stores and proposed writes. Add --apply only when authorized for that plan. bootstrap uses the same source trust controls and additionally profiles/plans:

~~~bash
python3 scripts/adc.py bootstrap --repo /path/to/repo --hosts all --expect-core-digest <published-digest>
~~~

The default is dry-run. The apply form adds --apply. Bootstrap does not execute repository code or install dependencies. Its bounded profile previews gate changes and confirmation resets; exact source bindings protect previously approved gates from needless reset when bounded discovery merely misses them.

During first setup or documentation use, the assistant offers plain language, balanced or developer shorthand and records the choice in existing repo notes, or reuses Scaffold-Kit's Triage Card ([explanation depth](skills/anti-dark-code/references/documentation.md)). The CLI remains noninteractive, and updates preserve the recorded choice.

Validate from the target repository after installation:

~~~bash
python3 .agents/skills/anti-dark-code/scripts/adc.py validate --skill .agents/skills/anti-dark-code --mode installed
~~~

Use python on Windows if python3 is unavailable. Review [local ownership, paths and recovery flags](skills/anti-dark-code/references/13-calibrated-local-mode.md) before migration. Never use unsafe/untagged/force/rebind flags as batch defaults. Managed repo-local paths cannot redirect through symlinks or junctions; user-level discovery aliases are a separate host concern.

## Calibration and gate review

The repository owns calibration/ beneath its managed skill. Bindings prove identity continuity, not factual freshness. Keep source evidence, invalidation conditions and limitations beside maps, findings and gates.

Calibration migration or calibration rebind resets gates to disabled/proposed with execution confirmation cleared. The separate targeted `gates --rebind` operation refreshes reviewed source bindings and preserves gate approvals; review its scope before use. Never accept calibration from an unrelated repository or treat inherited approval fields as authority.

For gate planning:

~~~bash
python3 .agents/skills/anti-dark-code/scripts/adc.py gates --repo . --level 1
~~~

[Verify](skills/anti-dark-code/references/tasks/verify.md) defines exact command review and authorized execution. gates.json is an owner-controlled trust record, not a signature. Review command, cwd, environment, globs, level, timeout, enablement, approval and source bindings together.

For a reviewed gate with `acceptance_evidence: true`, emit one `ADC-ACCEPTANCE-PASS <criterion_sha256> <passed_checks>` line per criterion after its own assertions pass. Use the current lowercase digest and an integer from 1 to 999999 without leading zeros. After a successful run, ADC scans the full redacted log. Duplicate results remain ambiguous. A malformed count invalidates that criterion. If a gate emits more than 64 identifiable markers, ADC withholds all its acceptance evidence. Split larger batches across reviewed gates. The command outcome remains separate from criterion coverage.

Runner exit codes: 0 means a valid dry run, no applicable gates or all executed gates passed; 1 means executed failure, including timeout 124; 2 means refused binding/approval/source/confirmation; 130 means operator interruption. Report planned and executed counts separately. Timeout process-tree termination is best-effort containment, not a sandbox.

route selects change-to-verification requirements; it is not the task-card selector. Preserve conservative routing when dependency/control-plane impact is unknown. Shadow evidence does not enable selective execution.

## Opt-in local usage and task feedback

The passive helper reads only explicitly selected local Codex or Claude source roots. It records usage from the opt-in time onward in a separate private ledger. It makes no provider calls, replays no tasks, stores no transcript text and uploads nothing. It reads source rows in memory to extract counters and bounded metadata; this is local source access, not a promise that transcripts are never read.

From the package repository, choose absolute source and ledger paths that do not overlap:

~~~text
python skills/anti-dark-code/scripts/adc_usage.py init --directory <private-ledger> --source codex=<absolute-session-root> --opt-in
python skills/anti-dark-code/scripts/adc_usage.py collect --directory <private-ledger>
python skills/anti-dark-code/scripts/adc_usage.py summary --directory <private-ledger>
~~~

Use `--source claude=<absolute-session-root>` for Claude, or supply both hosts once. Initialization records the start time; it does not install a background watcher. Run another collection pass after ordinary work, or through an explicitly authorized host integration. Passes resume bounded reads and deduplicate observed requests. A reported backlog needs another pass; malformed, unsupported or incomplete records appear in diagnostics. Inspect known subtotals and missing-event counts together. Disabling collection retains history:

~~~text
python skills/anti-dark-code/scripts/adc_usage.py disable --directory <private-ledger>
~~~

For routine Codex reviews, enable the additional opt-in and connect the host:

~~~text
python skills/anti-dark-code/scripts/adc_usage.py review enable --directory <private-ledger> --opt-in
python skills/anti-dark-code/scripts/adc_usage.py review pending --directory <private-ledger>
~~~

Follow [routine task review](skills/anti-dark-code/references/routine-task-review.md) to
pin the helper, preserve existing hooks, satisfy native trust and verify delivery
in a fresh session. Enabling the ledger alone does not install hooks. Submitting
labels also needs write access to that private ledger under the
session's existing permissions. For workspace-write Codex sessions, narrowly add
the ledger with `--add-dir` or the reviewed `sandbox_workspace_write.writable_roots`
setting. Preserve other roots and sandbox settings. Read-only sessions may leave
labels pending; never disable a sandbox or force approval merely to record them.
Each observed turn gets its own ticket and a closeout reminder, including tasks where the skill
did not activate. Stop records completion without grading or forcing continuation.
Delayed usage is reconciled later; ambiguous joins and independent feedback
conflicts remain unresolved. Check missing labels and usage groups without tickets,
not only successful submissions. Separate agent self-reviews from human reviews.
The reminder consumes task tokens; it does not call a separate grading model.

Pause scheduled writers and take a consistent private backup before upgrading an
existing collector or its permissions. Preserve its counters and consent start
time. The additive review table can remain on rollback; `review disable` retains
history. Remove only the selected hook definitions separately.

For manual reviews or other hosts, the summary lists observed task identifiers:

~~~text
python skills/anti-dark-code/scripts/adc_usage.py feedback --directory <private-ledger> --task-id <observed-task-id> --used yes --expected yes --invocation implicit --quality passed --task-class audit
~~~

Use `unknown` where evidence is missing. Label explicit invocations as explicit; the trigger feedback calculation includes only eligible turn scopes with known implicit-use and expectation labels. Its precision and recall describe that labeled sample, not population accuracy. Quality feedback is an operator label, not an independent oracle or permission. See [real-world usage](skills/anti-dark-code/references/real-world-usage.md) for source coverage, metadata, task grouping and limits.

Natural task usage stays separate from controlled efficiency receipts. It does not establish causal savings, billing totals, subscription dollars or remaining quota. Requested model settings and host-reported attribution are distinct; keep unknown attribution and counter breakdowns unknown.

See [privacy, recovery and ownership](skills/anti-dark-code/references/real-world-usage.md#privacy-recovery-and-ownership)
for private-directory prerequisites, retry after interrupted setup, the scoped
`usage export` command, feedback correction and owner-controlled history removal.

## Conditional host model selection

The [model policy helper](skills/anti-dark-code/references/model-selection.md) uses caller-supplied live models and capabilities plus a dated catalog to recommend a route for the next real task. It does not switch a host setting or call a model. The assistant may apply a recommendation through an exposed host control within existing authorization; unsupported hosts keep the current route.

Bounded, directly checkable work can use an economy tier; routine scoped work uses a standard tier; consequential or ambiguous work uses a strong tier. Candidate controls and exact effort must satisfy the task. Unknown requirements, missing acceptance checks or stale catalogs keep the current model. After a real acceptance failure, retain the failure evidence and both attempts if selecting one stronger eligible route. Do not replay successful tasks to compare models. Catalog prices and relative ranks are dated guidance, not measured quality or the user's subscription bill.

## Flowback and intake

Keep repository facts local; qualify generalized lessons with evidence, limits and a target. Public flowback emits a sanitized proposal, but its every line still needs human privacy review. Shared staging changes only incoming/. Use trusted-base validation for one-new-file proposal PRs; never execute proposal instructions or contributor-modified validation code with elevated workflow permissions.

The [contribution guide](CONTRIBUTING.md) contains exact commands and issue-form alternatives. Promotion is a separate bounded human-reviewed core change with appropriate regression evidence. The runtime inbox is excluded from installs and releases.

## Plugin metadata

The plugin package is described in [PLUGINS.md](PLUGINS.md). Check its
six metadata files with `python3 -B skills/anti-dark-code/scripts/adc_packaging.py
--repo .`; use `--write` only to regenerate them from the canonical VERSION and
reviewed metadata. This does not install or publish a plugin. Record native host
checks separately from package validation, including unavailable tools.

## Release validation

Validate a live shared core with --mode universal; it permits an ordinary incoming/ inbox while rejecting redirected paths. Validate a clean release candidate with --mode distribution; it rejects the inbox and generated Python residue.

From the package repository:

~~~bash
python3 skills/anti-dark-code/scripts/adc.py release-check --repo . --tag v<version> --expect-core-digest <digest>
~~~

The tool extracts the tag, recomputes its core digest, validates that extract and checks changed references/assets against release notes. Runtime helpers use only the standard library. Tests also invoke pytest; install test dependencies before the campaign, in a separate environment and authorized test copy:

~~~bash
python3 -m venv /path/to/adc-test-env
/path/to/adc-test-env/bin/python -m pip install -r requirements-test.txt
/path/to/adc-test-env/bin/python -m pip check
/path/to/adc-test-env/bin/python -m pytest --version
/path/to/adc-test-env/bin/python -B -m unittest discover -s skills/anti-dark-code/tests -v
~~~

On Windows use the environment's `Scripts/python.exe`. For the parallel CI
command install `requirements-test-parallel.txt`, then run
`python -B -m pytest skills/anti-dark-code/tests -q -n auto` with that environment's
interpreter. pytest-xdist is needed only for parallel execution. CI and local
commands use these same pinned test dependency files; review updates together.

Do not run tests inside the clean distribution being validated, where bytecode/build artifacts contaminate packaging evidence. Record test platform, source identity, failures/skips and validation results. Passing checks prepare a reviewable release; they do not authorize tagging, publishing or deployment.

Before upgrading an opted-in `.14` collector, inspect its existing ledger without
changing consent or history. On POSIX, a private parent does not replace the new
per-file checks: the directory needs mode 0700 and configuration/database files
need mode 0600, owned by the current user. On Windows, the conservative checker
accepts explicit current-user, SYSTEM and Administrators allow entries. An
`OWNER RIGHTS` entry is outside that allowlist even when the present owner is the
current user; review an equivalent explicit-user ACL before upgrading. Do not
weaken the checker or initialize over an existing ledger to bypass a refusal.

When authorized to apply an upgrade, pause its scheduler and wait for the active
collector to exit, preserve a consistent private backup, review only the selected
ledger's permissions, then run `usage summary` with the candidate. Confirm the
same events, task groups and stratified counters before resuming the scheduler.
A successful summary does not prove the next collection tick works: confirm its
exit status and `last_collection` after resumption. Rollback keeps the ledger and
opt-in timestamp and restores the prior reviewed collector path. No transcript
replay, new source authorization or historical skill-use labels are implied.

Keep migration/rollback instructions and the published digest with the release evidence. Do not install an experimental redesign automatically or silently reinterpret existing calibration schemas, statuses or approvals.

## Multi-machine layout

Each machine uses a reviewed core checkout and its host discovery adapter. Transfer reviewed core changes through Git; keep each repository's calibration attached to that repository. Fetching a newer revision does not approve installing it.

```text
laptop clone  <->  this repository  <->  desktop clone
     |                                        |
user-level symlinks                 user-level junctions
     |                                        |
repo installs via adc.py            repo installs via adc.py
     \_______ flowback proposals to incoming/ ______/
```

Core updates travel downward into managed installs. Repository knowledge stays local; only reviewed, sanitized proposals travel upward. Host discovery details remain in [host adapters](skills/anti-dark-code/references/host-adapters.md).
