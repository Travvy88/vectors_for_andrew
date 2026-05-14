from itertools import combinations
from collections import deque, defaultdict
import time
import random
import sys


def _negate(v):
    return tuple(-x for x in v)


def _vec_add(a, b):
    return tuple(a[k] + b[k] for k in range(len(a)))


def _vec_sub(a, b):
    return tuple(a[k] - b[k] for k in range(len(a)))


def _is_target_covered(t, pool_set):
    neg_t = _negate(t)
    return t in pool_set or neg_t in pool_set


def greedy_solver(targets, verbose=False, max_iterations=200):
    if not targets:
        return [], 0

    d = len(targets[0])

    basis = [tuple(1 if j == i else 0 for j in range(d)) for i in range(d)]
    pool = set(basis)
    uncovered = set(targets)
    targets_set = set(targets)

    for v in list(pool):
        uncovered.discard(v)
        uncovered.discard(_negate(v))

    steps = []
    iteration = 0
    basis_set = set(basis)

    while uncovered:
        iteration += 1
        if iteration > max_iterations:
            break

        pool_list = list(pool)

        active_vectors = basis_set | set(steps[-min(5, len(steps)):] if steps else [])

        candidates_set = set()
        active_list = list(active_vectors)
        for vi in active_list:
            for vj in pool_list:
                v_sum = _vec_add(vi, vj)
                if v_sum not in pool:
                    candidates_set.add(v_sum)
                v_sub = _vec_sub(vi, vj)
                if v_sub not in pool:
                    candidates_set.add(v_sub)

        for vi in pool_list[-min(3, len(pool_list)):]:
            for vj in pool_list:
                v_sum = _vec_add(vi, vj)
                if v_sum not in pool:
                    candidates_set.add(v_sum)
                v_sub = _vec_sub(vi, vj)
                if v_sub not in pool:
                    candidates_set.add(v_sub)

        if not candidates_set:
            candidates_set = set()
            for vi in pool_list:
                for vj in pool_list:
                    v_sum = _vec_add(vi, vj)
                    if v_sum not in pool:
                        candidates_set.add(v_sum)
                    v_sub = _vec_sub(vi, vj)
                    if v_sub not in pool:
                        candidates_set.add(v_sub)
            if not candidates_set:
                break

        uncovered_list = list(uncovered)
        target_neg_map = {}
        for t in uncovered_list:
            nt = _negate(t)
            target_neg_map[t] = nt
            target_neg_map[nt] = t

        best_score = -1
        best_candidate = None
        best_dh = best_oh = best_sp = 0

        for candidate in candidates_set:
            neg_candidate = _negate(candidate)

            direct_hits = sum(1 for t in uncovered_list if candidate == t or neg_candidate == t)

            one_step_hits = 0
            for t in uncovered_list:
                neg_t = target_neg_map[t]
                found = False
                for w in pool_list:
                    if (_vec_add(candidate, w) == t or _vec_add(candidate, w) == neg_t or
                        _vec_sub(candidate, w) == t or _vec_sub(candidate, w) == neg_t or
                        _vec_sub(w, candidate) == t or _vec_sub(w, candidate) == neg_t):
                        found = True
                        break
                if found:
                    one_step_hits += 1

            subpattern_score = 0
            for t in uncovered_list:
                for k in range(d):
                    if candidate[k] != 0 and candidate[k] == t[k]:
                        subpattern_score += 1

            total_score = direct_hits * 100 + one_step_hits * 10 + subpattern_score

            if total_score > best_score:
                best_score = total_score
                best_candidate = candidate
                best_dh = direct_hits
                best_oh = one_step_hits
                best_sp = subpattern_score

        if best_candidate is None:
            break

        pool.add(best_candidate)
        steps.append(best_candidate)

        neg_best = _negate(best_candidate)
        uncovered = {t for t in uncovered if t != best_candidate and t != neg_best}

        if verbose:
            print(f"  Iter {iteration}: pool={len(pool)} cand={len(candidates_set)} "
                  f"dh={best_dh} oh={best_oh} sp={best_sp} score={best_score} "
                  f"uncovered={len(uncovered)}")

    steps = _post_optimize(steps, pool, targets, d)
    return steps, len(steps)


def _post_optimize(steps, pool, targets, d):
    if not steps:
        return steps

    targets_set = set(targets)
    optimized = list(steps)

    for i in range(len(optimized) - 1, -1, -1):
        candidate_to_remove = optimized[i]
        remaining = set(pool)
        remaining.discard(candidate_to_remove)

        all_covered = True
        for t in targets_set:
            if not _is_target_covered(t, remaining):
                all_covered = False
                break

        if all_covered:
            optimized.pop(i)
            pool.discard(candidate_to_remove)

    return optimized


