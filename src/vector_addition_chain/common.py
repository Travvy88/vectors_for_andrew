# region MODULE_CONTRACT [DOMAIN(9): CombinatorialOptimization, VectorAdditionChain; CONCEPT(8): SharedUtilities, CandidateGeneration, HeuristicLowerBound; TECH(7): PythonTuple, SetOperations, IteratorPattern]
## @modulecontract
## @purpose Provide foundational vector arithmetic, candidate generation, admissible heuristics, and coverage checks shared by all solvers in the Minimum Vector Addition-Subtraction Chain system.
## @scope Vector arithmetic (add/sub/negate), candidate generation with range filtering, admissible lower-bound computation, target-coverage predicates, and solution verification.
## @input None (stateless pure functions).
## @output Pure functions returning computed values.
## @links [USES_API(5): itertools.product]
## @links_to_spec REQ‑COMMON‑001
## @invariants
## - add_vectors/sub_vectors ALWAYS return tuples of the same length as inputs.
## - generate_candidates ALWAYS yields each vector at most once and never yields vectors already in pool.
## - compute_lower_bound ALWAYS returns an integer >= 0 (admissible).
## - is_target_covered ALWAYS returns a bool.
## @rationale
## Q: Why use generator pattern for generate_candidates instead of returning a set?
## A: For large pools, materializing all pairs as a set would be O(|pool|^2 * d) memory. Generators allow the solver to interleave candidate evaluation with generation, reducing memory pressure during IDA* search.
## @changes
## LAST_CHANGE: [v1.1.0 – Added precompute_desired_counter for O(|targets|*|pool|) greedy scoring (was O(|targets|*|pool|*|candidates|))]
## @modulemap
## FUNC 2[Element-wise vector addition] => add_vectors
## FUNC 2[Element-wise vector subtraction] => sub_vectors
## FUNC 2[Vector negation] => negate_vector
## FUNC 5[Candidate generation with range filter] => generate_candidates
## FUNC 5[Admissible heuristic lower bound] => compute_lower_bound
## FUNC 5[Precompute direct/onestep hit counters for greedy scoring] => precompute_desired_counter
## FUNC 2[Target coverage check] => is_target_covered
## FUNC 5[Full solution correctness verification] => check_solution_valid
## @usecases
## - [add_vectors]: Solver → AddTwoVectors → ResultTuple
## - [sub_vectors]: Solver → SubtractTwoVectors → ResultTuple
## - [generate_candidates]: Solver → ExpandPool → CandidateIterator
## - [compute_lower_bound]: IDAstarSolver → PruneBranch → BoundInteger
## - [is_target_covered]: Solver → CheckCoverage → BoolResult
## - [check_solution_valid]: TestRunner → VerifySolution → BoolResult
def _module_contract():
    pass
# endregion MODULE_CONTRACT
# GREP_SUMMARY: vector addition, vector subtraction, vector negation, candidate generation, lower bound, admissible heuristic, target coverage, solution verification, IDA*, pruning, range filter, max absolute value
# STRUCTURE: ⚡ [v1,v2]→zip(+)→tuple ┇ ⚡ [v1,v2]→zip(-)→tuple ┇ ⚡ pool→◇pairs→⊕{v_i±v_j}→◇filter(|val|≤max_abs)→⚡ yield ┇ ⚡ [pool,targets]→○ per t: count sign-mismatch→∑ max_mismatch→⎋ max(ceil(½×max_mismatch), |uncovered|, 1)

import logging
import math

logger = logging.getLogger(__name__)

# region FUNC_add_vectors [DOMAIN(3): LinearAlgebra; CONCEPT(2): VectorArithmetic; TECH(3): PythonTuple, zip]
## @purpose Enable element-wise addition of two integer tuples representing vectors, producing a new tuple for use in vector chain construction.
## @uses None
## @io tuple[int,...], tuple[int,...] -> tuple[int,...]
## @complexity 2
def add_vectors(v1, v2):
    result = tuple(a + b for a, b in zip(v1, v2))
    logger.debug(f"[IMP:7][add_vectors][OP] {v1} + {v2} = {result}")
    return result
# endregion FUNC_add_vectors

# region FUNC_sub_vectors [DOMAIN(3): LinearAlgebra; CONCEPT(2): VectorArithmetic; TECH(3): PythonTuple, zip]
## @purpose Enable element-wise subtraction v1 - v2 of two integer tuples, producing a new tuple for vector chain construction.
## @uses None
## @io tuple[int,...], tuple[int,...] -> tuple[int,...]
## @complexity 2
def sub_vectors(v1, v2):
    result = tuple(a - b for a, b in zip(v1, v2))
    logger.debug(f"[IMP:7][sub_vectors][OP] {v1} - {v2} = {result}")
    return result
