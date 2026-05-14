# region MODULE_CONTRACT [DOMAIN(8): CombinatorialOptimization, MinimumAdditionChain; CONCEPT(6): EntryPoint, Demonstration; TECH(6): PythonArgparse, Logging]
## @modulecontract
## @purpose Provide a CLI entry point and demonstration runner for the Minimum Vector Addition-Subtraction Chain solvers. Supports running built-in examples, custom target vectors, and random instance generation with all three solver methods.
## @scope CLI argument parsing, solver invocation, result display, built-in demo examples.
## @input CLI arguments: --method, --targets, --targets-file, --demo, --seed, --d, --n, --timeout, --beam-width
## @output Console output with step count, intermediate vectors, and runtime.
## @links [USES_API(9): vector_addition_chain.solve]
## @invariants
## - All solver invocations go through the unified solve() facade.
## - Help text is displayed when no arguments are provided.
## @changes
## LAST_CHANGE: [v1.0.0 – Initial CLI entry point with demo and custom target support]
## @modulemap
## FUNC 3[Parse CLI arguments] => parse_args
## FUNC 4[Demonstrate built-in examples] => run_demo
## FUNC 5[Main entry point orchestrator] => main
def _module_contract():
    pass
# endregion MODULE_CONTRACT
# GREP_SUMMARY: CLI, entry point, main, demo, argparse, vector addition chain, solver, demonstration
# STRUCTURE: ⚡ args→◇ demo?→run_demo→⎋ ┇ ◇ custom targets?→solve(method)→⊕ print results→⎋

import argparse
import logging
import random
import sys
import time
from typing import Optional
import re

from vector_addition_chain import solve
from vector_addition_chain.common import check_solution_valid

logging.basicConfig(
    level=logging.INFO,
    format="%(levelname)-8s %(message)s",
    stream=sys.stdout,
)
logger = logging.getLogger(__name__)

BUILTIN_EXAMPLES = {
    "problem_statement": {
        "desc": "Problem statement example (d=4, n=3, optimal=3)",
        "targets": [(1, -1, 0, 1), (-1, 1, 0, 0), (0, 1, 1, 0)],
    },
    "2d_sum": {
        "desc": "2D sum (1 step: e0+e1)",
        "targets": [(1, 1)],
    },
    "2d_diff": {
        "desc": "2D diff (1 step: e0-e1)",
        "targets": [(1, -1)],
    },
    "2d_pair": {
        "desc": "2D pair (2 steps)",
        "targets": [(1, 1), (1, -1)],
    },
    "3d_triple": {
        "desc": "3D triple (3 steps)",
        "targets": [(1, 1, 0), (1, 0, 1), (0, 1, 1)],
    },
    "4d_neg": {
        "desc": "4D mixed signs",
        "targets": [(1, -1, 0, 1), (-1, 1, 0, 0), (0, 1, 1, 0)],
    },
}

METHODS = ("auto", "exact", "greedy", "beam")


