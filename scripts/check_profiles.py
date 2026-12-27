"""Small, explicit exceptions to automatic test discovery."""
from pathlib import PurePosixPath

# Reviewed existing cases only: new methods in these modules also default to core.
EXTENDED_CASES = {
    'test_cartography.CartographyPlanValidationTests.test_absent_repetition_is_rejected_even_after_recomputing_tables': 'cartography',
    'test_cartography.CartographyPlanValidationTests.test_coordinated_objective_edits_fail_even_after_rebuilding_tables': 'cartography',
    'test_cartography.CartographyPlanValidationTests.test_instance_table_is_checked_against_generated_instances': 'cartography',
    'test_cartography.CartographyPlanValidationTests.test_invalid_design_leaves_legacy_cartography_manifest_untouched': 'cartography',
    'test_cartography.CartographyPlanValidationTests.test_present_error_run_remains_a_missing_metric': 'cartography',
    'test_cartography.CartographyPlanValidationTests.test_real_outputs_validate_without_a_manifest': 'cartography',
    'test_cartography.CartographyPlanValidationTests.test_resume_removes_legacy_cartography_manifest_without_rerunning': 'cartography',
    'test_cartography.CartographyPlanValidationTests.test_wrong_run_algorithm_options_and_coordinated_seeds_are_rejected': 'cartography',
    'test_cartography.CartographyTests.test_bundled_design_has_formal_seed_and_algorithm_matrix': 'cartography',
    'test_cartography.CartographyTests.test_design_rejects_declared_pairs_that_are_not_seed_paired': 'cartography',
    'test_cartography.CartographyTests.test_force_clears_only_cartography_owned_artifacts_before_benchmark': 'cartography',
    'test_cartography.CartographyTests.test_pair_estimator_rejects_mismatched_observed_seeds': 'cartography',
    'test_cartography.CartographyTests.test_seed_group_is_a_nonempty_schema_three_case_field': 'cartography',
    'test_cartography.CartographyTests.test_seed_groups_produce_actual_paired_seeds': 'cartography',
    'test_ci_routing.GitRoutingTests.test_advanced_base_uses_common_ancestor_not_direct_base_diff': 'routing',
    'test_ci_routing.GitRoutingTests.test_allowlisted_document_rename_is_docs': 'routing',
    'test_ci_routing.GitRoutingTests.test_code_renamed_into_allowlist_is_full': 'routing',
    'test_ci_routing.GitRoutingTests.test_document_renamed_out_of_allowlist_is_full': 'routing',
    'test_ci_routing.GitRoutingTests.test_empty_diff_and_non_pr_events_are_full': 'routing',
    'test_ci_routing.GitRoutingTests.test_existing_mode_change_is_full': 'routing',
    'test_ci_routing.GitRoutingTests.test_malformed_events_and_bad_sha_values_are_full': 'routing',
    'test_ci_routing.GitRoutingTests.test_missing_objects_and_unrelated_histories_are_full': 'routing',
    'test_ci_routing.GitRoutingTests.test_symlink_and_gitlink_entries_are_full': 'routing',
    'test_ci_routing.GitRoutingTests.test_timeout_shallow_and_multiple_merge_bases_are_full': 'routing',
    'test_cli_e2e.CliEndToEndTests.test_default_quick_explicit_quick_and_demo': 'cli',
    'test_cli_e2e.CliEndToEndTests.test_replay_rejects_oversized_input_without_echoing_payload': 'cli',
    'test_cli_e2e.CliEndToEndTests.test_replay_uses_a_serialized_instance_end_to_end': 'cli',
    'test_compare_matrix_outputs.CompareMatrixOutputsTests.test_coverage_tamper_is_detected': 'artifacts',
    'test_compare_matrix_outputs.CompareMatrixOutputsTests.test_derived_flag_conflict_is_a_hard_error': 'artifacts',
    'test_compare_matrix_outputs.CompareMatrixOutputsTests.test_identical_copy_reproduces': 'artifacts',
    'test_compare_matrix_outputs.CompareMatrixOutputsTests.test_instance_id_tamper_is_detected': 'artifacts',
    'test_compare_matrix_outputs.CompareMatrixOutputsTests.test_missing_artifact_is_a_hard_error': 'artifacts',
    'test_compare_matrix_outputs.CompareMatrixOutputsTests.test_row_order_reversal_is_detected': 'artifacts',
    'test_compare_matrix_outputs.CompareMatrixOutputsTests.test_run_id_tamper_is_detected': 'artifacts',
    'test_compare_matrix_outputs.CompareMatrixOutputsTests.test_runtime_difference_is_exempt': 'artifacts',
    'test_compare_matrix_outputs.CompareMatrixOutputsTests.test_seed_change_is_detected_and_names_instance_id': 'artifacts',
    'test_compare_matrix_outputs.CompareMatrixOutputsTests.test_selected_tamper_is_detected': 'artifacts',
    'test_compare_matrix_outputs.CompareMatrixOutputsTests.test_status_difference_is_detected': 'artifacts',
    'test_compare_matrix_outputs.CompareMatrixOutputsTests.test_timeout_incumbent_difference_is_exempt': 'artifacts',
    'test_dashboard.DashboardHttpSecurityTests.test_alternate_ipv4_loopback_host_is_allowed': 'dashboard',
    'test_dashboard.DashboardHttpSecurityTests.test_ipv6_loopback_binding_is_supported': 'dashboard',
    'test_fault_injection.FaultInjectionGateTests.test_certificate_injection_on_a_legacy_adversarial_instance_is_rejected': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_certificate_injection_on_a_stochastic_family_is_rejected': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_complete_feasible_to_optimal_disguise_is_rejected': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_coverage_tamper_is_rejected': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_gap_tamper_is_rejected': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_instance_row_order_tamper_is_a_measured_blind_spot': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_instance_seed_tamper_is_a_measured_blind_spot': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_partial_certificate_injection_is_rejected': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_raw_result_seed_tamper_is_rejected': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_raw_row_order_tamper_is_a_measured_blind_spot': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_report_rewriting_does_not_change_numeric_validation': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_seed_and_run_id_tampers_are_rejected': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_selected_tamper_on_a_non_lazy_run_is_a_measured_blind_spot': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_selected_tamper_on_an_exact_run_is_a_measured_blind_spot': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_status_only_disguise_is_rejected': 'artifacts',
    'test_fault_injection.FaultInjectionGateTests.test_the_fixture_itself_validates': 'artifacts',
    'test_p4_adversarial.AdversarialSeverityConstructionTests.test_extended_grid': 'generators',
    'test_structure.GeneratorCalibrationTests.test_existing_random_generators_match_repaired_density_theory': 'generators',
}

