# test_guide.md — QA Agent Verification Guide for Vector Addition Chain Solvers

## Purpose

This document provides a semantic bridge for an independent QA agent (loaded with `mode-qa` skill) to verify the three-level solver system: Exact IDA*, Greedy Set-Cover, and Beam Search.

## Required Input Data

No external input data files are required. All test instances are self-contained:

- Hand-crafted tests: hardcoded targets from problem statement and small cases
- `test_random_small_instances` (exact): generated with `random.seed(42)`
- `test_random_medium` (greedy): generated with `random.seed(42)`, `random.seed(123)`, `random.seed(77)`
- `test_random_medium` (beam): generated with `random.seed(88)`
- `test_beam_vs_greedy`: generated with `random.seed(456)`
- `test_beam_width_effect`: generated with `random.seed(789)`
- Integration tests: various seeds (111, 222, 333, 444)

## Modules Under Test

| File | Description |
|---|---|
| `src/vector_addition_chain/common.py` | Vector arithmetic, candidate generation, lower bound heuristic, coverage checks, solution verification |
| `src/vector_addition_chain/exact_solver.py` | IDA* solver with iterative deepening, transposition table, timeout handling |
| `src/vector_addition_chain/greedy_solver.py` | Greedy set-cover heuristic with Hamming proximity + range penalty scoring |
| `src/vector_addition_chain/beam_solver.py` | Multi-start greedy ensemble — runs solve_greedy with randomized candidate ordering, keeps best result |
| `src/vector_addition_chain/__init__.py` | Public API facade with auto-dispatch by instance size |
| `tests/test_exact.py` | Exact solver tests with LDD telemetry |
| `tests/test_greedy.py` | Greedy solver tests with optimality gap comparison |
| `tests/test_beam.py` | Beam solver tests with comparative and monotonicity checks |
| `tests/test_integration.py` | Integration tests for facade dispatch and cross-solver comparison |
| `tests/conftest.py` | Anti-loop protocol with .test_counter.json |

## How to Run Tests

```bash
# All tests
PYTHONPATH=src python -m pytest tests/ -s -v

# Exact solver only
PYTHONPATH=src python -m pytest tests/test_exact.py -s -v

# Greedy solver only
PYTHONPATH=src python -m pytest tests/test_greedy.py -s -v

# Beam solver only
PYTHONPATH=src python -m pytest tests/test_beam.py -s -v

# Integration tests only
PYTHONPATH=src python -m pytest tests/test_integration.py -s -v
```

## Expected [IMP:9-10] Log Markers

### Exact Solver (test_exact.py)

| Log marker | Expected in | Meaning |
|---|---|---|
| `[IMP:9][solve_exact][SOLVED]` | All non-timeout tests | Solver found optimal solution |
| `[IMP:9][check_solution_valid][VALID]` | All correctness tests | Solution passed verification |
| `[IMP:10][check_solution_valid][INVALID_STEP]` | test_verification_helper | Invalid intermediate step correctly rejected |
| `[IMP:10][check_solution_valid][UNCOVERED_TARGET]` | test_verification_helper | Uncovered target correctly rejected |
| `[IMP:10][solve_exact][TIMEOUT]` | test_timeout | Timeout correctly raised |

### Greedy Solver (test_greedy.py)

| Log marker | Expected in | Meaning |
|---|---|---|
| `[IMP:9][solve_greedy][COVERED]` | All tests | All targets covered by greedy loop |
| `[IMP:9][solve_greedy][SOLVED]` | All tests | Final solution with post-optimization complete |
| `[IMP:8][solve_greedy][ITERATION]` | All tests | Per-iteration progress logging |
| `[IMP:7][solve_greedy][REMOVED_REDUNDANT]` | Some tests (when post-opt removes vectors) | Redundant vector removed in post-optimization |
| `[IMP:9][solve_greedy][TIMEOUT]` | Timeout scenarios | Greedy solver hit time limit |

### Beam Solver (test_beam.py)

| Log marker | Expected in | Meaning |
|---|---|---|
| `[IMP:8][solve_beam][INIT]` | All tests | Beam (multi-start greedy) initialization |
| `[IMP:8][solve_beam][RUN]` | All tests | Per-run progress logging |
| `[IMP:9][solve_beam][SOLVED]` | All tests | Multi-start complete, best score reported |
| `[IMP:9][solve_beam][IMPROVED]` | Some tests | New best solution found in a run |
| `[IMP:9][solve_beam][TIME_EXHAUSTED]` | Timeout scenarios | No time remaining for further runs |

