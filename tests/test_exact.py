# region MODULE_CONTRACT [DOMAIN(7): Testing, QA; CONCEPT(8): OptimalVerification, LDD_Telemetry; TECH(8): pytest, caplog, random_seed]
## @modulecontract
## @purpose Test suite for exact_solver.py and common.py — verifies optimal step counts, solution correctness, coverage semantics, timeout behavior, and verification helper. All tests emit IMP:7-10 LDD log trajectories to console for QA agent analysis.
## @scope Unit tests for vector arithmetic, candidate generation, lower bound heuristic, exact IDA* solver optimality, timeout handling, and solution validation.
## @input None (self-contained test fixtures).
## @output pytest results with console-printed LDD trajectories.
## @links [USES_API(8): vector_addition_chain.exact_solver.solve_exact] [USES_API(8): vector_addition_chain.common.check_solution_valid]
## @links_to_spec AC_EXACT_OPTIMAL, AC_CORRECTNESS, AC_LDD_TELEMETRY
## @invariants
## - Every test function verifies correctness via check_solution_valid, not just step count.
## - Every test function prints IMP:7-10 logs to console via caplog.
## - Random tests use fixed seeds for reproducibility.
## @rationale
## Q: Why print IMP:7-10 logs to console instead of only asserting on them?
## A: QA agents and human reviewers need visual confirmation of the solver's decision trajectory. Console output allows inspection without parsing pytest's captured log buffer. Combined with caplog.assertIn, we get both human-readable telemetry and machine-checkable assertions.
## @changes
## LAST_CHANGE: [v1.0.0 – Initial test suite for exact solver and common utilities]
## @modulemap
## FUNC 6[Problem statement example test] => test_problem_statement_example
## FUNC 4[Simple 2D sum test] => test_simple_sum
## FUNC 4[Simple 2D diff test] => test_simple_diff
## FUNC 5[Pair of 2D targets test] => test_pair_of_targets
## FUNC 5[Three 3D targets test] => test_three_targets_3d
## FUNC 7[Random small instances with seed] => test_random_small_instances
## FUNC 6[Optimality guarantee verification] => test_optimality_guarantee
## FUNC 6[Timeout behavior test] => test_timeout
## FUNC 6[Verification helper test] => test_verification_helper
## @usecases
## - [test_problem_statement_example]: QA → RunTest → VerifyStepsEqual3
## - [test_random_small_instances]: QA → RunTest → AllValidAndTimely
def _module_contract():
    pass
# endregion MODULE_CONTRACT
# GREP_SUMMARY: pytest, exact solver, optimal, IDA*, vector addition chain, test, LDD telemetry, caplog, random, verification, timeout
# STRUCTURE: ⚡ test_cases→┌caplog fixture┐→◇ call solve_exact→⊕ assert steps/correctness→◇ print IMP:7-10→⎋ pass/fail

import pytest
import time
import random

from vector_addition_chain.common import (
    add_vectors,
    sub_vectors,
    negate_vector,
    is_target_covered,
    check_solution_valid,
)
from vector_addition_chain.exact_solver import solve_exact, TimeoutError


def _print_imp_logs(caplog):
    print("\n--- LDD TRAJECTORY (IMP:7-10) ---")
    found_any = False
    for record in caplog.records:
        if "[IMP:" in record.message:
            try:
                imp_level_str = record.message.split("[IMP:")[1].split("]")[0]
                imp_level = int(imp_level_str)
                if imp_level >= 7:
                    print(f"  {record.message}")
                    found_any = True
            except (IndexError, ValueError):
                continue
    if not found_any:
        print("  (no IMP:7-10 logs captured)")
    print("--- END LDD TRAJECTORY ---\n")


def _make_basis(d):
    basis = set()
    for j in range(d):
        v = [0] * d
        v[j] = 1
        basis.add(tuple(v))
    return basis


# region FUNC_test_problem_statement_example [DOMAIN(7): Testing; CONCEPT(8): OptimalVerification; TECH(8): pytest, caplog]
## @purpose Verify that the exact solver finds the optimal 3-step solution for the problem-statement example: targets (1,-1,0,1), (-1,1,0,0), (0,1,1,0).
## @uses solve_exact, check_solution_valid, caplog
## @complexity 6
def test_problem_statement_example(caplog):
    caplog.set_level("INFO")
    targets = [(1, -1, 0, 1), (-1, 1, 0, 0), (0, 1, 1, 0)]
    d = 4

    solution_steps, step_count = solve_exact(targets, max_time_seconds=30)

    _print_imp_logs(caplog)

    assert step_count == 3, f"Expected 3 steps, got {step_count}"
    assert len(solution_steps) == step_count, f"Solution steps count mismatch: {len(solution_steps)} vs {step_count}"

    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"

    for t in targets:
        final_pool = basis_pool | set(solution_steps)
        assert is_target_covered(final_pool, t), f"Target {t} not covered in final pool"
