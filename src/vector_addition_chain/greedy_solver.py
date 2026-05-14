# region MODULE_CONTRACT [DOMAIN(9): CombinatorialOptimization, MinimumAdditionChain; CONCEPT(8): GreedySetCover, HeuristicScoring, RangePenalty; TECH(8): PythonSet, TupleOperations, TimeBoundSearch]
## @modulecontract
## @purpose Provide a greedy set-cover heuristic solver that iteratively picks the highest-scoring candidate vector to cover remaining targets. Uses range penalty and Hamming proximity to prevent magnitude explosion on random instances, delivering near-optimal results for medium-sized instances.
## @scope Greedy candidate scoring with direct-hit, one-step-ahead, and Hamming proximity metrics; range penalty to suppress degenerate vectors; post-optimization redundant-vector removal.
## @input target_vectors: list[tuple[int,...]], max_time_seconds: int
## @output (intermediate_vectors: list[tuple[int,...]], step_count: int)
## @links [USES_API(9): common.add_vectors] [USES_API(9): common.sub_vectors] [USES_API(9): common.negate_vector] [USES_API(9): common.generate_candidates] [USES_API(9): common.is_target_covered] [USES_API(9): common.check_solution_valid]
## @links_to_spec REQ-GREEDY-001, AC_GREEDY_GAP
## @invariants
## - solve_greedy ALWAYS returns a valid solution tuple (steps, count).
## - Pool ALWAYS contains all basis vectors at initialization.
## - compute_score penalizes |val| > 1 to suppress magnitude explosion.
## @rationale
## Q: Why range penalty with Hamming distance instead of subpattern_score?
## A: Explorer-B phase demonstrated that subpattern_score fails for d >= 8 because it cannot distinguish clean {-1,0,1} intermediate vectors from degenerate ones with entries like +/-4, +/-5. Hamming distance to nearest target + range penalty for |val| > 1 empirically prevents magnitude explosion while preserving the ability to identify useful candidates.
## Q: Why restrict_range=True with max_abs_val=2?
## A: Unrestricted candidate generation produces vectors with large entries that never help cover {-1,0,1} targets and cause combinatorial explosion. max_abs_val=2 preserves the ability to generate all useful intermediates while filtering out degenerate ones.
## @changes
## LAST_CHANGE: [v1.2.0 – Added precompute_desired_counter integration: O(|targets|*|pool|) scoring replaces O(|targets|*|pool|*|candidates|) per iteration]
## @modulemap
## FUNC 6[Scores candidate by direct hits + one-step + Hamming proximity + range penalty] => compute_score
## FUNC 8[Greedy set-cover solver with post-optimization] => solve_greedy
## @usecases
## - [solve_greedy]: User → SubmitMediumTargetSet → HeuristicSolution
def _module_contract():
    pass
# endregion MODULE_CONTRACT
# GREP_SUMMARY: greedy solver, set cover, heuristic, candidate scoring, Hamming distance, range penalty, magnitude explosion, post-optimization, redundant removal, vector addition chain
# STRUCTURE: ⚡ targets→init pool{basis}→○ loop while uncovered: ◇ generate_candidates(pool,restrict_range)→⊕ compute_score each→pick max→add to pool→mark covered→log IMP:8 → ⚡ post-optim: ○ rev steps: try remove, check coverage→keep if all covered → ⎋ (steps, len(steps))

import time
import logging

from vector_addition_chain.common import (
    add_vectors,
    sub_vectors,
    negate_vector,
    generate_candidates,
    is_target_covered,
    check_solution_valid,
    precompute_desired_counter,
)

logger = logging.getLogger(__name__)

DIRECT_HIT_WEIGHT = 1000
ONE_STEP_WEIGHT = 100
HAMMING_WEIGHT = 5
SUBPATTERN_WEIGHT = 3
RANGE_PENALTY_WEIGHT = 50


# region FUNC_compute_score [DOMAIN(7): CombinatorialOptimization; CONCEPT(8): HeuristicScoring, RangePenalty, HammingProximity; TECH(6): PythonSet, TupleIteration]
## @purpose Score a candidate vector by how well it helps cover remaining targets. Uses direct hits (exact match or negation), one-step-ahead potential, Hamming proximity to targets, and range penalty for entries outside {-1,0,1} to prevent magnitude explosion.
## @uses add_vectors, sub_vectors, negate_vector
## @io tuple[int,...], set[tuple[int,...]], set[tuple[int,...]], dict, dict -> float
## @complexity 6
def compute_score(candidate, pool, uncovered_targets, direct_counter=None, onestep_counter=None):
    score = 0.0
    neg_candidate = negate_vector(candidate)
    d = len(candidate)

    direct_hit_count = 0
    one_step_count = 0
    hamming_sum = 0

    if direct_counter is not None and onestep_counter is not None:
        direct_hit_count = direct_counter.get(candidate, 0)
        one_step_count = onestep_counter.get(candidate, 0)
        score += direct_hit_count * DIRECT_HIT_WEIGHT + one_step_count * ONE_STEP_WEIGHT

        for target in uncovered_targets:
            hamming_dist = 0
            subpattern = 0
            for j in range(d):
                if candidate[j] != target[j]:
                    hamming_dist += 1
                elif candidate[j] != 0 and candidate[j] == target[j]:
                    subpattern += 1
            if hamming_dist < d:
                score += (d - hamming_dist) * HAMMING_WEIGHT
            score += subpattern * SUBPATTERN_WEIGHT
    else:
        pool_snapshot = list(pool)

        for target in uncovered_targets:
            if target == candidate or target == neg_candidate:
                direct_hit_count += 1
                score += DIRECT_HIT_WEIGHT
                continue

            found_one_step = False
            for w in pool_snapshot:
                if (add_vectors(candidate, w) == target or
                    sub_vectors(candidate, w) == target or
                    add_vectors(neg_candidate, w) == target or
                    sub_vectors(neg_candidate, w) == target):
                    found_one_step = True
                    break
            if found_one_step:
                one_step_count += 1
                score += ONE_STEP_WEIGHT

            hamming_dist = 0
            for j in range(d):
                if candidate[j] != target[j]:
                    hamming_dist += 1
            if hamming_dist < d:
                score += (d - hamming_dist) * HAMMING_WEIGHT
                hamming_sum += (d - hamming_dist)

    range_penalty = 0
    for val in candidate:
        if abs(val) > 1:
            range_penalty += (abs(val) - 1) * RANGE_PENALTY_WEIGHT
    score -= range_penalty

    logger.debug(f"[IMP:7][compute_score][SCORING] candidate={candidate} direct_hits={direct_hit_count} one_step={one_step_count} hamming_sum={hamming_sum} range_penalty={range_penalty} total_score={score:.1f}")

    return score
