# Changelog

## 0.3.0
- **FMEA is now component and deployed-artefact level, not code review.** Stage 3 items are runtimes (per runtime ID), critical interfaces and infrastructure instances. A failure mode is a failure of the item's function as seen from outside (unavailable, degraded, wrong or stale, duplicated, lost, stuck, fails to recover). A scope test and an exclusion rule keep code defects out of the rated rows.
- Code-level findings are kept, unrated, in `code_observations[]` and a report appendix. They are not in `fmea.csv`.
- New **resilience controls inventory** per runtime in `design.json` (`resilience_controls`: timeouts, retries, circuit breakers, idempotency, probes, limits, graceful shutdown, rehydration, config and secret handling and so on, per dependency, with citations; `absent` only after deploy files were searched too). Stage 3 subagents get a controls digest (controls joined with topology fields) and no source files.
- Structured enumeration: per-item function statements, a failure-type grid, a catalogue by item class (service, worker, cache, database, broker, gateway, external, UI) and a topology angle (single replica or zone, region loss, rollout and rollback, probes, noisy neighbour, rotation, observability).
- Row schema extended: `item_type`, `function`, `failure_type`, `level`, `blast_radius`, `recovery_mode`, `related_rows`. Shared-infrastructure failures are recorded once on the infrastructure item; consumers reference them and describe only their own behaviour.
- Report: detail organised by component and interface under each deployable artefact, a component by failure-type heat map, an artefact roll-up (per runtime with roll-up per artefact), and the unrated code-observations appendix.
- State: new `fmea_method` block (`method_version`, `design_schema`, `rows_schema`, controls inventory coverage). **Method migration**: a run on state from an older method runs only the controls inventory pass, retires old rows to `retired[]` (kept, not deleted, not in the CSV), re-runs Stage 3 and regenerates the report. Components, entry points, topology, matrix, views and posture are reused.
- Validation checklist items 11 to 14 (scope, coverage, shared infrastructure, report consistency) and a new rule.

## 0.2.5
- Fix: `design.md`, `topology.md` and the report could end up with no diagrams, because the Mermaid lived only in `views.json` and no rendering step or required contents were defined. Added a "Required rendering" section: each `.md` file must embed its required Mermaid diagrams (design: system component diagram, a diagram per critical flow, focused views; topology: deployment diagram and delivery-chain diagram; report: system overview, deployment overview, a risk overlay with RPN per node, and all focused views).
- A render step now runs at each checkpoint and at stage completion, records the diagram count against the required count in `stages.<name>.render`, and re-renders from the JSON if a `.md` file is missing diagrams. Stages cannot complete without their required diagrams.
- Clarified that the 12-node/20-edge limit applies to focused views only; overview diagrams are layered (Level 0 by domain, Level 1 per group) instead of being dropped or turned into tables.
- Added Mermaid hygiene rules and a validation checklist item for diagram presence.

## 0.2.4
- Added a service-to-service and service-to-infrastructure **integration matrix** to `design.md` (and a risk-focused subset in the report), projected from structured data via a new `integration_edges[]` in `design.json`. Rows carry source runtime ID, target runtime or infrastructure ID, direction, protocol/queue/topic, purpose, evidence and status/confidence. Statuses: `confirmed`, `inferred`, `gap` (known unresolved) and `not-evidenced` (not established by the inspected sources). Subagent design returns now state counterpart, direction, protocol, channel and status per interface/dependency.
- Added **focused inbound/outbound Mermaid views** for critical flows, critical runtime roles and material FMEA exposure, generated from `design.json`, `topology.json` and `integration_edges` into a new derived `views.json`, with recorded selection rationale, omitted flows, visual grouping that preserves every runtime ID, 12-node/20-edge limits with numbered parts, and `generated_from` hashes to detect drift.
- Added **multi-region/zone and CI/CD posture** per deployable unit in `topology.json` and the topology summary, with statuses `confirmed`, `gap` or `not-evidenced`, and a rule not to infer multi-region support from multiple hosts, replicas or environments.
- Extended the staleness cascade, stage completion gates (partial output is allowed and labelled `PARTIAL`; stages are not complete while required coverage is pending), the report structure, and added a consolidated validation checklist. Existing FMEA rows and CSV lines are unchanged unless new information changes a supported risk finding.

## 0.2.3
- Entry point inventory and reconciliation before design slices are assigned: every `main()`, worker, custom bootstrap, `run-*.sh`, service definition, component registry and deployment task is inventoried across all in-scope repos.
- Each independently launched or configured process is its own runtime component, even when it shares a module, artifact or ZIP with other processes.
- External dependency artifacts with application-like names are treated as candidates to investigate (source, callers, interfaces, IDs, queues, ports, launchers, deployment references), with `[gap]` where source or mapping is unavailable.
- A reconciliation table (entry point, owning module, artifacts, process/component ID, launch/config evidence, topology link, disposition) is kept in `design.json` and `design.md` and shown in the component confirmation step.
- The design and topology cross-cutting passes check every production-looking entry point; neither stage can complete until each maps to a runtime component and topology unit or has an explicit disposition (library, test/tool-only, non-production, unresolved gap).

## 0.2.2
- The skill prints its version as the first line of every run, and records it in the state file and the headers of the design, topology and report. On resume or re-run it compares versions and flags a difference instead of silently mixing outputs.
- Added `scripts/check-version.py` to keep the version consistent across files at release time.

## 0.2.1
- Runtime infrastructure (databases, cache clusters, brokers, external services) is shown as explicit nodes, separate from shared code libraries, with evidence-cited edges from each service, including indirect dependencies via DI, cache managers, config and lifecycle/shutdown code.
- Infrastructure appears in flow diagrams where it participates.
- Diagrams are reconciled against the structured dependencies and the topology's shared-infrastructure inventory before the design completes; unresolved links become explicit `[gap]` nodes or edges.

## 0.2.0
- The skill pauses after identifying components and asks the user to confirm the list before deeper analysis.
- Selective reading strategy: structure first, search for seams, read hotspots, per-component file budget; later stages work from the saved design and topology, not the source.

## 0.1.0
- Initial release: design baseline, deployment topology, FMEA and report stages; hand-written doc bootstrap; per-stage persistence and resume; subagent fan-out with model tiers.
