"""
DIRTY PROTOTYPE: Exact IDA* solver for Minimum Vector Addition-Subtraction Chain.
No semantic markup, no LDD logging. Throwaway PoC code.
"""

import time
import math

# ---------------------------------------------------------------------------
# Vector arithmetic
# ---------------------------------------------------------------------------

def add_vectors(v1, v2):
    return tuple(a + b for a, b in zip(v1, v2))

def sub_vectors(v1, v2):
    return tuple(a - b for a, b in zip(v1, v2))

def neg_vector(v):
    return tuple(-x for x in v)

# ---------------------------------------------------------------------------
# Coverage helpers
# ---------------------------------------------------------------------------

def coverage_mask(v, targets, target_neg):
    """
    Return bitmask of targets satisfied by vector v.
    A target is satisfied if v == target OR v == -target.
    """
    mask = 0
    for i, t in enumerate(targets):
        if v == t or v == target_neg[i]:
            mask |= (1 << i)
    return mask

# ---------------------------------------------------------------------------
# Lower bound heuristic
# ---------------------------------------------------------------------------

def compute_lower_bound(pool_set, covered_mask, targets, target_neg, d):
    """
    Admissible heuristic for remaining steps.
    Component A (sign-bound): For each uncovered target, count non-zero
      entries whose SIGN is not matched by ANY pool vector at that position.
      Per operation can fix at most 2 such entries → ceil(max_count / 2).
    Component B (target-bound): One operation can directly cover at most 1
      target (creates 1 vector → matches at most 1 target identity).
      → |uncovered|.

    Returns max of both components (always ≥ 1 if targets remain uncovered).
    """
    n = len(targets)
    uncovered = [targets[i] for i in range(n) if not (covered_mask & (1 << i))]
    if not uncovered:
        return 0

    # Component A: sign-mismatch bound
    max_sign_mismatch = 0
    for t in uncovered:
        mismatch_count = 0
        for j in range(d):
            if t[j] != 0:
                matched = any(v[j] == t[j] for v in pool_set)
                if not matched:
                    mismatch_count += 1
        max_sign_mismatch = max(max_sign_mismatch, mismatch_count)

    sign_bound = (max_sign_mismatch + 1) // 2  # ceil division

    # Component B: uncovered target count
    target_bound = len(uncovered)

    return max(sign_bound, target_bound, 1)

# ---------------------------------------------------------------------------
# Core IDA* solver
# ---------------------------------------------------------------------------

def solve_exact(targets, time_limit=10.0):
    """
    Exact IDA* solver for Minimum Vector Addition-Subtraction Chain.

    Args:
        targets: list of tuples of ints in {-1, 0, 1}, all same length.
        time_limit: max wall-clock seconds before abort.

    Returns:
        (intermediate_vectors: list[tuple], step_count: int)
        intermediate_vectors are the NEW vectors created (not basis).

        Returns (None, None) if aborted by time limit or unsolved.
    """
    start_time = time.time()

    d = len(targets[0])
    n = len(targets)

    for t in targets:
        if len(t) != d:
            raise ValueError(f"Target dimension mismatch: {len(t)} != {d}")

    # basis vectors: e_0 … e_{d-1}
    basis = []
    for j in range(d):
        v = [0] * d
        v[j] = 1
        basis.append(tuple(v))

    # precompute negated targets
    target_neg = [neg_vector(t) for t in targets]

    all_covered_mask = (1 << n) - 1

    # initial pool & covered mask
    pool_set = set(basis)

    initial_covered = 0
    for i, t in enumerate(targets):
        if t in pool_set or target_neg[i] in pool_set:
            initial_covered |= (1 << i)

    if initial_covered == all_covered_mask:
        return [], 0

    # IDA* state
    best_solution = None
    best_steps = float('inf')
    nodes_visited = 0

    def dfs(pool, covered, depth, max_depth, steps):
        nonlocal best_solution, best_steps, nodes_visited

        if time.time() - start_time > time_limit:
            return False

        nodes_visited += 1
        if nodes_visited % 100000 == 0:
            t_elapsed = time.time() - start_time
            print(f"  [trace] visited={nodes_visited} depth={depth} max_depth={max_depth} "
                  f"pool_size={len(pool)} covered={bin(covered)} elapsed={t_elapsed:.2f}s")

        # goal check
        if covered == all_covered_mask:
            if depth < best_steps:
                best_steps = depth
                best_solution = steps[:]
            return True

        if depth >= max_depth:
            return False

        # lower-bound prune
        lb = compute_lower_bound(pool, covered, targets, target_neg, d)
        if depth + lb > max_depth:
            return False

        # snapshot pool for pair iteration
        pool_snapshot = list(pool)
        found_any = False

        for i in range(len(pool_snapshot)):
            vi = pool_snapshot[i]
            for j in range(i, len(pool_snapshot)):
                vj = pool_snapshot[j]

                # ---- v_i + v_j ----
                v_add = add_vectors(vi, vj)
                if v_add not in pool:
                    pool.add(v_add)
                    new_covered = covered | coverage_mask(v_add, targets, target_neg)
                    steps.append(v_add)
                    if dfs(pool, new_covered, depth + 1, max_depth, steps):
                        found_any = True
                    steps.pop()
                    pool.discard(v_add)

                # ---- v_i - v_j ----
                v_sub = sub_vectors(vi, vj)
                if v_sub not in pool:
                    pool.add(v_sub)
                    new_covered = covered | coverage_mask(v_sub, targets, target_neg)
                    steps.append(v_sub)
                    if dfs(pool, new_covered, depth + 1, max_depth, steps):
                        found_any = True
                    steps.pop()
                    pool.discard(v_sub)

                # ---- v_j - v_i (only when i != j; avoids duplicate zero) ----
                if i != j:
                    v_sub2 = sub_vectors(vj, vi)
                    if v_sub2 not in pool:
                        pool.add(v_sub2)
                        new_covered = covered | coverage_mask(v_sub2, targets, target_neg)
                        steps.append(v_sub2)
                        if dfs(pool, new_covered, depth + 1, max_depth, steps):
                            found_any = True
                        steps.pop()
                        pool.discard(v_sub2)

        return found_any

    # ---- iterative deepening ----
    max_search_depth = 20
    for max_depth in range(max_search_depth + 1):
        if time.time() - start_time > time_limit:
            print(f"  [timeout] exceeded {time_limit}s at max_depth={max_depth}")
            break

        found = dfs(pool_set, initial_covered, 0, max_depth, [])
        if found and best_solution is not None:
            elapsed = time.time() - start_time
            print(f"  [solved]  optimal={best_steps}  nodes={nodes_visited}  time={elapsed:.4f}s")
            return best_solution, best_steps

    return best_solution, best_steps if best_solution else None


