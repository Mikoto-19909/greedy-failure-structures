# Research analysis

The [R5 study](r5_structure_report.zh-CN.md) gives the [attainable final gaps at
fixed first-step loss](r5_frontier_theorem.zh-CN.md), the [required order of
intersections](r5_intersection_proofs.zh-CN.md), and [budget and packing
proofs](r5_budget_proofs.zh-CN.md). The [combined PDF](../output/pdf/r5_structure_report.zh-CN.pdf)
and [offline explorer](../docs/r5_structure_explorer.zh-CN.html) include a fixed-degree
counterexample from an R3 endpoint. The analysis adds no confirmation samples.

For local-only outputs, supplemental audits and retired worktree archives, use
the [historical reports and evidence index](historical_evidence.zh-CN.md).
It distinguishes local access from evidence available in Git history or frozen snapshots.

The [CPU/Numba/CUDA delivery summary](acceleration_delivery.zh-CN.md) links the
existing measured results and complete archives without duplicating large data
in the source tree. See the [optional CPU verification guide](../docs/r2_fast_verification.zh-CN.md).

The [R2 exploration report](r2_exploration_report.zh-CN.md) completes the fixed-size
budget grid: 1,800 source graphs, 13,000 budget records and independent verification.
The [F2 design](r2_exploration_design.zh-CN.md) and [usage guide](r2_usage.zh-CN.md)
describe the frozen inputs and reproducible commands. Selected evidence is published on protected evidence branches and linked by immutable commit from each report.
The [R3 confirmation report](r3_confirmation_report.zh-CN.md) completes the
[frozen design](r3_confirmation_design.zh-CN.md): 3,000 new source graphs and 12,000
independently verified endpoints establish the specified protocol contrast.
See the [execution guide](r3_confirmation_usage.zh-CN.md) for recovery and verification commands.

The [R3 fixed-degree counterexample tool](../docs/r3_counterexamples.zh-CN.md)
finds exploratory pairs for E0 and first-step irrecoverability while preserving
indexed row and column degrees. It saves exact O/O1 witnesses and replayable
switches; it does not run or replace the R3 confirmation protocol.

For hands-on counterexample experiments, start with the
[experiment walkthrough](../docs/counterexample_experiments.zh-CN.md).
`counterexamples.ps1` offers short commands for mining, creating a conjecture,
searching it, and independently checking the result before displaying it.

The [bounded conjecture refuter](conjectures_usage.zh-CN.md) searches explicit
structural premises for a violation of a Greedy coverage-ratio claim. It checks
the exact witness independently and distinguishes domain exhaustion from an
unfinished search.

The [counterexample miner and reducer](counterexamples_usage.zh-CN.md) selects
Greedy failures from saved R1/R1c instances or instance JSON and produces smaller,
independently checked replay cases. These selected cases support explanation and
testing, not population failure-rate estimates.

Start with the [R1c confirmation report](r1c_confirmation_report.md). Its fixed
3,000 new seed pairs meet the interval-width target but do not establish the
direction of the conditional tie-avoidability difference. The
[configuration, raw inputs, trajectories and summaries](../experiments/r1c_confirmation_v1/)
support the report and figure.

The [high-overlap pilot report](overlap_pilot_v1.md) explains the original
fixed comparison, observed failure rates, structural diagnostics, and limitations.
The [configuration and data](../experiments/core_rq/overlap_pilot_v1/) accompany
the report; [core_overlap_pilot.py](core_overlap_pilot.py) computes the paired
analysis and figure directly from the configuration and CSV inputs.

The [R1 prefix and exchange report](r1_prefix_exchange_report.md) completes the
exploratory follow-up on the same 60 instances, with six separate functional
examples. It locates the first loss of optimal reachability and compares one-swap
with up-to-two-swap recovery. The [design](r1_prefix_exchange_design.md),
[analysis](greedy_failure_paths.py), [independent recomputation](validate_greedy_failure_paths.py),
and [saved trajectories and summaries](../experiments/r1_prefix_exchange_v1/)
accompany the findings. The [R1c new-sample design](r1c_confirmation_design.md)
fixes 3,000 new seed pairs and a single primary contrast in tie-avoidable failure
proportions. The [analysis and validation commands](r1c_confirmation_usage.md)
are implemented and independently checked on the complete formal batch as well
as the preflight and functional examples. R1c, R2 and R3 confirmation are complete.
The [R4 final research report](r4_final_research_report.zh-CN.md)
([PDF](../output/pdf/r4_final_research_report.zh-CN.pdf)) consolidates the simple,
prefix and L5 DUAL certificates on the same 1,800 graphs and 13,000 budget records.
It covers the proved certification boundary, independent validation, complete costs
and the limited additional tightening. The [F4 report](r4_calibration_report.zh-CN.md)
and [DUAL usage guide](r4_dual_usage.zh-CN.md) retain the original evidence and commands.
Both evidence batches have verified remote snapshots; larger-instance work remains unexecuted.

The [workflow speed comparison](gate_speed_comparison_report.md) measures the
same experiment commands and local research-delivery steps before and after
removing the gates. Its [paired timings and workflow steps](../experiments/gate_speed_comparison_v1/)
support a scoped performance observation, not a model reasoning-speed claim.

For new research, keep the configuration, seeds, raw results, and analysis
script. Link reports directly to their data. The
[contribution guide](../CONTRIBUTING.md#research-workflow) describes this workflow.
Use its [research report outline](../CONTRIBUTING.md#document-structure) to cover
the question, method, results, interpretation, and reproduction steps. Adapt the
headings and length to the study.