def brute_force_exact(targets, max_depth=8):
    if not targets:
        return [], 0

    d = len(targets[0])
    basis = [tuple(1 if j == i else 0 for j in range(d)) for i in range(d)]
    targets_set = set(targets)

    initial_pool = set(basis)
    initial_steps = ()

    all_covered = all(_is_target_covered(t, initial_pool) for t in targets_set)
    if all_covered:
        return [], 0

    queue = deque([(initial_pool, initial_steps, 0)])
    seen = {frozenset(initial_pool)}

    while queue:
        pool_set, steps_tuple, depth = queue.popleft()

        if depth >= max_depth:
            continue

        pool_list = list(pool_set)
        n_pool = len(pool_list)

        for i in range(n_pool):
            vi = pool_list[i]
            for j in range(n_pool):
                vj = pool_list[j]

                for v_new in (_vec_add(vi, vj), _vec_sub(vi, vj)):
                    if v_new in pool_set:
                        continue

                    new_pool = set(pool_set)
                    new_pool.add(v_new)
                    new_steps = steps_tuple + (v_new,)

                    if all(_is_target_covered(t, new_pool) for t in targets_set):
                        return list(new_steps), len(new_steps)

                    pool_key = frozenset(new_pool)
                    if pool_key not in seen:
                        seen.add(pool_key)
                        queue.append((new_pool, new_steps, depth + 1))

    return None, None


def _make_random_targets(d, n, seed=None):
    if seed is not None:
        random.seed(seed)
    targets = []
    for _ in range(n):
        while True:
            t = tuple(random.choice([-1, 0, 1]) for _ in range(d))
            if not all(x == 0 for x in t):
                targets.append(t)
                break
    return targets


def _verify_solution(steps, targets, d):
    basis = [tuple(1 if j == i else 0 for j in range(d)) for i in range(d)]
    pool = set(basis)
    for v in steps:
        pool.add(v)
    for t in targets:
        if not _is_target_covered(t, pool):
            return False, f"target {t} not covered"
    return True, "OK"