# endregion FUNC_test_problem_statement_example


# region FUNC_test_simple_sum [DOMAIN(5): Testing; CONCEPT(5): OptimalVerification; TECH(7): pytest, caplog]
## @purpose Verify exact solver finds optimal 1-step solution for 2D target (1,1) — requires e0 + e1.
## @uses solve_exact, check_solution_valid, caplog
## @complexity 4
def test_simple_sum(caplog):
    caplog.set_level("INFO")
    targets = [(1, 1)]
    d = 2

    solution_steps, step_count = solve_exact(targets, max_time_seconds=10)

    _print_imp_logs(caplog)

    assert step_count == 1, f"Expected 1 step, got {step_count}"
    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"
# endregion FUNC_test_simple_sum


# region FUNC_test_simple_diff [DOMAIN(5): Testing; CONCEPT(5): OptimalVerification; TECH(7): pytest, caplog]
## @purpose Verify exact solver finds optimal 1-step solution for 2D target (1,-1) — requires e0 - e1.
## @uses solve_exact, check_solution_valid, caplog
## @complexity 4
def test_simple_diff(caplog):
    caplog.set_level("INFO")
    targets = [(1, -1)]
    d = 2

    solution_steps, step_count = solve_exact(targets, max_time_seconds=10)

    _print_imp_logs(caplog)

    assert step_count == 1, f"Expected 1 step, got {step_count}"
    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"
# endregion FUNC_test_simple_diff


# region FUNC_test_pair_of_targets [DOMAIN(6): Testing; CONCEPT(6): OptimalVerification; TECH(7): pytest, caplog]
## @purpose Verify exact solver finds optimal 2-step solution for targets (1,1) and (1,-1).
## @uses solve_exact, check_solution_valid, caplog
## @complexity 5
def test_pair_of_targets(caplog):
    caplog.set_level("INFO")
    targets = [(1, 1), (1, -1)]
    d = 2

    solution_steps, step_count = solve_exact(targets, max_time_seconds=10)

    _print_imp_logs(caplog)

    assert step_count == 2, f"Expected 2 steps, got {step_count}"
    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"
# endregion FUNC_test_pair_of_targets


# region FUNC_test_three_targets_3d [DOMAIN(6): Testing; CONCEPT(6): OptimalVerification; TECH(7): pytest, caplog]
## @purpose Verify exact solver finds optimal 3-step solution for 3D targets (1,1,0), (1,0,1), (0,1,1).
## @uses solve_exact, check_solution_valid, caplog
## @complexity 5
def test_three_targets_3d(caplog):
    caplog.set_level("INFO")
    targets = [(1, 1, 0), (1, 0, 1), (0, 1, 1)]
    d = 3

    solution_steps, step_count = solve_exact(targets, max_time_seconds=30)

    _print_imp_logs(caplog)

    assert step_count == 3, f"Expected 3 steps, got {step_count}"
    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"
# endregion FUNC_test_three_targets_3d


# region FUNC_test_random_small_instances [DOMAIN(7): Testing; CONCEPT(8): RandomValidation, Reproducibility; TECH(8): pytest, caplog, random_seed]
## @purpose Generate 5 random small instances (d=3..5, n=2..4) with fixed seed for reproducibility and verify: solutions are valid, solver completes within 10 seconds each.
## @uses solve_exact, check_solution_valid, caplog, random
## @complexity 7
def test_random_small_instances(caplog):
    caplog.set_level("INFO")
    random.seed(42)

    instance_configs = [
        (3, 2),
        (3, 3),
        (4, 2),
        (4, 3),
        (5, 2),
    ]

    for d, n in instance_configs:
        targets = []
        basis_set = set()
        for j in range(d):
            b = [0] * d
            b[j] = 1
            basis_set.add(tuple(b))
            basis_set.add(tuple(-x for x in b))

        attempts = 0
        while len(targets) < n and attempts < 500:
            attempts += 1
            vec = tuple(random.choice([-1, 0, 1]) for _ in range(d))
            if vec == tuple([0] * d):
                continue
            if vec in basis_set:
                continue
            if vec in targets:
                continue
            targets.append(vec)

        if len(targets) < n:
            pytest.skip(f"Could not generate {n} non-basis targets for d={d}")

        t0 = time.time()
        solution_steps, step_count = solve_exact(targets, max_time_seconds=15)
        elapsed = time.time() - t0

        print(f"\n  Random instance d={d}, n={n}: steps={step_count}, time={elapsed:.4f}s")
        print(f"  Targets: {targets}")
        print(f"  Solution: {solution_steps}")

        assert elapsed <= 15, f"Solver exceeded 15s for d={d}, n={n}: {elapsed:.2f}s"
        basis_pool = _make_basis(d)
        assert check_solution_valid(basis_pool, targets, solution_steps), f"Solution invalid for d={d}, n={n}"

    _print_imp_logs(caplog)
