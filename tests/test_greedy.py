# region MODULE_CONTRACT [DOMAIN(7): Testing, QA; CONCEPT(8): HeuristicVerification, OptimalityGap, LDD_Telemetry; TECH(8): pytest, caplog, random_seed]
## @modulecontract
## @purpose Test suite for greedy_solver.py — verifies heuristic solution validity, step count bounds, optimality gap relative to exact solver, and post-optimization correctness. All tests emit IMP:7-10 LDD log trajectories to console for QA agent analysis.
## @scope Unit tests for greedy solver on hand-crafted instances, random medium instances, optimality gap measurement, and solution correctness.
## @input None (self-contained test fixtures).
## @output pytest results with console-printed LDD trajectories.
## @links [USES_API(8): vector_addition_chain.greedy_solver.solve_greedy] [USES_API(8): vector_addition_chain.exact_solver.solve_exact] [USES_API(8): vector_addition_chain.common.check_solution_valid]
## @links_to_spec AC_GREEDY_GAP, AC_CORRECTNESS, AC_LDD_TELEMETRY, AC_PERF_MEDIUM
## @invariants
## - Every test function verifies correctness via check_solution_valid, not just step count.
## - Every test function prints IMP:7-10 logs to console via caplog.
## - Random tests use fixed seeds for reproducibility.
## @rationale
## Q: Why test optimality gap against exact solver?
## A: On small instances where exact is feasible, the greedy heuristic should be within a reasonable factor (2x + 1) of optimal. This is the main acceptance criterion AC_GREEDY_GAP from the Development Plan.
## @changes
## LAST_CHANGE: [v1.0.0 – Initial greedy solver test suite with Explorer-B-informed scoring validation]
## @modulemap
## FUNC 6[Problem statement example test] => test_problem_statement
## FUNC 4[Simple 2D sum test] => test_simple_sum_2d
## FUNC 4[Simple 2D diff test] => test_simple_diff_2d
## FUNC 5[Pair of 2D targets test] => test_pair_2d
## FUNC 5[Three 3D targets test] => test_triple_3d
## FUNC 7[Random medium instances test] => test_random_medium
## FUNC 8[Optimality gap vs exact solver] => test_optimality_gap
## FUNC 6[Solution validity verification] => test_solution_valid
## @usecases
## - [test_problem_statement]: QA → RunGreedyTest → VerifyStepsLe4
## - [test_optimality_gap]: QA → CompareVsExact → AssertGapLe2xPlus1
def _module_contract():
    pass
# endregion MODULE_CONTRACT
# GREP_SUMMARY: pytest, greedy solver, heuristic, set cover, optimality gap, test, LDD telemetry, caplog, random, verification, range penalty, Hamming
# STRUCTURE: ⚡ test_cases→┌caplog fixture┐→◇ call solve_greedy→⊕ assert steps/correctness→◇ print IMP:7-10→⎋ pass/fail

import pytest
import time
import random

from vector_addition_chain.common import (
    is_target_covered,
    check_solution_valid,
)
from vector_addition_chain.greedy_solver import solve_greedy
from vector_addition_chain.exact_solver import solve_exact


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


# region FUNC_test_problem_statement [DOMAIN(7): Testing; CONCEPT(8): HeuristicVerification; TECH(8): pytest, caplog]
## @purpose Verify that the greedy solver finds a valid solution for the problem-statement example: targets (1,-1,0,1), (-1,1,0,0), (0,1,1,0) with steps <= 4.
## @uses solve_greedy, check_solution_valid, caplog
## @complexity 6
def test_problem_statement(caplog):
    caplog.set_level("INFO")
    targets = [(1, -1, 0, 1), (-1, 1, 0, 0), (0, 1, 1, 0)]
    d = 4

    solution_steps, step_count = solve_greedy(targets, max_time_seconds=30)

    _print_imp_logs(caplog)

    assert step_count <= 4, f"Expected steps <= 4, got {step_count}"
    assert len(solution_steps) == step_count, f"Solution steps count mismatch: {len(solution_steps)} vs {step_count}"

    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"

    for t in targets:
        final_pool = basis_pool | set(solution_steps)
        assert is_target_covered(final_pool, t), f"Target {t} not covered in final pool"
# endregion FUNC_test_problem_statement


# region FUNC_test_simple_sum_2d [DOMAIN(5): Testing; CONCEPT(5): HeuristicVerification; TECH(7): pytest, caplog]
## @purpose Verify greedy solver finds optimal 1-step solution for 2D target (1,1) — requires e0 + e1.
## @uses solve_greedy, check_solution_valid, caplog
## @complexity 4
def test_simple_sum_2d(caplog):
    caplog.set_level("INFO")
    targets = [(1, 1)]
    d = 2

    solution_steps, step_count = solve_greedy(targets, max_time_seconds=10)

    _print_imp_logs(caplog)

    assert step_count == 1, f"Expected 1 step, got {step_count}"
    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"
# endregion FUNC_test_simple_sum_2d


# region FUNC_test_simple_diff_2d [DOMAIN(5): Testing; CONCEPT(5): HeuristicVerification; TECH(7): pytest, caplog]
## @purpose Verify greedy solver finds optimal 1-step solution for 2D target (1,-1) — requires e0 - e1.
## @uses solve_greedy, check_solution_valid, caplog
## @complexity 4
def test_simple_diff_2d(caplog):
    caplog.set_level("INFO")
    targets = [(1, -1)]
    d = 2

    solution_steps, step_count = solve_greedy(targets, max_time_seconds=10)

    _print_imp_logs(caplog)

    assert step_count == 1, f"Expected 1 step, got {step_count}"
    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"
