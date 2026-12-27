"""Module-level selection. Only mixed modules need narrower exceptions."""
from pathlib import PurePosixPath

# Verification families keep their existing known answers and rejection checks.
RESEARCH_MODULES = {
    'r5': ('test_r5_mechanisms',),
    'r4': ('test_r4_prefix_bounds', 'test_r4_dual'),
    'r3_counterexamples': ('test_r3_counterexamples',),
    'counterexample_workflow': ('test_counterexample_workflow',),
    'conjectures': ('test_conjectures',),
    'counterexamples': ('test_counterexamples',),
    'pilot': ('test_core_overlap_pilot',),
    'r1': ('test_greedy_failure_paths', 'test_research_verification'),
    'r1c': ('test_r1c_confirmation', 'test_r1c_report'),
    'r2': ('test_r2_budget_grid',),
    'accel': ('test_verification_completion', 'test_r2_production_backends'),
    'r3': ('test_r3_feasibility', 'test_r3_confirmation'),
    'online_matching': ('test_online_matching_research',),
}
# Producer, verifier, and shared helper ownership; tools need no fake second solver.
ANALYSIS_OWNERS = {
    'r5_degree_window.py': 'r5',
    'validate_r5_degree_window.py': 'r5',
    'r5_evidence.py': 'r5',
    'r5_frontier.py': 'r5',
    'r5_instances.py': 'r5',
    'r5_projection.py': 'r5',
    'r5_smt.py': 'r5',
    'r5_structure.py': 'r5',
    'r5_study.py': 'r5',
    'validate_r5_mechanisms.py': 'r5',
    'r4_dual.py': 'r4',
    'r4_dual_core.py': 'r4',
    'r4_dual_io.py': 'r4',
    'r4_dual_preflight.py': 'r4',
    'validate_r4_dual.py': 'r4',
    'r4_inputs.py': 'r4',
    'r4_prefix_bounds.py': 'r4',
    'validate_r4_prefix_bounds.py': 'r4',
    'r3_counterexamples.py': 'r3_counterexamples',
    'validate_r3_counterexamples.py': 'r3_counterexamples',
    'counterexample_workflow.py': 'counterexample_workflow',
    'conjecture_spec.py': 'conjectures',
    'refute_conjecture.py': 'conjectures',
    'validate_conjecture.py': 'conjectures',
    'mine_counterexamples.py': 'counterexamples',
    'validate_counterexamples.py': 'counterexamples',
    'core_overlap_pilot.py': 'pilot',
    'greedy_failure_paths.py': 'r1',
    'validate_greedy_failure_paths.py': 'r1',
    'r1c_confirmation.py': 'r1c',
    'validate_r1c_confirmation.py': 'r1c',
    'r1c_design_check.py': 'r1c',
    'render_r1c_confirmation_report.py': 'r1c',
    'compare_research_workflow_speed.py': 'tool',
    'r2_design.py': 'r2',
    'r2_budget_grid.py': 'r2',
    'validate_r2_budget_grid.py': 'r2',
    'validate_r2_budget_grid_fast.py': 'accel',
    'verification_completion.py': 'accel',
    'r2_production_backends.py': 'accel',
    'r2_numba_backend.py': 'accel',
    'r2_cuda_backend.py': 'accel',
    'r3_feasibility.py': 'r3',
    'validate_r3_feasibility.py': 'r3',
    'r3_confirmation_inputs.py': 'r3',
    'r3_confirmation.py': 'r3',
    'validate_r3_confirmation.py': 'r3',
}