# endregion FUNC_compute_score


# region FUNC_solve_greedy [DOMAIN(9): CombinatorialOptimization; CONCEPT(8): GreedySetCover, PostOptimization; TECH(8): PythonSet, TimeBoundLoop]
## @purpose Find a heuristic solution to the minimum vector addition-subtraction chain problem using greedy set-cover: at each iteration, generate all feasible candidate vectors, score each by how well it helps cover remaining targets, pick the best, and add it to the pool. Post-optimization removes redundant intermediate vectors.
## @uses add_vectors, sub_vectors, negate_vector, generate_candidates, is_target_covered, compute_score
## @io list[tuple[int,...]], int, bool -> tuple[list[tuple[int,...]], int]
## @complexity 8
def solve_greedy(target_vectors, max_time_seconds=60, shuffle_candidates=False):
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

    pool = set(basis_vectors)
    uncovered = set(target_vectors)

    for target in list(uncovered):
        if is_target_covered(pool, target):
            uncovered.remove(target)

    steps = []
    iteration = 0

    logger.info(f"[IMP:8][solve_greedy][INIT] d={d}, n={len(target_vectors)}, initial_pool_size={len(pool)}, uncovered={len(uncovered)}")

    while uncovered:
        iteration += 1

        if time.time() - start_time > max_time_seconds:
            elapsed = time.time() - start_time
            logger.critical(f"[IMP:9][solve_greedy][TIMEOUT] Timeout at iteration {iteration}. Pool size: {len(pool)}, uncovered: {len(uncovered)}, steps: {len(steps)}. Elapsed: {elapsed:.4f}s")
            return (steps, len(steps))

        best_candidate = None
        best_score = float('-inf')

        candidate_list = list(generate_candidates(pool, restrict_range=True, max_abs_val=2))
        if shuffle_candidates:
            import random as _random
            _random.shuffle(candidate_list)

        direct_counter, onestep_counter = precompute_desired_counter(pool, uncovered)

        candidate_count = 0
        for candidate in candidate_list:
            candidate_count += 1
            score = compute_score(candidate, pool, uncovered, direct_counter, onestep_counter)
            if score > best_score:
                best_score = score
                best_candidate = candidate

        if best_candidate is None:
            logger.critical(f"[IMP:10][solve_greedy][NO_CANDIDATES] No candidates generated at iteration {iteration}. Pool size: {len(pool)}, uncovered: {len(uncovered)}")
            raise RuntimeError(f"No candidates generated at iteration {iteration}. Pool size: {len(pool)}, uncovered: {len(uncovered)}.")

        pool.add(best_candidate)
        steps.append(best_candidate)

        for target in list(uncovered):
            if is_target_covered(pool, target):
                uncovered.remove(target)

        logger.info(f"[IMP:8][solve_greedy][ITERATION] iter={iteration} pool_size={len(pool)} uncovered={len(uncovered)} best_score={best_score:.1f} best_candidate={best_candidate} candidates_evaluated={candidate_count}")

    logger.info(f"[IMP:9][solve_greedy][COVERED] All targets covered. Steps before post-optimization: {len(steps)}. Elapsed: {time.time() - start_time:.4f}s")

    removed_count = 0
    for vec in reversed(steps):
        temp_pool = set(pool)
        temp_pool.discard(vec)

        remaining_steps = [s for s in steps if s != vec]
        basis_pool_set = set(basis_vectors)

        if check_solution_valid(basis_pool_set, target_vectors, remaining_steps):
            pool = temp_pool
            steps = remaining_steps
            removed_count += 1
            logger.info(f"[IMP:7][solve_greedy][REMOVED_REDUNDANT] Removed redundant vector {vec}. Pool size now: {len(pool)}")

    elapsed = time.time() - start_time
    logger.info(f"[IMP:9][solve_greedy][SOLVED] Solution found: steps={len(steps)}, removed_redundant={removed_count}, total_elapsed={elapsed:.4f}s")
    return (steps, len(steps))
# endregion FUNC_solve_greedy