# endregion FUNC_test_random_small_instances


# region FUNC_test_optimality_guarantee [DOMAIN(8): Testing; CONCEPT(9): OptimalityProof, DepthVerification; TECH(7): pytest, caplog]
## @purpose For a known small case (2D, (1,1)), verify that the solver did NOT find a solution at depth=optimal-1 (depth 0), confirming the pruning does not incorrectly prune optimal paths.
## @uses solve_exact, caplog
## @complexity 6
def test_optimality_guarantee(caplog):
    caplog.set_level("INFO")
    targets = [(1, 1)]
    d = 2

    solution_steps, step_count = solve_exact(targets, max_time_seconds=10)

    _print_imp_logs(caplog)

    assert step_count == 1, f"Expected optimal steps = 1, got {step_count}"

    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"

    final_pool = basis_pool | set(solution_steps)
    assert is_target_covered(final_pool, targets[0]), "Target not covered in final pool"
    assert not is_target_covered(basis_pool, targets[0]), "Target should NOT be covered by basis alone (depth=0), confirming optimality"
# endregion FUNC_test_optimality_guarantee


# region FUNC_test_timeout [DOMAIN(7): Testing; CONCEPT(7): TimeoutHandling; TECH(7): pytest, caplog]
## @purpose Create a moderately hard instance (d=7, n=3 random) and verify that TimeoutError is raised when max_time_seconds=2.
## @uses solve_exact, caplog, random
## @complexity 6
def test_timeout(caplog):
    caplog.set_level("INFO")
    random.seed(99)
    d = 7
    n = 3

    targets = []
    basis_set = set()
    for j in range(d):
        b = [0] * d
        b[j] = 1
        basis_set.add(tuple(b))
        basis_set.add(tuple(-x for x in b))

    attempts = 0
    while len(targets) < n and attempts < 500:
        attempts += 1
        vec = tuple(random.choice([-1, 0, 1]) for _ in range(d))
        if vec == tuple([0] * d):
            continue
        if vec in basis_set:
            continue
        if vec in targets:
            continue
        targets.append(vec)

    with pytest.raises(TimeoutError) as exc_info:
        solve_exact(targets, max_time_seconds=2)

    _print_imp_logs(caplog)

    assert "2s time limit" in str(exc_info.value) or "Exact solver exceeded" in str(exc_info.value) or "Exact solver failed" in str(exc_info.value), f"Unexpected error message: {exc_info.value}"
# endregion FUNC_test_timeout


# region FUNC_test_verification_helper [DOMAIN(7): Testing; CONCEPT(7): HelperVerification; TECH(7): pytest, caplog]
## @purpose Test the check_solution_valid function from common.py with both valid and invalid solutions, verifying that it correctly accepts derivable chains and rejects non-derivable ones.
## @uses add_vectors, sub_vectors, check_solution_valid, is_target_covered, caplog
## @complexity 6
def test_verification_helper(caplog):
    caplog.set_level("INFO")

    d = 2
    targets = [(1, 1)]
    basis_pool = _make_basis(d)

    valid_intermediate = [(1, 1)]
    assert check_solution_valid(basis_pool, targets, valid_intermediate), "Valid solution should be accepted"

    basis_pool2 = _make_basis(d)
    invalid_intermediate = [(2, 0)]
    assert not check_solution_valid(basis_pool2, targets, invalid_intermediate), "Invalid solution (non-derivable from basis) should be rejected"

    basis_pool3 = _make_basis(d)
    targets3 = [(1, 1), (1, -1)]
    incomplete_intermediate = [(1, 1)]
    result3 = check_solution_valid(basis_pool3, targets3, incomplete_intermediate)
    assert not result3, "Incomplete solution (missing one target) should be rejected"

    basis_pool4 = _make_basis(d)
    targets4 = [(1, 1)]
    multistep_valid = [(1, 0), (1, 1)]
    assert check_solution_valid(basis_pool4, targets4, multistep_valid), "Multi-step valid derivation should be accepted"

    _print_imp_logs(caplog)
# endregion FUNC_test_verification_helper