if __name__ == "__main__":
    print("=" * 70)
    print("  GREEDY vs EXACT PROTOTYPE — Minimum Vector Addition Chain")
    print("=" * 70)

    # ===== Test (a): Original problem =====
    print("\n[Test A] Problem statement example (d=4, n=3)")
    targets_a = [(1, -1, 0, 1), (-1, 1, 0, 0), (0, 1, 1, 0)]
    print(f"  Targets: {targets_a}")

    t0 = time.time()
    greedy_steps, greedy_cnt = greedy_solver(targets_a)
    gt = time.time() - t0
    gv, gmsg = _verify_solution(greedy_steps, targets_a, 4)
    print(f"  Greedy: {greedy_cnt} steps ({gt:.4f}s) valid={gv}")
    print(f"    Steps: {greedy_steps}")

    t0 = time.time()
    opt_steps, opt_cnt = brute_force_exact(targets_a, max_depth=8)
    ot = time.time() - t0
    if opt_steps is not None:
        ov, omsg = _verify_solution(opt_steps, targets_a, 4)
        print(f"  Exact:  {opt_cnt} steps ({ot:.4f}s) valid={ov}")
        print(f"    Steps: {opt_steps}")
        print(f"  *** GAP: greedy={greedy_cnt}, optimal={opt_cnt}, ratio={greedy_cnt/max(opt_cnt,1):.2f}x ***")
    else:
        print(f"  Exact: not found within depth limit ({ot:.4f}s)")

    # ===== Test (b): 2D case =====
    print("\n[Test B] 2D case: (1,1), (1,-1)")
    targets_b = [(1, 1), (1, -1)]

    t0 = time.time()
    greedy_steps, greedy_cnt = greedy_solver(targets_b)
    gt = time.time() - t0
    gv, gmsg = _verify_solution(greedy_steps, targets_b, 2)
    print(f"  Greedy: {greedy_cnt} steps ({gt:.4f}s) valid={gv}")
    print(f"    Steps: {greedy_steps}")

    t0 = time.time()
    opt_steps, opt_cnt = brute_force_exact(targets_b, max_depth=8)
    ot = time.time() - t0
    if opt_steps is not None:
        ov, omsg = _verify_solution(opt_steps, targets_b, 2)
        print(f"  Exact:  {opt_cnt} steps ({ot:.4f}s) valid={ov}")
        print(f"    Steps: {opt_steps}")
        print(f"  *** GAP: greedy={greedy_cnt}, optimal={opt_cnt}, ratio={greedy_cnt/max(opt_cnt,1):.2f}x ***")
    else:
        print(f"  Exact: not found within depth limit ({ot:.4f}s)")

    # ===== Test (c): 3D case =====
    print("\n[Test C] 3D case: (1,1,0), (1,0,1), (0,1,1)")
    targets_c = [(1, 1, 0), (1, 0, 1), (0, 1, 1)]

    t0 = time.time()
    greedy_steps, greedy_cnt = greedy_solver(targets_c)
    gt = time.time() - t0
    gv, gmsg = _verify_solution(greedy_steps, targets_c, 3)
    print(f"  Greedy: {greedy_cnt} steps ({gt:.4f}s) valid={gv}")
    print(f"    Steps: {greedy_steps}")

    t0 = time.time()
    opt_steps, opt_cnt = brute_force_exact(targets_c, max_depth=8)
    ot = time.time() - t0
    if opt_steps is not None:
        ov, omsg = _verify_solution(opt_steps, targets_c, 3)
        print(f"  Exact:  {opt_cnt} steps ({ot:.4f}s) valid={ov}")
        print(f"    Steps: {opt_steps}")
        print(f"  *** GAP: greedy={greedy_cnt}, optimal={opt_cnt}, ratio={greedy_cnt/max(opt_cnt,1):.2f}x ***")
    else:
        print(f"  Exact: not found within depth limit ({ot:.4f}s)")

    # ===== Random instances =====
    print("\n" + "=" * 70)
    print("  RANDOM INSTANCE BENCHMARKS")
    print("=" * 70)

    configs = [
        (5, 5, 2),
        (6, 5, 2),
        (6, 6, 2),
        (7, 5, 2),
        (8, 6, 2),
        (8, 8, 2),
        (10, 8, 2),
        (12, 10, 2),
    ]

    for d, n, repeat in configs:
        print(f"\n--- d={d}, n={n} (avg over {repeat} runs) ---")
        greedy_times = []
        greedy_counts = []
        opt_times = []
        opt_counts = []
        gaps = []

        for r in range(repeat):
            seed = d * 1000 + n * 100 + r
            targets = _make_random_targets(d, n, seed=seed)

            t0 = time.time()
            gs, gc = greedy_solver(targets)
            gt = time.time() - t0
            gv, _ = _verify_solution(gs, targets, d)
            greedy_times.append(gt)
            greedy_counts.append(gc)

            if d <= 7 and n <= 7:
                t0 = time.time()
                os, oc = brute_force_exact(targets, max_depth=7)
                ot = time.time() - t0
                if os is not None:
                    ov, _ = _verify_solution(os, targets, d)
                    opt_times.append(ot)
                    opt_counts.append(oc)
                    if oc > 0:
                        gaps.append(gc / oc)

        avg_gt = sum(greedy_times) / len(greedy_times) if greedy_times else 0
        avg_gc = sum(greedy_counts) / len(greedy_counts) if greedy_counts else 0
        print(f"  Greedy:  avg {avg_gc:.1f} steps, {avg_gt:.4f}s  (all_valid={all(gv for _ in range(repeat))})")

        if opt_counts:
            avg_ot = sum(opt_times) / len(opt_times)
            avg_oc = sum(opt_counts) / len(opt_counts)
            avg_gap = sum(gaps) / len(gaps) if gaps else 0
            print(f"  Exact:   avg {avg_oc:.1f} steps, {avg_ot:.4f}s")
            print(f"  *** GAP ratio: avg={avg_gap:.2f}x, min={min(gaps):.2f}x, max={max(gaps):.2f}x ***")

    # ===== Scoring analysis =====
    print("\n" + "=" * 70)
    print("  SCORING FUNCTION ANALYSIS")
    print("=" * 70)

    analysis_cases = [
        ("2D (1,1),(1,-1)", [(1, 1), (1, -1)]),
        ("3D (1,1,0),(1,0,1),(0,1,1)", [(1, 1, 0), (1, 0, 1), (0, 1, 1)]),
        ("4D problem", [(1, -1, 0, 1), (-1, 1, 0, 0), (0, 1, 1, 0)]),
    ]

    for name, targets in analysis_cases:
        print(f"\n  {name}:")
        d = len(targets[0])
        basis = [tuple(1 if j == i else 0 for j in range(d)) for i in range(d)]
        pool = set(basis)
        uncovered = set(targets)
        pool_list = list(pool)

        candidates = set()
        for i in range(len(pool_list)):
            for j in range(len(pool_list)):
                candidates.add(_vec_add(pool_list[i], pool_list[j]))
                candidates.add(_vec_sub(pool_list[i], pool_list[j]))
        candidates -= pool

        uncovered_list = list(uncovered)
        scored = []
        for c in candidates:
            nc = _negate(c)
            dh = sum(1 for t in uncovered_list if c == t or nc == t)
            oh = 0
            for t in uncovered_list:
                nt = _negate(t)
                for w in pool_list:
                    if _vec_add(c, w) in (t, nt) or _vec_sub(c, w) in (t, nt) or _vec_sub(w, c) in (t, nt):
                        oh += 1
                        break
            sp = sum(1 for t in uncovered_list for k in range(d) if c[k] != 0 and c[k] == t[k])
            total = dh * 100 + oh * 10 + sp
            scored.append((c, dh, oh, sp, total))

        scored.sort(key=lambda x: -x[4])
        print(f"  Pool size: {len(pool_list)}, candidates: {len(candidates)}")
        print(f"  Top-5 candidates: dh/oh/sp/total")
        for c, dh, oh, sp, total in scored[:5]:
            print(f"    {c}: dh={dh} oh={oh} sp={sp} total={total}")

    print("\n" + "=" * 70)
    print("  PROTOTYPE COMPLETE")
    print("=" * 70)