RESEARCH_OWNERS = {
    'analysis': ANALYSIS_OWNERS,
    'independent_research/online_matching_recourse': {
        'analyze.py': 'tool',
        'finalize.py': 'tool',
        'fixtures.py': 'online_matching',
        'matching.py': 'online_matching',
        'run.py': 'online_matching',
        'test_matching.py': 'online_matching',
        'verify.py': 'online_matching',
        'verify_three_point.py': 'online_matching',
        'extension_20260925/ablation.py': 'online_matching',
        'extension_20260925/chain_first.py': 'online_matching',
        'extension_20260925/continuous_four_bounds.py': 'online_matching',
        'extension_20260925/four_exact.py': 'online_matching',
        'extension_20260925/four_budget2_policy.py': 'online_matching',
        'extension_20260925/four_request_game.py': 'online_matching',
        'extension_20260925/long_sequence.py': 'online_matching',
        'extension_20260925/local_freeze.py': 'online_matching',
        'extension_20260925/local_freeze_study.py': 'online_matching',
        'extension_20260925/plots.py': 'tool',
        'extension_20260925/random_raw.py': 'online_matching',
        'extension_20260925/verify_ablation.py': 'online_matching',
        'extension_20260925/verify_four_game.py': 'online_matching',
        'extension_20260925/verify_four_exact.py': 'online_matching',
        'extension_20260925/verify_four_budget2_policy.py': 'online_matching',
        'extension_20260925/verify_long_sequence.py': 'online_matching',
        'extension_20260925/verify_local_freeze.py': 'online_matching',
    },
}

# Most research code shares the same instance and verification routines.
# R5 has its own small examples. Native acceleration has separate dependencies.
def research_group(owner: str) -> str:
    if owner == 'online_matching':
        return 'matching'
    if owner in ('r5', 'accel'):
        return owner
    return 'coverage' if owner in ANALYSIS_OWNERS.values() else owner


RESEARCH_GROUPS = {research_group(owner) for owner in RESEARCH_MODULES}
GROUPS = RESEARCH_GROUPS | {'shared', 'dashboard', 'review', 'rust', 'diagnostics',
                            'extended', 'checks', 'cuda'}
PLATFORM = {'test_reproducibility', 'test_records', 'test_benchmark_compatibility',
            'test_benchmark_modules', 'test_contracts_compatibility', 'test_cli', 'test_cli_e2e'}
# These two classes exercise the pure Python fallback without a native build.
PYTHON_ADAPTERS = {'test_algorithms_rust.AlgorithmBackendTests',
                   'test_structure_rust.StructureBackendTests'}


def module_group(module: str) -> str:
    for owner, modules in RESEARCH_MODULES.items():
        if module in modules:
            return research_group(owner)
    if module.startswith('test_dashboard') or module in {'test_comparison_components', 'test_component_expansion'}:
        return 'dashboard'
    if module.startswith(('test_prepare_review', 'test_review_')):
        return 'review'
    if module.endswith('_rust'):
        return 'rust'
    if module == 'test_r2_production_cuda':
        return 'cuda'
    if module in {'test_check_profiles', 'test_ci_routing', 'test_freeze_evidence'}:
        return 'checks'
    if module in {'test_cartography', 'test_cli_e2e', 'test_compare_matrix_outputs', 'test_fault_injection'}:
        return 'extended'
    return 'shared'  # A new, unrecognised module cannot silently disappear.