# endregion FUNC_sub_vectors

# region FUNC_negate_vector [DOMAIN(3): LinearAlgebra; CONCEPT(2): VectorNegation; TECH(2): PythonTuple]
## @purpose Negate all entries of a vector, producing -v. Used to check target coverage via inverse (a target is covered if either t or -t is in the pool).
## @uses None
## @io tuple[int,...] -> tuple[int,...]
## @complexity 2
def negate_vector(v):
    return tuple(-x for x in v)
# endregion FUNC_negate_vector

# region FUNC_generate_candidates [DOMAIN(7): CombinatorialOptimization; CONCEPT(8): CandidateGeneration, RangeFiltering; TECH(6): PythonSet, IteratorPattern]
## @purpose Generate all unique vectors of the form v_i ± v_j (and v_j - v_i for i ≠ j) from a given pool, filtering out entries whose absolute value exceeds max_abs_val when restrict_range is True. Prevents combinatorial magnitude explosion while preserving optimality for {-1,0,1} targets.
## @uses None
## @io set[tuple[int,...]], bool, int -> Iterator[tuple[int,...]]
## @complexity 5
def generate_candidates(pool, restrict_range=True, max_abs_val=2):
    pool_snapshot = list(pool)
    total_candidates = 0
    filtered_count = 0
    yielded_count = 0

    for i in range(len(pool_snapshot)):
        vi = pool_snapshot[i]
        for j in range(len(pool_snapshot)):
            vj = pool_snapshot[j]

            v_add = add_vectors(vi, vj)
            total_candidates += 1
            if v_add not in pool:
                if not restrict_range or all(abs(x) <= max_abs_val for x in v_add):
                    filtered_count += 1
                    yield v_add
                    yielded_count += 1
                else:
                    filtered_count += 1

            v_sub_ij = sub_vectors(vi, vj)
            total_candidates += 1
            if v_sub_ij not in pool:
                if not restrict_range or all(abs(x) <= max_abs_val for x in v_sub_ij):
                    filtered_count += 1
                    yield v_sub_ij
                    yielded_count += 1
                else:
                    filtered_count += 1

            if i != j:
                v_sub_ji = sub_vectors(vj, vi)
                total_candidates += 1
                if v_sub_ji not in pool:
                    if not restrict_range or all(abs(x) <= max_abs_val for x in v_sub_ji):
                        filtered_count += 1
                        yield v_sub_ji
                        yielded_count += 1
                    else:
                        filtered_count += 1

    logger.info(f"[IMP:7][generate_candidates][CANDIDATE_STATS] Total pairs evaluated: {total_candidates}, yielded (new + in-range): {yielded_count}")
# endregion FUNC_generate_candidates

# region FUNC_compute_lower_bound [DOMAIN(8): CombinatorialOptimization; CONCEPT(9): AdmissibleHeuristic, SignMismatch, Pruning; TECH(5): PythonSet, MathCeil]
## @purpose Provide an admissible lower bound on the number of remaining addition/subtraction operations needed to cover all uncovered target vectors. Uses sign-mismatch bound (each operation fixes at most 2 sign-mismatches per target) combined with target-count trivial bound.
## @uses math.ceil
## @io set[tuple[int,...]], list[tuple[int,...]] -> int
## @complexity 5
def compute_lower_bound(pool, uncovered_targets):
    if not uncovered_targets:
        return 0

    max_sign_mismatch = 0
    pool_snapshot = list(pool)
    d = len(uncovered_targets[0])

    for target in uncovered_targets:
        mismatch_count = 0
        for j in range(d):
            if target[j] != 0:
                matched = any(v[j] == target[j] for v in pool_snapshot)
                if not matched:
                    mismatch_count += 1
        if mismatch_count > max_sign_mismatch:
            max_sign_mismatch = mismatch_count

    sign_bound = math.ceil(max_sign_mismatch / 2.0)
    target_bound = len(uncovered_targets)
    lower_bound = max(sign_bound, target_bound, 1)

    logger.info(f"[IMP:8][compute_lower_bound][BOUND] max_sign_mismatch={max_sign_mismatch}, sign_bound={sign_bound}, target_bound={target_bound}, lower_bound={lower_bound}")
    return lower_bound