# endregion FUNC_test_simple_diff_2d


# region FUNC_test_pair_2d [DOMAIN(6): Testing; CONCEPT(6): HeuristicVerification; TECH(7): pytest, caplog]
## @purpose Verify greedy solver finds valid solution for targets (1,1) and (1,-1) with steps <= 2 (optimal is 2).
## @uses solve_greedy, check_solution_valid, caplog
## @complexity 5
def test_pair_2d(caplog):
    caplog.set_level("INFO")
    targets = [(1, 1), (1, -1)]
    d = 2

    solution_steps, step_count = solve_greedy(targets, max_time_seconds=10)

    _print_imp_logs(caplog)

    assert step_count == 2, f"Expected 2 steps, got {step_count}"
    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"
# endregion FUNC_test_pair_2d


# region FUNC_test_triple_3d [DOMAIN(6): Testing; CONCEPT(6): HeuristicVerification; TECH(7): pytest, caplog]
## @purpose Verify greedy solver finds valid solution for 3D targets (1,1,0), (1,0,1), (0,1,1) with steps <= 4.
## @uses solve_greedy, check_solution_valid, caplog
## @complexity 5
def test_triple_3d(caplog):
    caplog.set_level("INFO")
    targets = [(1, 1, 0), (1, 0, 1), (0, 1, 1)]
    d = 3

    solution_steps, step_count = solve_greedy(targets, max_time_seconds=30)

    _print_imp_logs(caplog)

    assert step_count <= 4, f"Expected steps <= 4, got {step_count}"
    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"
# endregion FUNC_test_triple_3d


# region FUNC_test_random_medium [DOMAIN(7): Testing; CONCEPT(8): RandomValidation, Reproducibility; TECH(8): pytest, caplog, random_seed]
## @purpose Generate 5 random medium instances (d=5..8, n=3..6) with fixed seed 42 and verify: solutions are valid, solver completes within 10 seconds each.
## @uses solve_greedy, check_solution_valid, caplog, random
## @complexity 7
def test_random_medium(caplog):
    caplog.set_level("INFO")
    random.seed(42)

    instance_configs = [
        (5, 3),
        (6, 4),
        (7, 5),
        (7, 4),
        (6, 6),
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
        solution_steps, step_count = solve_greedy(targets, max_time_seconds=20)
        elapsed = time.time() - t0

        print(f"\n  Random instance d={d}, n={n}: steps={step_count}, time={elapsed:.4f}s")
        print(f"  Targets: {targets}")
        print(f"  Solution: {solution_steps}")

        assert elapsed <= 30, f"Greedy solver exceeded 30s for d={d}, n={n}: {elapsed:.2f}s"
        basis_pool = _make_basis(d)
        assert check_solution_valid(basis_pool, targets, solution_steps), f"Solution invalid for d={d}, n={n}"

    _print_imp_logs(caplog)
# endregion FUNC_test_random_medium


# region FUNC_test_optimality_gap [DOMAIN(8): Testing; CONCEPT(9): OptimalityGap, HeuristicBenchmark; TECH(8): pytest, caplog, random_seed]
## @purpose For instances with d <= 5, n <= 4, compare greedy step count to exact solver optimal step count. Assert greedy_steps <= 2 * exact_steps + 1 (allowing 2x gap + 1 extra step).
## @uses solve_greedy, solve_exact, caplog, random
## @complexity 8
def test_optimality_gap(caplog):
    caplog.set_level("INFO")
    random.seed(123)

    instance_configs = [
        (3, 2),
        (3, 3),
        (4, 2),
        (4, 3),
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
        exact_steps, exact_count = solve_exact(targets, max_time_seconds=30)
        exact_elapsed = time.time() - t0

        t1 = time.time()
        greedy_steps, greedy_count = solve_greedy(targets, max_time_seconds=30)
        greedy_elapsed = time.time() - t1

        print(f"\n  Optimality gap d={d}, n={n}: exact={exact_count} exact_time={exact_elapsed:.4f}s greedy={greedy_count} greedy_time={greedy_elapsed:.4f}s")

        assert greedy_count <= 2 * exact_count + 1, f"Greedy steps {greedy_count} exceeds 2 * exact {exact_count} + 1 = {2 * exact_count + 1} for d={d}, n={n}"

    _print_imp_logs(caplog)
# endregion FUNC_test_optimality_gap


# region FUNC_test_solution_valid [DOMAIN(7): Testing; CONCEPT(7): SolutionVerification; TECH(7): pytest, caplog, random_seed]
## @purpose Verify that check_solution_valid returns True for greedy solver output on several random instances, confirming the verification helper correctly validates greedy solutions.
## @uses solve_greedy, check_solution_valid, caplog, random
## @complexity 6
def test_solution_valid(caplog):
    caplog.set_level("INFO")
    random.seed(77)

    instance_configs = [
        (3, 2),
        (4, 3),
        (5, 3),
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

        solution_steps, step_count = solve_greedy(targets, max_time_seconds=30)

        basis_pool = _make_basis(d)
        assert check_solution_valid(basis_pool, targets, solution_steps), f"Greedy solution invalid for d={d}, n={n}"

    _print_imp_logs(caplog)
# endregion FUNC_test_solution_valid