def extended_group(test_id: str) -> str | None:
    return EXTENDED_CASES.get(test_id)

GROUPS = {'artifacts', 'cartography', 'routing', 'cli', 'generators', 'dashboard'}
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
    'r2': ('test_r2_budget_grid', 'test_verification_completion', 'test_r2_production_backends'),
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
    'validate_r2_budget_grid_fast.py': 'r2',
    'verification_completion.py': 'r2',
    'r2_production_backends.py': 'r2',
    'r2_numba_backend.py': 'r2',
    'r2_cuda_backend.py': 'r2',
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

def is_research(test_id: str) -> bool:
    module = test_id.split('.')[0]
    return (module in {m for values in RESEARCH_MODULES.values() for m in values}
            and not test_id.endswith('test_chart_displays_failure_fractions_on_fixed_zero_to_one_axis'))

def is_platform(test_id: str) -> bool:
    module = test_id.split('.')[0]
    return module in {'test_reproducibility', 'test_records', 'test_benchmark_compatibility',
                      'test_benchmark_modules', 'test_contracts_compatibility', 'test_cli'} or test_id.endswith(
                          'test_config_to_summary_checkpoint_lifecycle')

def affected_groups(paths: list[str]) -> set[str]:
    groups: set[str] = set()
    for path in paths:
        p = PurePosixPath(path)
        if p.suffix == '.md' and (len(p.parts) == 1 or p.parts[0] in {'docs', 'analysis'}):
            continue
        name = p.name
        if path.startswith(('scripts/', '.github/workflows/')) or name in {'check_profiles.py', 'test_check_profiles.py', 'classify_ci_changes.py', 'test_ci_routing.py'}:
            groups |= GROUPS
        elif 'cartography' in name:
            groups.add('cartography')
        elif 'generator' in name or 'adversarial' in name or name == 'test_structure.py':
            groups |= {'generators', 'artifacts', 'cartography'}
        elif 'dashboard' in path:
            groups.add('dashboard')
        elif 'cli' in name or name == 'run_project.py':
            groups.add('cli')
        elif path.startswith('tests/test_'):
            # Related test changes must not leave their extended cases unselected.
            if name in {'test_fault_injection.py', 'test_compare_matrix_outputs.py', 'test_output_validation.py'}:
                groups.add('artifacts')
            elif name in {'test_records.py', 'test_contracts_compatibility.py', 'test_reproducibility.py'}:
                groups |= GROUPS
            else:
                groups |= GROUPS  # Unknown dependency: conservative single-environment fallback.
        elif path.startswith('analysis/') and name in ANALYSIS_OWNERS:
            continue  # All registered research verification always runs.
        else:
            groups |= GROUPS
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