def affected_groups(paths: list[str]) -> set[str]:
    """Union of consumers for validated, non-document PR paths. Unknown means full."""
    groups = {'shared'}
    if not paths:
        return GROUPS
    for path in paths:
        p = PurePosixPath(path)
        name = p.name
        if path.startswith('independent_research/online_matching_recourse/'):
            folder = 'independent_research/online_matching_recourse'
            relative = p.relative_to(folder)
            if (p.suffix == '.py' and not {'output', 'evidence'}.intersection(relative.parts)
                    and relative.as_posix() not in RESEARCH_OWNERS[folder]):
                return GROUPS
            groups.add('matching')
        elif (path.startswith('src/maxcover/dashboard') or path == 'scripts/benchmark_dashboard_index.py'
              or (p.parent == PurePosixPath('tests') and name.endswith('_browser.cjs'))):
            groups.add('dashboard')
        elif path in {'scripts/prepare_review.py', 'scripts/review_local.py', 'scripts/review_process.py'}:
            groups.add('review')
        elif path.startswith('experiments/rust_profile/') or path in {
                'scripts/profile_rust.py', 'scripts/benchmark_algorithms_rust.py'}:
            groups.update({'rust', 'diagnostics'})
        elif path.startswith('native/structure/'):
            groups.update({'rust', 'coverage', 'r5', 'accel', 'extended', 'diagnostics'})
        elif p.parent == PurePosixPath('analysis') and name in ANALYSIS_OWNERS:
            owner = ANALYSIS_OWNERS[name]
            if owner == 'r5':
                groups.add('r5')
            elif owner == 'accel':
                groups.update({'accel', 'coverage'})
            elif owner != 'tool':
                # R2 helpers feed R3/R4. R5 uses R3 switches and R4 certificates.
                # The Dashboard consumes counterexamples and archived study outputs.
                groups.update({'coverage', 'accel', 'r5', 'dashboard'})
            else:
                return GROUPS
        elif p.parent == PurePosixPath('tests') and name.startswith('test_') and p.suffix == '.py':
            group = module_group(p.stem)
            if group in {'shared', 'checks'}:
                return GROUPS
            groups.add(group)
            if group in {'cuda', 'coverage'}:
                groups.add('accel')
        else:
            return GROUPS
    return groups