### Integration Tests (test_integration.py)

| Log marker | Expected in | Meaning |
|---|---|---|
| `[IMP:8][solve][AUTO_ROUTE]` | test_auto_dispatch_small, test_auto_dispatch_medium | Auto-dispatch routing logged |
| `[IMP:8][solve][EXPLICIT_ROUTE]` | test_method_explicit | Explicit method routing logged |
| `[IMP:9][check_solution_valid][VALID]` | Most tests | Solution verified by cross-check |

### Anti-Loop Protocol (conftest.py)

| Log marker | Expected in | Meaning |
|---|---|---|
| `[IMP:9][conftest][SESSION_START]` | All runs | Session counter read |
| `[IMP:9][conftest][SESSION_FINISH]` | All runs | Session counter updated (0 on pass, +1 on fail) |

## Expected Test Results

### test_exact.py

| Test | Expected steps | Notes |
|---|---|---|
| test_problem_statement_example | 3 | d=4, n=3 |
| test_simple_sum | 1 | (1,1) = e0+e1 |
| test_simple_diff | 1 | (1,-1) = e0-e1 |
| test_pair_of_targets | 2 | d=2, n=2 |
| test_three_targets_3d | 3 | d=3, n=3 |
| test_random_small_instances | varies | All < 15s per instance |
| test_optimality_guarantee | 1 | Confirms no solution at depth 0 |
| test_timeout | N/A | Confirms TimeoutError raised |
| test_verification_helper | N/A | Confirms check_solution_valid correctness |

### test_greedy.py

| Test | Expected steps | Notes |
|---|---|---|
| test_problem_statement | <= 4 | d=4, n=3 |
| test_simple_sum_2d | 1 | Optimal for (1,1) |
| test_simple_diff_2d | 1 | Optimal for (1,-1) |
| test_pair_2d | 2 | Optimal for 2 targets |
| test_triple_3d | <= 4 | d=3, n=3 |
| test_random_medium | varies | 5 instances, all < 10s |
| test_optimality_gap | varies | greedy_steps <= 2*exact_steps + 1 |
| test_solution_valid | N/A | All solutions pass check_solution_valid |

### test_beam.py

| Test | Expected steps | Notes |
|---|---|---|
| test_problem_statement | <= 4 | d=4, n=3 |
| test_beam_vs_greedy | varies | beam_steps <= greedy_steps for all 3 instances |
| test_beam_width_effect | non-increasing | steps(width=1) >= steps(width=2) >= steps(width=3) |
| test_random_medium | varies | 3 instances (d=4..6, n=4..5), all < 15s |
| test_solution_valid | N/A | All solutions pass check_solution_valid |

### test_integration.py

| Test | Expected | Notes |
|---|---|---|
| test_auto_dispatch_small | Routes to exact, valid result | d=3, n=2 |
| test_auto_dispatch_medium | Routes to greedy, valid result | d=10, n=5 |
| test_method_explicit | All three methods return valid results | Known 3D instance |
| test_unknown_method | ValueError raised | Invalid method name |
| test_full_pipeline | All three solvers produce valid results | Random d=4, n=3 |
| test_imports | All public names importable and callable | Package integrity |

## Acceptance Criteria Mapping

- **AC_EXACT_OPTIMAL**: test_problem_statement_example, test_simple_sum, test_simple_diff, test_pair_of_targets, test_optimality_guarantee (test_exact.py)
- **AC_GREEDY_GAP**: test_optimality_gap (test_greedy.py) — greedy_steps <= 2 * exact_steps + 1
- **AC_BEAM_GAP**: test_beam_vs_greedy (test_beam.py) — beam_steps <= greedy_steps
- **AC_CORRECTNESS**: check_solution_valid on all non-timeout tests across all test files
- **AC_PERF_SMALL**: test_random_small_instances (test_exact.py) — all complete within 15s
- **AC_PERF_MEDIUM**: test_random_medium (test_greedy.py) — all complete within 10s
- **AC_PERF_LARGE**: test_random_medium (test_beam.py) — all complete within 15s
- **AC_LDD_TELEMETRY**: _print_imp_logs output in every test function across all test files
- **AC_ANTI_LOOP**: conftest.py reading/writing .test_counter.json on every session
- **AC_TEST_COVERAGE**: All three solvers + facade have corresponding test files

## SQL / Data Queries for Verification

No SQL queries required. The system is a pure in-memory algorithm. Post-condition verification via `check_solution_valid` covers:
1. Every intermediate vector is derivable from the pool at the time of its addition
2. All targets (or their negations) are present in the final pool