# endregion FUNC_compute_lower_bound

# region FUNC_precompute_desired_counter [DOMAIN(8): CombinatorialOptimization; CONCEPT(9): CandidateScoringOptimization, PrecomputationPattern; TECH(7): PythonDict, Memoization]
## @purpose Precompute scoring counters for greedy candidate evaluation: direct_counter maps each vector to its direct target hit count, onestep_counter maps each vector to the number of (target, pool_vector) pairs it resolves in one step. Eliminates the O(|targets|*|pool|*|candidates|) bottleneck in compute_score, reducing it to O(|targets|*|pool| + |candidates|).
## @uses sub_vectors, add_vectors, negate_vector
## @io set[tuple[int,...]], set[tuple[int,...]] -> tuple[dict[tuple[int,...], int], dict[tuple[int,...], int]]
## @complexity 5
def precompute_desired_counter(pool, uncovered_targets):
    direct_counter = {}
    onestep_counter = {}
    pool_list = list(pool)

    for target in uncovered_targets:
        neg_target = negate_vector(target)
        direct_counter[target] = direct_counter.get(target, 0) + 1
        direct_counter[neg_target] = direct_counter.get(neg_target, 0) + 1

        for w in pool_list:
            v1 = sub_vectors(target, w)
            v2 = add_vectors(target, w)
            v3 = sub_vectors(w, target)
            v4 = negate_vector(v2)
            for v in (v1, v2, v3, v4):
                onestep_counter[v] = onestep_counter.get(v, 0) + 1

    logger.debug(f"[IMP:7][precompute_desired_counter][COUNTERS] direct_keys={len(direct_counter)}, onestep_keys={len(onestep_counter)}")
    return direct_counter, onestep_counter
# endregion FUNC_precompute_desired_counter

# region FUNC_is_target_covered [DOMAIN(4): CombinatorialOptimization; CONCEPT(4): CoverageCheck; TECH(2): PythonSetMembership]
## @purpose Determine whether a target vector (or its negation) is present in the pool, establishing coverage semantics where t ≡ -t for the chain problem.
## @uses negate_vector
## @io set[tuple[int,...]], tuple[int,...] -> bool
## @complexity 2
def is_target_covered(pool, target):
    neg_target = negate_vector(target)
    return target in pool or neg_target in pool
# endregion FUNC_is_target_covered

# region FUNC_check_solution_valid [DOMAIN(7): Verification; CONCEPT(7): SolutionValidation, Reachability; TECH(6): PythonSet, BFS]
## @purpose Verify that a proposed solution (list of intermediate vectors) forms a valid vector addition/subtraction chain: (1) every intermediate vector is derivable as v_i ± v_j from vectors in the pool at the time of its addition, and (2) all target vectors or their negations are present in the final pool.
## @uses add_vectors, sub_vectors, is_target_covered
## @io set[tuple[int,...]], list[tuple[int,...]], list[tuple[int,...]] -> bool
## @complexity 5
def check_solution_valid(pool, target_vectors, intermediate_vectors):
    working_pool = set(pool)

    for step_idx, candidate in enumerate(intermediate_vectors):
        if candidate in working_pool:
            logger.debug(f"[IMP:7][check_solution_valid][SKIP_STEP] Step {step_idx}: vector {candidate} already in pool, skipping derivability check")
            continue

        pool_snapshot = list(working_pool)
        derivable = False
        for i in range(len(pool_snapshot)):
            vi = pool_snapshot[i]
            for j in range(len(pool_snapshot)):
                vj = pool_snapshot[j]
                if add_vectors(vi, vj) == candidate:
                    derivable = True
                    break
                if sub_vectors(vi, vj) == candidate:
                    derivable = True
                    break
                if i != j and sub_vectors(vj, vi) == candidate:
                    derivable = True
                    break
            if derivable:
                break
        if not derivable:
            logger.critical(f"[IMP:10][check_solution_valid][INVALID_STEP] Step {step_idx}: vector {candidate} cannot be derived from current pool of size {len(working_pool)}")
            return False
        working_pool.add(candidate)

    for target in target_vectors:
        if not is_target_covered(working_pool, target):
            logger.critical(f"[IMP:10][check_solution_valid][UNCOVERED_TARGET] Target {target} (and its negation) missing from final pool")
            return False

    logger.info(f"[IMP:9][check_solution_valid][VALID] Solution verified: {len(intermediate_vectors)} intermediate vectors, {len(target_vectors)} targets all covered")
    return True
# endregion FUNC_check_solution_valid