REQUIRED_RESEARCH = {
    'r5': (
        'test_r5_mechanisms.StructureTests.test_bounds_are_not_ordered_and_invalid_partitions_are_rejected',
        'test_r5_mechanisms.StructureTests.test_degree_window_coloring_and_missing_realization',
        'test_r5_mechanisms.StructureTests.test_regular_and_degree_four_boundary',
        'test_r5_mechanisms.StructureTests.test_joint_frontier_realizes_each_integer_and_rejects_impossible_inputs',
        'test_r5_mechanisms.StructureTests.test_critical_intersection_order_and_sharp_parity_pairs',
        'test_r5_mechanisms.StructureTests.test_minimal_split_exhaustive_and_smt_domain',
        'test_r5_mechanisms.StructureTests.test_oscillations_are_distinct',
        'test_r5_mechanisms.StructureTests.test_projection_missing_state_and_witness_corruption',
        'test_r5_mechanisms.StructureTests.test_r3_shape_and_no_universal_pair_oracle',
        'test_r5_mechanisms.StructureTests.test_registered_pair_bound_and_all_small_uniform_systems',
    ),
    'online_matching': (
        'test_online_matching_research.OnlineMatchingResearchTests.test_matching_policies_and_independent_trace_rejection',
        'test_online_matching_research.OnlineMatchingResearchTests.test_three_point_known_value_and_missing_future_rejected',
        'test_online_matching_research.OnlineMatchingResearchTests.test_chain_and_free_first_known_values_and_illegal_actions',
        'test_online_matching_research.OnlineMatchingResearchTests.test_randomized_raw_game_known_certificate_and_nonfinite_input',
        'test_online_matching_research.OnlineMatchingResearchTests.test_ablation_tiny_trajectory_and_corrupt_or_incomplete_output',
        'test_online_matching_research.OnlineMatchingResearchTests.test_four_arrival_known_values_and_corrupt_or_incomplete_witness',
        'test_online_matching_research.OnlineMatchingResearchTests.test_continuous_rounding_known_bounds_and_corrupt_certificate',
        'test_online_matching_research.OnlineMatchingResearchTests.test_long_sequence_reset_and_independent_rejection',
        'test_online_matching_research.OnlineMatchingResearchTests.test_continuous_four_rational_witnesses_and_action_sets',
        'test_online_matching_research.OnlineMatchingResearchTests.test_local_blocks_budget_and_independent_rejection',
        'test_online_matching_research.OnlineMatchingResearchTests.test_explicit_four_budget2_policy_and_independent_rejection',
    ),
    'r4': (
        'test_r4_dual.R4DualTests.test_hand_examples_strict_tightening_and_unequal_size_certification',
        'test_r4_dual.R4DualTests.test_all_tiny_set_systems_bound_exact_optimum_and_match_independent_checker',
        'test_r4_dual.R4DualTests.test_nonmaximal_partition_and_reduced_residual_budget_are_rejected',
        'test_r4_dual.R4DualTests.test_resume_rebuild_and_stale_pass_cannot_authorize_changed_data',
        'test_r4_dual.R4DualTests.test_independent_record_validation_rejects_sources_references_and_completion',
        'test_r4_dual.R4DualTests.test_cli_valid_invalid_and_resource_interruption',
        'test_r4_dual.R4DualTests.test_runtime_accounting_rejects_live_resume_and_recovers_real_hard_exit',
        'test_r4_dual.R4DualTests.test_simultaneous_hard_exit_recovery_has_exactly_one_owner',
        'test_r4_dual.R4DualTests.test_frozen_code_revision_accepts_prose_and_rejects_code_changes',
        'test_r4_dual.R4DualTests.test_preflight_report_recovery_rechecks_records_without_production',
        'test_r4_prefix_bounds.R4PrefixTests.test_known_bounds_failed_prefix_endpoints_and_zero_union',
        'test_r4_prefix_bounds.R4PrefixTests.test_independent_validation_rejects_bounds_references_sources_and_completion',
        'test_r4_prefix_bounds.R4PrefixTests.test_resume_rebuild_and_stale_pass_cannot_authorize_changed_data',
        'test_r4_prefix_bounds.R4PrefixTests.test_cli_valid_invalid_and_resource_interruption',
    ),
    'r3': (
        'test_r3_feasibility.R3FeasibilityTests.test_valid_switches_and_damaged_endpoints',
        'test_r3_feasibility.R3FeasibilityTests.test_equal_column_degrees_cannot_change_exposure',
        'test_r3_feasibility.R3FeasibilityTests.test_first_loss_is_distinct_from_final_failure',
        'test_r3_confirmation.R3ConfirmationTests.test_frozen_configuration_and_seed_domains',
        'test_r3_confirmation.R3ConfirmationTests.test_valid_record_and_corrupt_references_and_chains',
        'test_r3_confirmation.R3ConfirmationTests.test_recovery_summary_and_stale_pass_rejected',
        'test_r3_confirmation.R3ConfirmationTests.test_original_graph_unit_and_hoeffding_interval',
        'test_r3_confirmation.R3ConfirmationTests.test_resource_exhaustion_does_not_generate_replacements',
    ),
    'r2': (
        'test_r2_budget_grid.R2BudgetTests.test_exactly_k_canonical_witnesses_and_duplicate_sets',
        'test_r2_budget_grid.R2BudgetTests.test_complete_graph_and_corrupt_inputs',
        'test_r2_budget_grid.R2BudgetTests.test_resume_and_independent_reconstruction',
        'test_r2_budget_grid.R2BudgetTests.test_incomplete_and_mismatched_designs_rejected',
        'test_r2_budget_grid.R2BudgetTests.test_metric_denominators_and_bootstrap_unit',
        'test_r2_budget_grid.R2BudgetTests.test_analyze_rejects_changed_inputs_despite_old_passed_status',
    ),
    'accel': (
        'test_verification_completion.FastVerificationTests.test_compiled_completion_matches_independent_small_cases',
        'test_verification_completion.FastVerificationTests.test_fallback_is_explicit_and_does_not_hide_calculation_errors',
        'test_verification_completion.FastVerificationTests.test_cli_spawn_resume_and_corruption_rejection',
        'test_r2_production_backends.ProductionBackendTests.test_numba_exactness_and_bounds',
        'test_r2_production_backends.ProductionBackendTests.test_timing_includes_solver_and_failures_are_not_success',
        'test_r2_production_backends.ProductionBackendTests.test_cpu_spawn_resume_csv_and_completed_cuda_without_device',
    ),
    'r3_counterexamples': (
        'test_r3_counterexamples.R3CounterexampleTests.test_same_e0_pair_has_equal_degrees_and_opposite_first_step_outcomes',
        'test_r3_counterexamples.R3CounterexampleTests.test_bad_degrees_forced_optimum_paths_and_false_completion_are_rejected',
        'test_r3_counterexamples.R3CounterexampleTests.test_budget_boundaries_and_no_legal_switch_never_make_false_claims',
        'test_r3_counterexamples.R3CounterexampleTests.test_recoverable_first_step_is_not_final_greedy_success',
    ),
    'counterexample_workflow': (
        'test_counterexample_workflow.CounterexampleWorkflowTests.test_default_mining_excludes_fixtures_and_verifies_selected_cases',
        'test_counterexample_workflow.CounterexampleWorkflowTests.test_design_refute_overrides_and_show_work_end_to_end',
        'test_counterexample_workflow.CounterexampleWorkflowTests.test_invalid_parameters_and_ambiguous_results_fail_without_overwriting',
    ),
    'conjectures': (
        'test_conjectures.ConjectureTests.test_equal_size_conjecture_has_a_known_counterexample',
        'test_conjectures.ConjectureTests.test_exhaustion_budget_and_empty_domains_are_distinct',
        'test_conjectures.ConjectureTests.test_false_completeness_and_corrupt_witness_are_rejected',
    ),
    'counterexamples': (
        'test_counterexamples.CounterexampleTests.test_known_answer_and_independent_reduction',
        'test_counterexamples.CounterexampleTests.test_false_optimum_and_incomplete_results_are_rejected',
        'test_counterexamples.CounterexampleTests.test_budget_exhaustion_never_claims_minimality',
    ),
    'pilot': (
        'test_core_overlap_pilot.PilotInputTest.test_complete_synthetic_input_is_accepted',
        'test_core_overlap_pilot.PilotStatisticsTest.test_four_cells_and_exact_two_sided_tail',
        'test_core_overlap_pilot.PilotInputTest.test_selected_coverage_mismatch_is_rejected_for_both_algorithms',
        'test_core_overlap_pilot.PilotInputTest.test_nonoptimal_reference_is_rejected',
    ),
    'r1': (
        'test_research_verification.ResearchVerificationTests.test_saved_r1_evidence_recomputes_without_producer',
        'test_research_verification.ResearchVerificationTests.test_false_r1_optimum_is_rejected',
        'test_greedy_failure_paths.GreedyFailurePathTests.test_partial_neighborhood_never_claims_local_optimality',
    ),
    'r1c': (
        'test_r1c_confirmation.R1cInputTests.test_valid_chain_and_invalid_outputs',
        'test_r1c_confirmation.R1cInputTests.test_partial_budget_or_failed_verification_never_publishes_output',
        'test_r1c_confirmation.R1cInputTests.test_self_consistent_but_false_optimum_is_rejected_by_enumeration',
        'test_r1c_report.R1cReportPathTests.test_nested_data_paths_resolve_from_repository_not_report_directory',
        'test_r1c_report.R1cReportPathTests.test_external_data_remains_an_absolute_executable_path',
    ),
}
OPTIONAL_CASES = {
    'test_p3_oracle.OptionalOracleTests.test_oracle_matches_branch_and_bound_on_200_random_instances',
    'test_core_overlap_pilot.PilotStatisticsTest.test_chart_displays_failure_fractions_on_fixed_zero_to_one_axis',
}

# Explicit hardware checks; ordinary CPU discovery keeps declared optional skips.
CUDA_CASES = {
    'test_r2_production_cuda.CudaProductionTests.test_real_kernel_counts_boundaries_and_runtime_failure',
    'test_r2_production_cuda.CudaProductionTests.test_real_cuda_owner_checkpoint_and_csv',
}