def parse_args(argv: Optional[list[str]] = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Minimum Vector Addition-Subtraction Chain Solver",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s                                          Show built-in demo
  %(prog)s --demo problem_statement                 Run specific example with auto method
  %(prog)s --demo problem_statement --method exact   Force exact solver
  %(prog)s --demo all                                Run all built-in examples
  %(prog)s -d 5 -n 4 --seed 42                      Random instance, auto method
  %(prog)s --targets "1,-1,0,1" "-1,1,0,0" "0,1,1,0"  Custom targets
        """,
    )
    parser.add_argument(
        "--demo",
        nargs="?",
        const="all",
        default=None,
        choices=list(BUILTIN_EXAMPLES.keys()) + ["all"],
        help="Run built-in demonstration(s). 'all' runs all examples.",
    )
    parser.add_argument(
        "--method",
        choices=METHODS,
        default="auto",
        help="Solver method (default: auto — selects by instance size).",
    )
    parser.add_argument(
        "--targets",
        nargs="+",
        metavar="VEC",
        help='Custom target vectors, e.g. --targets "1,-1,0,1" "-1,1,0,0"',
    )
    parser.add_argument(
        "--targets-file",
        type=str,
        default=None,
        metavar="FILE",
        help="Path to file with target vectors (one comma-separated vector per line).",
    )
    parser.add_argument(
        "-d",
        type=int,
        default=None,
        help="Dimension for random instance.",
    )
    parser.add_argument(
        "-n",
        type=int,
        default=None,
        help="Number of targets for random instance.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed (default: 42).",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=None,
        help="Max time in seconds for solver.",
    )
    parser.add_argument(
        "--beam-width",
        type=int,
        default=10,
        help="Beam width for beam solver (default: 10).",
    )
    parser.add_argument(
        "--quiet",
        action="store_true",
        help="Suppress solver log output.",
    )
    return parser.parse_args(argv)


def run_demo(examples: list[str], method: str, timeout: Optional[float], beam_width: int) -> None:
    print("=" * 65)
    print("  Minimum Vector Addition-Subtraction Chain — Built-in Demos")
    print("=" * 65)
    for name in examples:
        entry = BUILTIN_EXAMPLES[name]
        targets = entry["targets"]
        d = len(targets[0])
        n = len(targets)
        print(f"\n--- {name}: {entry['desc']} ---")
        print(f"    d={d}, n={n}, method={method}")
        print(f"    Targets: {targets}")

        kwargs = {}
        if timeout is not None:
            kwargs["max_time_seconds"] = timeout
        if method == "beam":
            kwargs["beam_width"] = beam_width

        t0 = time.time()
        try:
            solution_steps, step_count = solve(targets, method=method, **kwargs)
            elapsed = time.time() - t0
            print(f"    Result: {step_count} step(s) in {elapsed:.4f}s")
            print(f"    Intermediate vectors: {solution_steps}")

            basis = {tuple(1 if i == j else 0 for i in range(d)) for j in range(d)}
            valid = check_solution_valid(basis, targets, solution_steps)
            print(f"    Valid: {valid}")
        except Exception as e:
            elapsed = time.time() - t0
            print(f"    FAILED after {elapsed:.4f}s: {e}")


def _load_targets_file(path: str) -> list[tuple[int, ...]]:
    targets: list[tuple[int, ...]] = []
    with open(path) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            targets.append(tuple(int(x.strip()) for x in line.split(",")))
    if not targets:
        raise ValueError(f"No target vectors found in {path}")
    return targets


def _parse_target_vector(s: str) -> tuple[int, ...]:
    return tuple(int(x.strip()) for x in s.split(","))


def _make_basis(d: int) -> set[tuple[int, ...]]:
    basis = set()
    for j in range(d):
        v = [0] * d
        v[j] = 1
        basis.add(tuple(v))
    return basis


def main(argv: Optional[list[str]] = None) -> None:
    args = parse_args(argv)

    if args.quiet:
        logging.getLogger().setLevel(logging.WARNING)

    if args.demo is not None:
        names = list(BUILTIN_EXAMPLES.keys()) if args.demo == "all" else [args.demo]
        run_demo(names, args.method, args.timeout, args.beam_width)
        return

    targets: list[tuple[int, ...]] = []

    if args.targets_file:
        targets = _load_targets_file(args.targets_file)
    elif args.targets:
        targets = [_parse_target_vector(t) for t in args.targets]
    elif args.d is not None and args.n is not None:
        random.seed(args.seed)
        basis = _make_basis(args.d)
        basis_neg = {tuple(-x for x in v) for v in basis}
        skip = basis | basis_neg
        while len(targets) < args.n:
            v = tuple(random.choice([-1, 0, 1]) for _ in range(args.d))
            if v == tuple([0] * args.d):
                continue
            if v in skip:
                continue
            if v in targets:
                continue
            targets.append(v)
    else:
        print("No targets specified. Use --demo, --targets, or -d/-n.", file=sys.stderr)
        print("Run with --help for usage.", file=sys.stderr)
        sys.exit(1)

    d = len(targets[0])
    n = len(targets)

    print(f"\nSolving: d={d}, n={n}, method={args.method}")
    print(f"Targets: {targets}")

    kwargs = {}
    if args.timeout is not None:
        kwargs["max_time_seconds"] = args.timeout
    if args.method == "beam":
        kwargs["beam_width"] = args.beam_width

    t0 = time.time()
    try:
        solution_steps, step_count = solve(targets, method=args.method, **kwargs)
        elapsed = time.time() - t0
        print(f"\nResult: {step_count} step(s) in {elapsed:.4f}s")
        print(f"Intermediate vectors:")
        for i, step in enumerate(solution_steps, 1):
            print(f"  {i}. {step}")

        basis = _make_basis(d)
        valid = check_solution_valid(basis, targets, solution_steps)
        print(f"Valid: {valid}")
    except Exception as e:
        elapsed = time.time() - t0
        print(f"\nFAILED after {elapsed:.4f}s: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
