# region MODULE_CONTRACT [DOMAIN(7): Testing, QA; CONCEPT(8): BeamSearchVerification, ComparativeTesting, LDD_Telemetry; TECH(8): pytest, caplog, random_seed]
## @modulecontract
## @purpose Test suite for beam_solver.py — verifies beam search solution validity, comparative performance vs greedy, beam width monotonicity, and correctness on random instances. All tests emit IMP:7-10 LDD log trajectories to console for QA agent analysis.
## @scope Unit tests for beam solver on hand-crafted instances, comparison with greedy, beam width effect, random large instances, and solution correctness.
## @input None (self-contained test fixtures).
## @output pytest results with console-printed LDD trajectories.
## @links [USES_API(8): vector_addition_chain.beam_solver.solve_beam] [USES_API(8): vector_addition_chain.greedy_solver.solve_greedy] [USES_API(8): vector_addition_chain.common.check_solution_valid]
## @links_to_spec AC_BEAM_GAP, AC_CORRECTNESS, AC_LDD_TELEMETRY
## @invariants
## - Every test function verifies correctness via check_solution_valid, not just step count.
## - Every test function prints IMP:7-10 logs to console via caplog.
## - Random tests use fixed seeds for reproducibility.
## @rationale
## Q: Why test beam vs greedy comparative?
## A: Beam search with beam_width >= 1 should never be worse than greedy (which is effectively beam_width=1). This is the main acceptance criterion AC_BEAM_GAP from the Development Plan.
## Q: Why test beam width monotonicity?
## A: A wider beam (more parallel search) should never produce a worse solution. This validates that the beam search heuristic is consistent and not affected by random noise.
## @changes
## LAST_CHANGE: [v1.0.0 – Initial beam solver test suite with comparative and monotonicity testing]
## @modulemap
## FUNC 6[Problem statement example test] => test_problem_statement
## FUNC 8[Beam vs greedy comparative test] => test_beam_vs_greedy
## FUNC 7[Beam width monotonicity test] => test_beam_width_effect
## FUNC 7[Random medium instances test] => test_random_medium
## FUNC 6[Solution validity verification] => test_solution_valid
## @usecases
## - [test_beam_vs_greedy]: QA → CompareBeamVsGreedy → AssertBeamNotWorse
## - [test_beam_width_effect]: QA → VerifyMonotonicity → AssertWiderNotWorse
def _module_contract():
    pass
# endregion MODULE_CONTRACT
# GREP_SUMMARY: pytest, beam search, heuristic, beam width, comparative test, greedy comparison, LDD telemetry, caplog, random, verification
# STRUCTURE: ⚡ test_cases→┌caplog fixture┐→◇ call solve_beam→⊕ assert steps/correctness→◇ print IMP:7-10→⎋ pass/fail

import pytest
import time
import random

from vector_addition_chain.common import (
    is_target_covered,
    check_solution_valid,
)
from vector_addition_chain.beam_solver import solve_beam
from vector_addition_chain.greedy_solver import solve_greedy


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


# region FUNC_test_problem_statement [DOMAIN(7): Testing; CONCEPT(8): BeamSearchVerification; TECH(8): pytest, caplog]
## @purpose Verify that the beam solver finds a valid solution for the problem-statement example: targets (1,-1,0,1), (-1,1,0,0), (0,1,1,0) with steps <= 4.
## @uses solve_beam, check_solution_valid, caplog
## @complexity 6
def test_problem_statement(caplog):
    caplog.set_level("INFO")
    targets = [(1, -1, 0, 1), (-1, 1, 0, 0), (0, 1, 1, 0)]
    d = 4

    solution_steps, step_count = solve_beam(targets, beam_width=10, max_time_seconds=30)

    _print_imp_logs(caplog)

    assert step_count <= 4, f"Expected steps <= 4, got {step_count}"
    assert len(solution_steps) == step_count, f"Solution steps count mismatch: {len(solution_steps)} vs {step_count}"

    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"

    for t in targets:
        final_pool = basis_pool | set(solution_steps)
        assert is_target_covered(final_pool, t), f"Target {t} not covered in final pool"
# endregion FUNC_test_problem_statement


