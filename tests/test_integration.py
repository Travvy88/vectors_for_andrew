# region MODULE_CONTRACT [DOMAIN(7): Testing, QA; CONCEPT(8): IntegrationTesting, FacadeVerification, AutoDispatch; TECH(8): pytest, caplog, random_seed]
## @modulecontract
## @purpose Integration test suite for the vector_addition_chain facade — verifies auto-dispatch routing, explicit method selection, cross-solver result comparison, import correctness, and error handling. All tests emit IMP:7-10 LDD log trajectories to console for QA agent analysis.
## @scope Integration tests for solve() facade dispatch, cross-solver comparison, method validation, and import verification.
## @input None (self-contained test fixtures).
## @output pytest results with console-printed LDD trajectories.
## @links [USES_API(8): vector_addition_chain.solve] [USES_API(8): vector_addition_chain.solve_exact] [USES_API(8): vector_addition_chain.solve_greedy] [USES_API(8): vector_addition_chain.solve_beam] [USES_API(8): vector_addition_chain.common.check_solution_valid]
## @links_to_spec AC_CORRECTNESS, AC_LDD_TELEMETRY
## @invariants
## - Every test function prints IMP:7-10 logs to console via caplog.
## - Auto-dispatch tests verify the selected method via log inspection.
## - Random tests use fixed seeds for reproducibility.
## @rationale
## Q: Why test both auto and explicit dispatch?
## A: Auto-dispatch is the primary usage path and must correctly route based on instance size. Explicit method selection is the fine-control path and must pass kwargs correctly. Both must be verified.
## @changes
## LAST_CHANGE: [v1.0.0 – Initial integration test suite for facade dispatch and cross-solver comparison]
## @modulemap
## FUNC 7[Auto-dispatch small instance test] => test_auto_dispatch_small
## FUNC 7[Auto-dispatch medium instance test] => test_auto_dispatch_medium
## FUNC 7[Explicit method selection test] => test_method_explicit
## FUNC 5[Unknown method error test] => test_unknown_method
## FUNC 8[Full pipeline cross-solver comparison] => test_full_pipeline
## FUNC 4[Import correctness test] => test_imports
## @usecases
## - [test_auto_dispatch_small]: QA → SubmitSmallInstance → VerifyExactUsed
## - [test_full_pipeline]: QA → CompareAllSolvers → VerifyAllValid
def _module_contract():
    pass
# endregion MODULE_CONTRACT
# GREP_SUMMARY: integration test, facade, auto dispatch, explicit method, cross solver, import, pytest, caplog, LDD telemetry, vector addition chain
# STRUCTURE: ⚡ test_cases→┌caplog fixture┐→◇ call solve(method=.../auto)→⊕ assert routing/correctness→◇ print IMP:7-10→⎋ pass/fail

import pytest
import time
import random

import vector_addition_chain
from vector_addition_chain import solve, solve_exact, solve_greedy, solve_beam
from vector_addition_chain.common import (
    is_target_covered,
    check_solution_valid,
)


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


# region FUNC_test_auto_dispatch_small [DOMAIN(7): Testing; CONCEPT(8): AutoDispatch, ExactRouting; TECH(8): pytest, caplog]
## @purpose Verify that auto-dispatch routes small instances (d=3, n=2) to the exact solver and returns an optimal result.
## @uses solve, check_solution_valid, caplog, random
## @complexity 7
def test_auto_dispatch_small(caplog):
    caplog.set_level("INFO")
    random.seed(111)

    d = 3
    n = 2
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

    solution_steps, step_count = solve(targets, method='auto', max_time_seconds=30)

    _print_imp_logs(caplog)

    assert step_count >= 0, f"Invalid step count: {step_count}"
    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"

    auto_route_logged = False
    for record in caplog.records:
        if "[AUTO_ROUTE]" in record.message and "exact" in record.message:
            auto_route_logged = True
            break
    assert auto_route_logged, "Auto-dispatch to exact solver was not logged"
# endregion FUNC_test_auto_dispatch_small


# region FUNC_test_auto_dispatch_medium [DOMAIN(7): Testing; CONCEPT(8): AutoDispatch, GreedyRouting; TECH(8): pytest, caplog]
## @purpose Verify that auto-dispatch routes medium instances (d=10, n=5) to the greedy solver and returns a valid result.
## @uses solve, check_solution_valid, caplog, random
## @complexity 7
def test_auto_dispatch_medium(caplog):
    caplog.set_level("INFO")
    random.seed(222)

    d = 10
    n = 5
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

    solution_steps, step_count = solve(targets, method='auto', max_time_seconds=30)

    _print_imp_logs(caplog)

    assert step_count >= 0, f"Invalid step count: {step_count}"
    basis_pool = _make_basis(d)
    assert check_solution_valid(basis_pool, targets, solution_steps), "Solution failed verification"

    auto_route_logged = False
    for record in caplog.records:
        if "[AUTO_ROUTE]" in record.message and "greedy" in record.message:
            auto_route_logged = True
            break
    assert auto_route_logged, "Auto-dispatch to greedy solver was not logged"
# endregion FUNC_test_auto_dispatch_medium


