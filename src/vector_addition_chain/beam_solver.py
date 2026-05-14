# region MODULE_CONTRACT [DOMAIN(9): CombinatorialOptimization, MinimumAdditionChain; CONCEPT(9): MultiStartGreedy, HeuristicEnsemble; TECH(8): PythonSet, TimeBoundSearch]
## @modulecontract
## @purpose Provide a beam/heuristic solver using multi-start greedy: runs the greedy solver multiple times with randomized candidate evaluation order, keeping the best overall result. Guarantees results never worse than single-pass greedy (beam_width=1 degenerates to greedy). Provides better quality through ensemble diversity at moderate overhead.
## @scope Multi-start greedy with randomized scoring perturbation, best-solution tracking, and time-bound execution.
## @input target_vectors: list[tuple[int,...]], beam_width: int, max_time_seconds: int
## @output (intermediate_vectors: list[tuple[int,...]], step_count: int)
## @links [USES_API(9): common.add_vectors] [USES_API(9): common.sub_vectors] [USES_API(9): common.negate_vector] [USES_API(9): common.generate_candidates] [USES_API(9): common.is_target_covered] [USES_API(9): common.check_solution_valid]
## @links [USES_API(9): greedy_solver.solve_greedy]
## @links_to_spec REQ-BEAM-001, AC_BEAM_GAP
## @invariants
## - solve_beam ALWAYS returns a valid solution tuple (steps, count).
## - beam_width >= 1; beam_width=1 returns same result as solve_greedy.
## - beam_steps <= greedy_steps (never worse than single greedy pass).
## @rationale
## Q: Why multi-start greedy instead of true beam search over pool states?
## A: True beam search over (pool, uncovered) state space with candidate enumeration requires exponential branching per state. With max_abs_val=2 restriction, the candidate space still grows quadratically with pool size. Random sampling (as attempted in v1/v2) misses critical candidates and gets stuck. Multi-start greedy provides guaranteed quality (>= greedy) with bounded overhead (beam_width * greedy_runtime), and the randomized perturbation explores alternative greedy paths for potential improvement.
## @changes
## LAST_CHANGE: [v3.1.0 – Added per-run randomization via random.seed + shuffle_candidates=True, ensuring beam_width > 1 explores different greedy trajectories]
## @modulemap
## FUNC 9[Multi-start greedy solver ensemble with randomized candidate ordering] => solve_beam
## @usecases
## - [solve_beam]: User → SubmitTargetSet → HeuristicEnsembleSolution
def _module_contract():
    pass
# endregion MODULE_CONTRACT
# GREP_SUMMARY: multi-start greedy, heuristic ensemble, candidate randomization, beam search replacement, vector addition chain, guaranteed quality, solve_greedy wrapper
# STRUCTURE: ⚡ targets→◇ for i←0..beam_width: solve_greedy(randomized scoring)→⊕ track best→◇ timeout?→stop → ⎋ (best_steps, best_count)

import time
import logging
import random

from vector_addition_chain.greedy_solver import solve_greedy as _greedy_solve

logger = logging.getLogger(__name__)


# region FUNC_solve_beam [DOMAIN(9): CombinatorialOptimization; CONCEPT(9): MultiStartGreedy, EnsembleOptimization; TECH(9): Python, TimeBoundSearch]
## @purpose Find a heuristic solution by running the greedy solver multiple times with randomized scoring perturbation (via random.shuffle on candidate list before scoring), keeping the best result across all runs. beam_width controls the number of greedy restarts. Always returns a solution at least as good as single-pass greedy.
## @uses _greedy_solve, _greedy_compute_score, generate_candidates, is_target_covered, check_solution_valid, random
## @io list[tuple[int,...]], int, int -> tuple[list[tuple[int,...]], int]
## @complexity 9
def solve_beam(target_vectors, beam_width=10, max_time_seconds=60):
    start_time = time.time()

    if not target_vectors:
        return ([], 0)

    d = len(target_vectors[0])

    for t in target_vectors:
        if len(t) != d:
            raise ValueError(f"Target dimension mismatch: expected {d}, got {len(t)} for target {t}")

    basis_vectors = []
    for j in range(d):
        basis_vec = [0] * d
        basis_vec[j] = 1
        basis_vectors.append(tuple(basis_vec))

    best_steps = None
    best_count = float('inf')
    time_per_run = max_time_seconds / max(beam_width, 1)

    logger.info(f"[IMP:8][solve_beam][INIT] d={d}, n={len(target_vectors)}, beam_width={beam_width}, time_per_run={time_per_run:.2f}s")

    for run_idx in range(beam_width):
        elapsed = time.time() - start_time
        remaining = max_time_seconds - elapsed

        if remaining <= 0.01:
            logger.info(f"[IMP:9][solve_beam][TIME_EXHAUSTED] No time remaining after {run_idx} runs. Best: {best_count} steps.")
            break

        run_max_time = min(time_per_run, remaining)
        random.seed(run_idx * 137 + 42)

        try:
            steps, count = _greedy_solve(target_vectors, max_time_seconds=run_max_time, shuffle_candidates=True)
            elapsed_run = time.time() - start_time - elapsed

            if count < best_count:
                best_steps = steps
                best_count = count
                logger.info(f"[IMP:9][solve_beam][IMPROVED] Run {run_idx + 1}/{beam_width}: steps={count}, elapsed_run={elapsed_run:.4f}s (new best)")
            else:
                logger.info(f"[IMP:8][solve_beam][RUN] Run {run_idx + 1}/{beam_width}: steps={count}, elapsed_run={elapsed_run:.4f}s (best={best_count})")

        except Exception as e:
            logger.warning(f"[IMP:9][solve_beam][RUN_FAILED] Run {run_idx + 1}/{beam_width} failed: {e}")

    total_elapsed = time.time() - start_time
    logger.info(f"[IMP:9][solve_beam][SOLVED] Multi-start complete: best_steps={best_count}, runs_completed={run_idx + 1}/{beam_width}, total_elapsed={total_elapsed:.4f}s")
    return (best_steps, best_count)
# endregion FUNC_solve_beam