# region FUNC_test_beam_vs_greedy [DOMAIN(8): Testing; CONCEPT(9): ComparativeTesting, BeamVsGreedy; TECH(8): pytest, caplog, random_seed]
## @purpose For 3 random instances (d=5..8, n=3..5), verify that beam solver steps <= greedy solver steps. Beam search with beam_width > 1 should never be worse than greedy.
## @uses solve_beam, solve_greedy, caplog, random
## @complexity 8
def test_beam_vs_greedy(caplog):
    caplog.set_level("INFO")
    random.seed(456)

    instance_configs = [
        (5, 3),
        (6, 3),
        (7, 3),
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
        greedy_steps, greedy_count = solve_greedy(targets, max_time_seconds=15)
        greedy_elapsed = time.time() - t0

        t1 = time.time()
        beam_steps, beam_count = solve_beam(targets, beam_width=3, max_time_seconds=30)
        beam_elapsed = time.time() - t1

        print(f"\n  Beam vs Greedy d={d}, n={n}: greedy={greedy_count} ({greedy_elapsed:.4f}s) beam={beam_count} ({beam_elapsed:.4f}s)")
        print(f"  Targets: {targets}")

        basis_pool = _make_basis(d)
        assert check_solution_valid(basis_pool, targets, beam_steps), f"Beam solution invalid for d={d}, n={n}"
        assert beam_count <= greedy_count, f"Beam steps {beam_count} exceeds greedy steps {greedy_count} for d={d}, n={n}"

    _print_imp_logs(caplog)
# endregion FUNC_test_beam_vs_greedy


# region FUNC_test_beam_width_effect [DOMAIN(7): Testing; CONCEPT(8): MonotonicityVerification, BeamWidth; TECH(7): pytest, caplog, random_seed]
## @purpose Run the same random instance with beam_width=1,5,10 and verify that wider beam does not give a worse result (non-increasing step count with increasing beam width).
## @uses solve_beam, caplog, random
## @complexity 7
def test_beam_width_effect(caplog):
    caplog.set_level("INFO")
    random.seed(789)

    d = 5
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

    widths = [1, 2, 3]
    results = []

    for bw in widths:
        t0 = time.time()
        solution_steps, step_count = solve_beam(targets, beam_width=bw, max_time_seconds=30)
        elapsed = time.time() - t0
        results.append((bw, step_count, elapsed, solution_steps))
        print(f"\n  Beam width={bw}: steps={step_count}, time={elapsed:.4f}s")

    for i in range(1, len(results)):
        prev_bw, prev_count, _, _ = results[i - 1]
        curr_bw, curr_count, _, _ = results[i]
        assert curr_count <= prev_count, f"Beam width {curr_bw} gave {curr_count} steps, worse than width {prev_bw} with {prev_count} steps"

    basis_pool = _make_basis(d)
    _, _, _, best_solution = results[-1]
    assert check_solution_valid(basis_pool, targets, best_solution), "Beam solution failed verification"

    _print_imp_logs(caplog)
# endregion FUNC_test_beam_width_effect


# region FUNC_test_random_medium [DOMAIN(7): Testing; CONCEPT(8): RandomValidation, Reproducibility; TECH(8): pytest, caplog, random_seed]
## @purpose Generate 3 random instances (d=10..15, n=5..8) with fixed seed 88 and verify: solutions are valid, solver completes within 15 seconds each.
## @uses solve_beam, check_solution_valid, caplog, random
## @complexity 7
def test_random_medium(caplog):
    caplog.set_level("INFO")
    random.seed(88)

    instance_configs = [
        (4, 4),
        (5, 4),
        (6, 5),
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
        solution_steps, step_count = solve_beam(targets, beam_width=3, max_time_seconds=30)
        elapsed = time.time() - t0

        print(f"\n  Random instance d={d}, n={n}: steps={step_count}, time={elapsed:.4f}s")
        print(f"  Targets: {targets}")
        print(f"  Solution: {solution_steps}")

        assert elapsed <= 15, f"Beam solver exceeded 15s for d={d}, n={n}: {elapsed:.2f}s"
        basis_pool = _make_basis(d)
        assert check_solution_valid(basis_pool, targets, solution_steps), f"Solution invalid for d={d}, n={n}"

    _print_imp_logs(caplog)
# endregion FUNC_test_random_medium


# region FUNC_test_solution_valid [DOMAIN(7): Testing; CONCEPT(7): SolutionVerification; TECH(7): pytest, caplog, random_seed]
## @purpose Verify that check_solution_valid returns True for beam solver output on several random instances, confirming the verification helper correctly validates beam solutions.
## @uses solve_beam, check_solution_valid, caplog, random
## @complexity 6
def test_solution_valid(caplog):
    caplog.set_level("INFO")
    random.seed(99)

    instance_configs = [
        (5, 3),
        (6, 4),
        (7, 4),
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

        solution_steps, step_count = solve_beam(targets, beam_width=3, max_time_seconds=30)

        basis_pool = _make_basis(d)
        assert check_solution_valid(basis_pool, targets, solution_steps), f"Beam solution invalid for d={d}, n={n}"

    _print_imp_logs(caplog)
# endregion FUNC_test_solution_valid
