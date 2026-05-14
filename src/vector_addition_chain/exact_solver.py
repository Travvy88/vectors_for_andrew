# region MODULE_CONTRACT [DOMAIN(9): CombinatorialOptimization, MinimumAdditionChain; CONCEPT(9): IDAstar, IterativeDeepening, AdmissibleHeuristic; TECH(8): PythonSet, DFS, TranspositionTable, TimeBoundSearch]
## @modulecontract
## @purpose Provide an exact Iterative Deepening A* solver that finds the minimum number of vector addition/subtraction operations to generate all target vectors (or their inverses) from one-hot basis vectors. Guarantees optimality through admissible heuristics and iterative deepening.
## @scope Exact optimal search over (pool, covered_mask) state space with transposition-table pruning and candidate ordering by coverage impact.
## @input target_vectors: list[tuple[int,...]], max_time_seconds: int
## @output (intermediate_vectors: list[tuple[int,...]], step_count: int)
## @links [USES_API(9): common.add_vectors] [USES_API(9): common.sub_vectors] [USES_API(9): common.negate_vector] [USES_API(9): common.generate_candidates] [USES_API(9): common.compute_lower_bound] [USES_API(9): common.is_target_covered]
## @links_to_spec REQ‑EXACT‑001
## @invariants
## - solve_exact ALWAYS returns steps >= optimal minimal step count (never suboptimal).
## - solve_exact raises TimeoutError if no solution found within max_time_seconds.
## - Pool ALWAYS contains all basis vectors at initialization.
## @rationale
## Q: Why IDA* instead of pure BFS or bidirectional search?
## A: The state space branches factorially (~C(|pool|^2, 2) candidate pairs at each depth). IDA* with an admissible heuristic prunes vast subtrees that BFS would explore wastefully. The sign-mismatch bound was validated by Explorer phase to keep branching manageable for d <= 6, n <= 8 within 10 seconds.
## Q: Why restrict_range=True with max_abs_val=2?
## A: Explorer phase discovered that unrestricted candidate generation produces vectors with entries like |3|, |4|, etc. that never help cover {-1,0,1} targets and cause combinatorial explosion. Restricting to max absolute value 2 preserves optimality (any operation producing |val| > 2 is redundant for covering signed-unit vectors) while dramatically reducing branching factor.
## @changes
## LAST_CHANGE: [v1.0.0 – Initial creation of exact IDA* solver with transposition table and candidate ordering]
## @modulemap
## FUNC 3[Bitmask coverage computation] => _coverage_mask
## FUNC 8[DFS search node for IDA*] => _dfs
## FUNC 9[Entry point: iterative deepening search] => solve_exact
## @usecases
## - [solve_exact]: User → SubmitSmallTargetSet → ExactOptimalSolution
def _module_contract():
    pass
# endregion MODULE_CONTRACT
# GREP_SUMMARY: IDA*, iterative deepening, exact solver, optimal, vector addition chain, A*, admissible heuristic, transposition table, pruning, candidate ordering, coverage bitmask, depth-first search, timeout
# STRUCTURE: ⚡ targets→init_pool{one-hot}→○ depth←0..∞: ┌◇_dfs(pool,mask,depth,max_depth)┐ → lb=compute_lower_bound→prune if depth+lb>max_depth → ⊕ pool_snapshot→generate_candidates→sort by coverage→foreach recurse → found?⎋(steps,depth) : depth++ ┇ ✗ timeout?⎋ TimeoutError

import time
import logging

from vector_addition_chain.common import (
    add_vectors,
    sub_vectors,
    negate_vector,
    generate_candidates,
    compute_lower_bound,
    is_target_covered,
)

logger = logging.getLogger(__name__)


class TimeoutError(Exception):
    pass


# region FUNC__coverage_mask [DOMAIN(5): CombinatorialOptimization; CONCEPT(4): BitmaskEncoding; TECH(4): BitwiseOperations]
## @purpose Compute a bitmask encoding which target vectors are covered by a given vector (target covered if v == target or v == -target).
## @uses negate_vector
## @io tuple[int,...], list[tuple[int,...]] -> int
## @complexity 3
def _coverage_mask(v, targets):
    mask = 0
    neg_v = negate_vector(v)
    for i, t in enumerate(targets):
        if v == t or neg_v == t:
            mask |= (1 << i)
    return mask
# endregion FUNC__coverage_mask