# region FUNC_test_method_explicit [DOMAIN(7): Testing; CONCEPT(8): ExplicitMethodSelection; TECH(8): pytest, caplog, random_seed]
## @purpose Verify that calling solve() with explicit method='exact', 'greedy', and 'beam' on a known instance produces valid results from the correct solver.
## @uses solve, solve_exact, solve_greedy, solve_beam, check_solution_valid, caplog, random
## @complexity 7
def test_method_explicit(caplog):
    caplog.set_level("INFO")
    random.seed(333)

    d = 3
    n = 2
    targets = [(1, 1, 0), (0, 1, 1)]

    basis_pool = _make_basis(d)

    exact_steps, exact_count = solve(targets, method='exact', max_time_seconds=30)
    assert check_solution_valid(basis_pool, targets, exact_steps), "Exact solution invalid"
    assert exact_count >= 0

    greedy_steps, greedy_count = solve(targets, method='greedy', max_time_seconds=30)
    assert check_solution_valid(basis_pool, targets, greedy_steps), "Greedy solution invalid"
    assert greedy_count >= exact_count, f"Greedy should not beat exact: greedy={greedy_count} exact={exact_count}"

    beam_steps, beam_count = solve(targets, method='beam', beam_width=10, max_time_seconds=30)
    assert check_solution_valid(basis_pool, targets, beam_steps), "Beam solution invalid"
    assert beam_count >= exact_count, f"Beam should not beat exact: beam={beam_count} exact={exact_count}"

    print(f"\n  Explicit methods: exact={exact_count} greedy={greedy_count} beam={beam_count}")

    _print_imp_logs(caplog)
# endregion FUNC_test_method_explicit


# region FUNC_test_unknown_method [DOMAIN(5): Testing; CONCEPT(5): ErrorHandling; TECH(6): pytest]
## @purpose Verify that solve() raises ValueError when given an invalid method name.
## @uses solve
## @complexity 5
def test_unknown_method():
    targets = [(1, 1)]

    with pytest.raises(ValueError) as exc_info:
        solve(targets, method='invalid_method')

    assert "Unknown method" in str(exc_info.value), f"Expected 'Unknown method' in error, got: {exc_info.value}"
    assert "invalid_method" in str(exc_info.value), f"Expected method name in error, got: {exc_info.value}"
# endregion FUNC_test_unknown_method


# region FUNC_test_full_pipeline [DOMAIN(8): Testing; CONCEPT(9): CrossSolverComparison, FullPipeline; TECH(8): pytest, caplog, random_seed]
## @purpose Generate a random small instance, solve with all three methods (exact, greedy, beam), verify all results are valid, and compare step counts to ensure exact is optimal and heuristics are reasonable.
## @uses solve_exact, solve_greedy, solve_beam, check_solution_valid, caplog, random
## @complexity 8
def test_full_pipeline(caplog):
    caplog.set_level("INFO")
    random.seed(444)

    d = 4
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

    basis_pool = _make_basis(d)

    t0 = time.time()
    exact_steps, exact_count = solve_exact(targets, max_time_seconds=30)
    exact_time = time.time() - t0
    assert check_solution_valid(basis_pool, targets, exact_steps), "Exact solution failed verification"

    t1 = time.time()
    greedy_steps, greedy_count = solve_greedy(targets, max_time_seconds=30)
    greedy_time = time.time() - t1
    assert check_solution_valid(basis_pool, targets, greedy_steps), "Greedy solution failed verification"

    t2 = time.time()
    beam_steps, beam_count = solve_beam(targets, beam_width=10, max_time_seconds=30)
    beam_time = time.time() - t2
    assert check_solution_valid(basis_pool, targets, beam_steps), "Beam solution failed verification"

    print(f"\n  Full pipeline d={d}, n={n}:")
    print(f"    exact:  steps={exact_count}  time={exact_time:.4f}s (optimal)")
    print(f"    greedy: steps={greedy_count} time={greedy_time:.4f}s (gap={greedy_count - exact_count})")
    print(f"    beam:   steps={beam_count}   time={beam_time:.4f}s (gap={beam_count - exact_count})")
    print(f"    Targets: {targets}")

    assert greedy_count >= exact_count, f"Greedy {greedy_count} should not beat exact {exact_count}"
    assert beam_count >= exact_count, f"Beam {beam_count} should not beat exact {exact_count}"

    _print_imp_logs(caplog)
# endregion FUNC_test_full_pipeline


# region FUNC_test_imports [DOMAIN(4): Testing; CONCEPT(4): ImportVerification; TECH(5): PythonImport]
## @purpose Verify that all public names (solve, solve_exact, solve_greedy, solve_beam) are importable from the vector_addition_chain package and have the correct function signature.
## @uses vector_addition_chain
## @complexity 4
def test_imports():
    assert hasattr(vector_addition_chain, 'solve'), "solve not found in package"
    assert hasattr(vector_addition_chain, 'solve_exact'), "solve_exact not found in package"
    assert hasattr(vector_addition_chain, 'solve_greedy'), "solve_greedy not found in package"
    assert hasattr(vector_addition_chain, 'solve_beam'), "solve_beam not found in package"

    assert callable(vector_addition_chain.solve), "solve is not callable"
    assert callable(vector_addition_chain.solve_exact), "solve_exact is not callable"
    assert callable(vector_addition_chain.solve_greedy), "solve_greedy is not callable"
    assert callable(vector_addition_chain.solve_beam), "solve_beam is not callable"

    import vector_addition_chain as vac
    assert hasattr(vac, '__all__'), "Package missing __all__"
    for name in ['solve', 'solve_exact', 'solve_greedy', 'solve_beam']:
        assert name in vac.__all__, f"{name} not in __all__: {vac.__all__}"
# endregion FUNC_test_imports
