# fmea-analysis

A Claude skill that runs an evidence-based **FMEA (Failure Mode and Effects Analysis)** on an application, starting from its source code repository (or repositories).

Point it at a mono repo or a set of repos. It reads the code, writes a design document if none exists, reads your deployment scripts to work out how the components are actually deployed, then produces a human-readable FMEA report with ranked risks and recommended actions.

> Status: v0.3.0. The skill has been written and reviewed but not yet run against a real application. Expect to tune it on your first run.

## Contents

- [What you get](#what-you-get)
- [How it works](#how-it-works)
- [Install](#install)
- [How to use it](#how-to-use-it)
- [Reading strategy](#reading-strategy)
- [Runtimes, integration matrix, views and posture](#runtimes-integration-matrix-views-and-posture)
- [Output files](#output-files)
- [Resuming and re-running](#resuming-and-re-running)
- [If you already have a hand-written design doc](#if-you-already-have-a-hand-written-design-doc)
- [Mono repo and multi repo](#mono-repo-and-multi-repo)
- [Subagents and cost](#subagents-and-cost)
- [Rating scales](#rating-scales)
- [Safety and limits](#safety-and-limits)
- [Repo layout](#repo-layout)

## What you get

After a run, an `fmea/` folder containing:

- `fmea-report.md`: the deliverable. Executive summary, top risks, a priority table, detail per component, recommended actions, and assumptions and gaps.
- `fmea.csv`: the same failure modes, sortable in a spreadsheet.
- `design.md` and `topology.md`: the design and deployment topology the analysis is based on. These are useful on their own. They include an integration matrix, focused inbound/outbound diagrams for the critical flows and runtimes, and a multi-region/zone and CI/CD posture summary for each deployable unit.
- Machine-readable state and data files that let the skill resume and re-run incrementally.

Every finding cites evidence (`repo/path:line`) or is marked `[inferred]`, `[assumed]` or `[gap]`, so you can see what is fact and what is judgement.

## How it works

Four stages. Each one saves its result to disk before the next depends on it.

```
 source repos ──► 1. Design baseline ──┐
                                       ├─► 3. FMEA ──► 4. Report
 deploy scripts ► 2. Deployment topology┘
```

1. **Design baseline.** Identifies the components from structure, **pauses for you to confirm the list**, then reads selectively (never every file) and builds `design.md` / `design.json`: components, interfaces, data stores, external dependencies, resilience behaviour in code (timeouts, retries, idempotency, circuit breakers, health checks, rehydration logic), observability and key end-to-end flows. Before assigning work it inventories every executable entry point (mains, workers, bootstraps, launch scripts, service definitions, deployment tasks) so that each independently launched process becomes its own runtime component, even when several share a module or ZIP. Runtime infrastructure (databases, cache clusters, brokers, external services) appears as distinct nodes with evidence-cited edges, separate from shared code libraries, and diagrams are reconciled against the structured data.
2. **Deployment topology.** Reads Dockerfiles, Kubernetes/OpenShift manifests, Helm, Kustomize, Terraform and similar, CI/CD pipelines and environment config. Maps each component to its artifact, deployable unit and runtime placement (replicas, probes, zones, shared infrastructure), including when the code, the chart and the environment values live in different repos. It also records, per unit, the multi-region/zone and CI/CD posture. Writes `topology.md` / `topology.json`.
3. **FMEA.** A component and deployed-artefact level analysis. For each runtime, critical interface and infrastructure instance, lists how it can fail to do its job (unavailable, degraded, wrong or stale, duplicated, lost, stuck, fails to recover), with causes, local and system effects, blast radius, recovery mode, existing prevention and detection controls, and Severity / Occurrence / Detection ratings. Computes RPN (S x O x D) and flags anything with severity of 9 or more regardless of RPN. Proposes specific actions. Code defects are not FMEA findings: they are listed unrated in an appendix. See "How the FMEA is scoped" below.
4. **Report.** Renders `fmea-report.md` and `fmea.csv` from the saved data.

Because the stages save their interpretation (`design.json`, `topology.json`, `fmea-rows.json`), later stages and later runs read those files instead of re-reading the source, unless something changed.

## Install

Requires [Claude Code](https://claude.com/claude-code) for the full experience (subagent fan-out, file access to your repos). The skill also works as a plain skill elsewhere, with parallel subagents unavailable.

### Option 1: as a plugin (recommended)

In Claude Code:

```
/plugin marketplace add abhishekkalyan/fmea-analysis
/plugin install fmea-analysis@fmea-analysis
```

Plugin skills are namespaced, so the skill is invoked as `/fmea-analysis:fmea-from-source`. Claude will also pick it up automatically when you ask for an FMEA.

To update later:

```
/plugin marketplace update fmea-analysis
```

### Option 2: as a personal skill (plain `/fmea-from-source`)

```bash
git clone https://github.com/abhishekkalyan/fmea-analysis.git
mkdir -p ~/.claude/skills
cp -r fmea-analysis/skills/fmea-from-source ~/.claude/skills/
```

### Option 3: as a project skill (shared with your team via the repo)

From the root of the application repo:

```bash
mkdir -p .claude/skills
cp -r /path/to/fmea-analysis/skills/fmea-from-source .claude/skills/
```

### Option 4: Claude.ai

Zip the `skills/fmea-from-source` folder (the zip should contain the `fmea-from-source/` folder with `SKILL.md` inside) and upload it under Settings > Capabilities > Skills. Without file-system and subagent access, you would have to paste or attach the code you want analysed, so this is only practical for small codebases.

## How to use it

Start Claude Code in the application repo (or a folder containing all the repos) and ask. Examples:

```
Run an FMEA on this repo.
```

```
Run an FMEA on the order-service, pricing-service and gateway repos in ~/work,
deployment is in ~/work/platform-gitops. Critical flows: order entry and amend.
```

```
Refresh the FMEA, the code has changed since last time.
```

```
Only refresh the deployment topology.
```

```
Run the FMEA with the economy cost profile.
```

The skill asks only for things it cannot find: which repos are in scope, where the output should go (default `fmea/` in the primary repo), the scope boundary, and your critical business flows if they are not obvious from the code. State your critical flows up front if you can, because severity ratings are anchored to them.

**It pauses once for you to confirm the components.** Before any deep analysis it shows the components it identified (name, paths, type, whether separately deployable, purpose, confidence), the external and shared infrastructure it found, and any mismatches such as a chart with no matching code. Reply with corrections (rename, merge, split, add, remove, out of scope) or confirm. On re-runs it only asks again if the component list changed, and then only about the difference. In unattended runs it proceeds on its best judgement and marks the result as unconfirmed.

## Reading strategy

The skill does not read every file. The goal is to understand the architecture and its failure behaviour, not to review every line.

1. **Structure first.** Directory tree, build and module files, READMEs and entry points identify the components. Generated code, vendored dependencies, build output, lockfiles, test data and assets are skipped.
2. **Search for the seams.** Targeted searches find where each component talks to the outside (APIs, queues, databases, caches, config) and where resilience is handled (timeouts, retries, circuit breakers, idempotency, health checks, shutdown, startup).
3. **Read the hotspots** those searches point to, plus a couple of representative files per component as a sanity check.
4. **Budget.** Roughly 15 to 25 files per component. If the evidence is still thin it records a gap instead of reading more, and may ask whether to go deeper on a critical component.
5. **The FMEA works from the saved design and topology**, not from the source. It reopens code only to verify a specific citation.

The trade-off is that something buried in an unread file can be missed. Gaps are recorded, and the design notes which files and searches each conclusion rests on, so you can see how it was reached. This is not a substitute for a code review.

## How the FMEA is scoped

The FMEA asks how each deployed runtime, interface and piece of infrastructure can fail to deliver its function, and what that does to the critical flows. It is not a code review.

- **Items:** one per runtime ID (rolled up per deployable artefact in the report), one per critical interface, and one per infrastructure instance.
- **Scope test:** a row counts only if it would show up as unavailability, degradation, wrong, duplicate, lost, stale, stuck or slow behaviour of the item, whichever line of code caused it. Bugs, code smells, validation gaps and library vulnerabilities go to an unrated appendix and are not in the CSV.
- **Code is evidence of controls only.** Stage 1 records a resilience controls inventory per runtime (timeouts, retries, circuit breakers, idempotency, probes, limits, graceful shutdown, rehydration, config and secret handling), with citations, and `absent` is only claimed after the deploy files were searched too. The FMEA works from that inventory plus topology, not from source.
- **Shared infrastructure is analysed once**, with a blast radius that lists every consumer. Consumers get rows only for their own behaviour when it fails.
- **Re-running on state from an older version** runs only the controls inventory pass, retires the old rows (kept, not deleted) and redoes the FMEA and report. Components, topology, matrix and views are reused.

## Runtimes, integration matrix, views and posture

These outputs exist to make the analysis easy to review. All of them are generated from the structured data (`design.json`, `topology.json`), never maintained as separate prose, so they cannot silently drift from it.

**Runtime IDs.** Every independently launched or configured process gets one unique runtime ID, taken from the entry point reconciliation table (entry point, owning module, artifacts, process/component ID, launch evidence, topology link, disposition). The same ID is used in the design, the topology, the matrix and the diagrams. IDs are never merged or silently renamed. Entry points that are libraries, test or tool only, non-production or unresolved are listed with their disposition, so none is silently absent.

**Integration matrix** (in `design.md`, with a risk-focused subset in the report). One row per source runtime, target, channel and direction, with columns: source runtime ID, target (runtime or infrastructure ID), direction, protocol / queue / topic, purpose, evidence and status / confidence. Databases, brokers, caches, gateways and third-party systems are always distinct targets. Each row has one of four statuses:

| Status | Meaning |
| --- | --- |
| `confirmed` | Both ends and the relationship are established by cited evidence (`repo/path:line`). |
| `inferred` | Reasoned from cited indirect evidence. Labelled as inferred, with its premises, and never drawn as fact. |
| `gap` | The relationship, or information needed to resolve it, is known to be unresolved (for example a topic with no consumer found in scope, or a call target whose config value is unavailable). |
| `not-evidenced` | The inspected sources do not establish whether the relationship exists. Used only where something creates an expectation to check, never for arbitrary pairs. |

**Focused inbound/outbound views** (Mermaid, in `design.md` and the report). Concise diagrams for the critical flows, the critical runtime roles (ingress, owners of critical state, sole producers or consumers on a critical channel, coordinators) and, in the report, the runtimes with material FMEA exposure. Each view records why it was selected, and flows that were left out are listed with a reason. There is no diagram per launcher: runtimes with the same role and identical edges can share one visual node, which lists every member's runtime ID, while the matrix keeps one row per runtime. Edges are labelled with direction and protocol or purpose. Confirmed edges are solid, inferred and gap edges are dashed and labelled, and `not-evidenced` relationships are listed but not drawn. Diagrams are limited to 12 nodes and 20 edges, with larger views split into numbered parts. Views record the hashes of the data they were generated from, and a mismatch forces regeneration.

**Multi-region/zone and CI/CD posture** (in `topology.md`, per deployable unit). Each unit reports:

- *Multi-region/zone*: known regions or placement, replication and failover evidence, and open questions. Multi-region support is never inferred from multiple hosts, replicas or environments.
- *CI/CD*: pipeline or release definition references, where the artifact comes from, the deployment mechanism, rollout and rollback evidence, and any missing activation or health-check step.

Posture uses `confirmed`, `gap` (a required or expected mapping or control is unresolved or missing in the available deployment model) or `not-evidenced` (the inspected material does not establish whether it exists). A unit's overall status is `gap` if any required part is a gap, otherwise `not-evidenced` if any part is, otherwise `confirmed`.

**Partial output.** At any checkpoint the skill can emit partial matrices, diagrams and summaries, clearly labelled `PARTIAL` with the runtimes, flows or units still pending. A stage is never marked complete while required coverage is pending.

A gap or not-evidenced status does not by itself create an FMEA row. The existing rule applies: where evidence is silent, ratings are conservative and marked `[assumed]`.

## Output files

```
fmea/
  .fmea-state.json      run state and stage checkpoints
  .work/                scratch space for subagent work, deleted when stages finish
  design.md / .json     design baseline, integration matrix and entry point reconciliation (human-readable / structured)
  design-validation.md  only on a first run that bootstrapped from a hand-written doc
  topology.md / .json   deployment topology and posture (human-readable / structured)
  views.json            focused-view selections and generated Mermaid, with the hashes they came from
  fmea-rows.json        failure modes, written incrementally
  fmea-report.md        the human-readable FMEA
  fmea.csv              the same failure modes, sortable
  CHANGELOG.md          what changed between runs
```

The report contains: executive summary, system and topology overview (focused views, the risk-focused part of the integration matrix and the posture summary), method and scales, priority table (by RPN, plus a separate list of severity 9 or 10 items), detail by component and flow, recommended actions, assumptions and gaps, and a change log.

Nothing is committed or pushed unless you ask. Review `fmea/` and commit it yourself if you want it versioned.

## Resuming and re-running

State is saved in `fmea/.fmea-state.json` after every wave of work, with per-stage status (`not_started`, `in_progress`, `complete`, `stale`), per-item progress, and the repo commit SHAs and file hashes each stage was built from.

- **Interrupted run:** ask for the FMEA again. The skill reads the state, tells you where it got to, and carries on. At most one wave of work is lost.
- **Code or deployment changed:** the skill diffs each repo against the recorded commit, maps changed files to components, re-analyses only those, and marks dependent topology links and FMEA rows stale so only they are redone. Changes are logged in `CHANGELOG.md`.
- **Nothing changed:** it reuses everything and says so.
- **Derived outputs:** if design interfaces or dependencies change, the integration matrix is re-projected, affected views are regenerated, and FMEA rows are marked stale for the items at both ends of a changed edge. If topology placement or posture changes, only the views for the affected unit are regenerated and the FMEA rows for its items are re-checked. Rows stay unchanged unless the new information changes a supported risk finding, and any such change is logged in `CHANGELOG.md`.

## If you already have a hand-written design doc

On the **first run only**, if there is no skill-generated design but a hand-written one exists (architecture docs, ADRs, README sections), the skill:

1. extracts the checkable claims in it;
2. validates each against the source as `confirmed`, `contradicted` or `unverifiable`, and writes the results to `design-validation.md`;
3. builds its own `design.md` from the code, using the hand-written doc as a map. Confirmed content is kept, contradicted content is corrected to what the code shows, and unverifiable items are carried with a visible tag;
4. records the bootstrap in the state file.

From then on it **never relies on the hand-written doc again**. Subsequent runs follow the normal incremental path from its own design, even if the hand-written doc is still in the repo. It never modifies the hand-written doc. Ask explicitly if you want it re-validated.

## Mono repo and multi repo

The skill detects workspace and multi-module layouts for monorepos. For multi-repo applications, give it all the relevant repos, including any separate infra, Helm or GitOps repo. It links component to artifact to deployable unit across repos using image names, chart names, artifact IDs and service names. If a link cannot be established from the files it has, it records a gap and asks for the missing repo rather than guessing.

## Subagents and cost

For larger codebases the main session fans work out to subagents in waves of about 6 (never more than 8 in flight), one per component or deployable unit, each given only its own slice of the context. The main session does all file writes, validation, cross-component analysis and rating calibration.

- Design extraction and topology discovery can run at the same time, since topology discovery does not need the design.
- FMEA for a component can start as soon as that component's design and topology link are ready.
- Pipelining only kicks in for roughly 8 or more items. Smaller runs go strictly stage by stage, which is simpler.
- Subagents propose ratings; the main session sets the final ones for consistency, keeping both for traceability.
- Returns from subagents are spot-checked by opening cited file locations. Failed or doubtful returns are retried once on a stronger model.

Cost profiles (set when you ask, default `balanced`):

| Work | economy | balanced | max |
| --- | --- | --- | --- |
| Topology discovery | haiku | haiku, sonnet for complex templating | sonnet |
| Design extraction | sonnet | sonnet | opus |
| FMEA drafting | sonnet | sonnet | opus |

## Rating scales

All 1 to 10. RPN = Severity x Occurrence x Detection.

- **Severity:** 1 no noticeable effect; 4 degraded non-critical function; 7 critical flow degraded or data inconsistency; 9 critical flow down or data loss; 10 safety, regulatory or financial-integrity breach.
- **Occurrence:** 1 effectively prevented by design; 3 unlikely, strong controls; 5 plausible, partial controls; 7 likely, weak controls; 9 expected, no controls.
- **Detection:** 1 automatically detected and alerted before impact; 4 detected by monitoring after minor impact; 7 detected only by users or manual checks; 10 undetectable.

Ratings are engineering judgement backed by a one-line rationale tied to evidence. Where the code and deployment files are silent, the skill rates conservatively and marks the rating `[assumed]`. Treat the output as a structured starting point for a review with the owning engineers, not a final verdict.

## Safety and limits

- Read-only on application repos. It writes only to the output folder.
- It does not run application code, build scripts, hooks or deploy commands. Repo content is treated as untrusted data.
- It only sees what is in the repos you give it. Runtime behaviour, cloud console configuration, undocumented manual processes and anything configured outside the repos will appear as gaps.
- Static analysis cannot prove a control works. A retry or health check found in code or config is evidence it was intended, not that it behaves correctly under failure.
- Very large systems may be covered in stages. The skill says what was covered and what is deferred rather than skimming everything.

## Repo layout

```
.claude-plugin/
  plugin.json           plugin manifest
  marketplace.json      marketplace manifest (so /plugin marketplace add works)
skills/
  fmea-from-source/
    SKILL.md            the skill: workflow, state handling, fan-out, scales, report format
scripts/
  check-version.py      release check: version agrees across plugin.json, SKILL.md and CHANGELOG.md
CHANGELOG.md            release notes
README.md
LICENSE
```

## Versions and releasing

Every run starts by printing `fmea-from-source vX.Y.Z`, and the version is recorded in `fmea/.fmea-state.json` and in the headers of the design, topology and report. If you re-run with a newer version, the skill tells you and re-checks outputs whose format or rules changed rather than mixing versions. See [CHANGELOG.md](CHANGELOG.md).

To release: bump `version` in `.claude-plugin/plugin.json`, the `metadata.version`, the `**Skill version**` line and the print line in `skills/fmea-from-source/SKILL.md`, and add a section to `CHANGELOG.md`. Then run `python3 scripts/check-version.py`, which fails if any of them disagree.

## Licence

MIT. See [LICENSE](LICENSE).