# region FUNC_solve_exact [DOMAIN(9): CombinatorialOptimization; CONCEPT(9): IDAstar, OptimalSearch, GuaranteedMinimum; TECH(9): IterativeDeepening, TranspositionTable, CandidateHeuristicOrdering]
## @purpose Find the minimum number of vector addition/subtraction operations to generate all target vectors (or their inverses) from one-hot basis vectors. Uses Iterative Deepening A* with an admissible sign-mismatch lower bound and transposition-table pruning to guarantee optimality within time limits.
## @uses add_vectors, sub_vectors, negate_vector, generate_candidates, compute_lower_bound, is_target_covered, _coverage_mask
## @io list[tuple[int,...]], int -> tuple[list[tuple[int,...]], int]
## @complexity 9
## @raises TimeoutError if no solution found within max_time_seconds
def solve_exact(target_vectors, max_time_seconds=30):
    start_time = time.time()

    if not target_vectors:
        return ([], 0)

    d = len(target_vectors[0])
    n = len(target_vectors)

    for t in target_vectors:
        if len(t) != d:
            raise ValueError(f"Target dimension mismatch: expected {d}, got {len(t)} for target {t}")

    basis_vectors = []
    for j in range(d):
        basis_vec = [0] * d
        basis_vec[j] = 1
        basis_vectors.append(tuple(basis_vec))

    initial_pool = set(basis_vectors)

    initial_mask = 0
    for i, t in enumerate(target_vectors):
        if is_target_covered(initial_pool, t):
            initial_mask |= (1 << i)

    all_covered_mask = (1 << n) - 1

    if initial_mask == all_covered_mask:
        elapsed = time.time() - start_time
        logger.info(f"[IMP:9][solve_exact][TRIVIAL] All targets covered by basis vectors. Steps: 0, Time: {elapsed:.4f}s")
        return ([], 0)

    best_solution = None
    best_steps = float('inf')
    nodes_visited = 0

    def _dfs(pool, covered_mask, depth, max_depth, steps, transposition_table, start_time_ref, max_time_seconds_ref):
        nonlocal best_solution, best_steps, nodes_visited

        if time.time() - start_time_ref > max_time_seconds_ref:
            return False

        nodes_visited += 1

        if covered_mask == all_covered_mask:
            if depth < best_steps:
                best_steps = depth
                best_solution = list(steps)
            return True

        if depth >= max_depth:
            return False

        uncovered = [target_vectors[i] for i in range(n) if not (covered_mask & (1 << i))]
        lb = compute_lower_bound(pool, uncovered)
        if depth + lb > max_depth:
            logger.debug(f"[IMP:7][solve_exact][PRUNE] depth={depth} lb={lb} max_depth={max_depth} — pruning branch")
            return False

        pool_key = frozenset(pool)
        if pool_key in transposition_table:
            prev_depth = transposition_table[pool_key]
            if prev_depth <= depth:
                logger.debug(f"[IMP:7][solve_exact][TRANSPOSITION] Pool already visited at depth {prev_depth} <= {depth}, skipping")
                return False
        transposition_table[pool_key] = depth

        candidates = list(generate_candidates(pool, restrict_range=True, max_abs_val=2))

        if not candidates:
            return False

        candidate_coverage = []
        for candidate in candidates:
            new_pool = pool | {candidate}
            new_mask = covered_mask | _coverage_mask(candidate, target_vectors)
            new_covered_count = bin(new_mask & ~covered_mask).count("1")
            candidate_coverage.append((candidate, new_covered_count))

        candidate_coverage.sort(key=lambda x: -x[1])

        found_any = False
        for candidate, new_covered_count in candidate_coverage:
            new_mask = covered_mask | _coverage_mask(candidate, target_vectors)
            new_pool = pool | {candidate}
            steps.append(candidate)

            if _dfs(new_pool, new_mask, depth + 1, max_depth, steps, transposition_table, start_time_ref, max_time_seconds_ref):
                found_any = True

            steps.pop()

        return found_any

    max_search_depth = 20

    for max_depth in range(max_search_depth + 1):
        if time.time() - start_time > max_time_seconds:
            elapsed = time.time() - start_time
            logger.critical(f"[IMP:10][solve_exact][TIMEOUT] Search aborted at max_depth={max_depth}. Nodes visited: {nodes_visited}, Time: {elapsed:.4f}s")
            raise TimeoutError(f"Exact solver exceeded {max_time_seconds}s time limit at depth {max_depth}. Nodes visited: {nodes_visited}.")

        transposition_table = {}
        t0_depth = time.time()

        found = _dfs(initial_pool, initial_mask, 0, max_depth, [], transposition_table, start_time, max_time_seconds)
        depth_elapsed = time.time() - t0_depth

        logger.info(f"[IMP:8][solve_exact][DEPTH_LEVEL] max_depth={max_depth}, nodes_visited={nodes_visited}, time_spent={depth_elapsed:.4f}s, solution_found={found}")

        if found and best_solution is not None:
            total_elapsed = time.time() - start_time
            logger.info(f"[IMP:9][solve_exact][SOLVED] Optimal solution found: depth={best_steps}, nodes_visited={nodes_visited}, time={total_elapsed:.4f}s, solution={best_solution}")
            return (best_solution, best_steps)

    elapsed = time.time() - start_time
    logger.critical(f"[IMP:10][solve_exact][UNSOLVED] No solution found within max_depth={max_search_depth}. Nodes visited: {nodes_visited}, Time: {elapsed:.4f}s")
    raise TimeoutError(f"Exact solver failed to find solution within max_depth={max_search_depth}. Nodes visited: {nodes_visited}.")
# endregion FUNC_solve_exact