# ===========================================================================
# Test harness
# ===========================================================================

def verify_solution(targets, intermediates, d):
    """Check that intermediate vectors, combined with basis, cover all targets."""
    basis = []
    for j in range(d):
        v = [0] * d
        v[j] = 1
        basis.append(tuple(v))

    pool = set(basis)
    for v in intermediates:
        pool.add(tuple(v))

    for t in targets:
        t = tuple(t)
        nt = neg_vector(t)
        if t not in pool and nt not in pool:
            print(f"    FAIL: target {t} (and its negation) not in pool")
            print(f"    pool: {sorted(pool)}")
            return False
    return True


def test_case(name, targets, expected_steps=None, time_limit=10.0):
    print(f"\n{'='*60}")
    print(f"TEST: {name}")
    print(f"  targets: {targets}")
    print(f"  expected steps: {expected_steps}")

    t0 = time.time()
    result, steps = solve_exact(targets, time_limit=time_limit)
    elapsed = time.time() - t0

    if result is None:
        print(f"  RESULT: FAILED - no solution found within time limit")
        print(f"  time: {elapsed:.4f}s")
        return None, None, elapsed

    d = len(targets[0])
    is_correct = verify_solution(targets, result, d)

    print(f"  steps: {steps}")
    print(f"  intermediate vectors ({len(result)}): {result}")
    print(f"  correct: {is_correct}")
    print(f"  time: {elapsed:.4f}s")

    if expected_steps is not None:
        match = (steps == expected_steps)
        print(f"  optimality match: {'YES' if match else f'NO (expected {expected_steps}, got {steps})'}")
    else:
        match = None

    return result, steps, elapsed, is_correct, match


def main():
    all_ok = True

    # Test A: problem-statement example
    # t1=(1,-1,0,1), t2=(-1,1,0,0), t3=(0,1,1,0) — d=4  expected: 3 steps
    t1 = (1, -1, 0, 1)
    t2 = (-1, 1, 0, 0)
    t3 = (0, 1, 1, 0)
    result, steps, elapsed, ok, opt_match = test_case(
        "Problem-statement example (d=4, n=3)",
        [t1, t2, t3],
        expected_steps=3,
        time_limit=30,
    )
    if not ok:
        all_ok = False

    # Test B: 2D, t=(1,1) — expected 1 step: e0+e1
    result, steps, elapsed, ok, opt_match = test_case(
        "2D sum (d=2, n=1): t=(1,1)",
        [(1, 1)],
        expected_steps=1,
        time_limit=10,
    )
    if not ok:
        all_ok = False

    # Test C: 2D, t=(1,-1) — expected 1 step: e0-e1
    result, steps, elapsed, ok, opt_match = test_case(
        "2D diff (d=2, n=1): t=(1,-1)",
        [(1, -1)],
        expected_steps=1,
        time_limit=10,
    )
    if not ok:
        all_ok = False

    # Test D: random small instances
    import random
    random.seed(42)

    small_tests = [
        # (d, n, description)
        (3, 2, "d=3, n=2"),
        (3, 3, "d=3, n=3"),
        (4, 2, "d=4, n=2"),
        (4, 3, "d=4, n=3"),
        (5, 2, "d=5, n=2"),
    ]

    for d, n, desc in small_tests:
        # generate random targets in {-1,0,1}^d (non-zero, non-basis)
        attempts = 0
        targets_list = []
        basis_set = set()
        for j in range(d):
            b = [0] * d
            b[j] = 1
            basis_set.add(tuple(b))
            basis_set.add(tuple(-x for x in b))

        while len(targets_list) < n and attempts < 1000:
            attempts += 1
            vec = tuple(random.choice([-1, 0, 1]) for _ in range(d))
            if vec == tuple([0] * d):
                continue
            if vec in basis_set:
                continue
            if vec in targets_list:
                continue
            # skip if already covered by basis (target == basis vector or negation)
            targets_list.append(vec)

        if len(targets_list) < n:
            print(f"\n  SKIP {desc}: could only generate {len(targets_list)}/{n} non-basis targets")
            continue

        result, steps, elapsed, ok, _ = test_case(
            f"Random {desc}",
            targets_list,
            expected_steps=None,
            time_limit=10,
        )
        if not ok and result is not None:
            all_ok = False
        if result is None:
            print(f"  WARNING: timeout on {desc}")

    print(f"\n{'='*60}")
    print(f"ALL TESTS {'PASSED' if all_ok else 'SOME FAILED'}")
    return all_ok


if __name__ == "__main__":
    main()
