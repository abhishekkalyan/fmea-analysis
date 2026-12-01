# Changelog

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
