# region MODULE_CONTRACT [DOMAIN(9): CombinatorialOptimization, MinimumAdditionChain; CONCEPT(8): FacadeDispatch, AutoRouting, UnifiedInterface; TECH(7): PythonImport, DynamicDispatch]
## @modulecontract
## @purpose Provide a unified public API for solving the Minimum Vector Addition-Subtraction Chain problem. Dispatches to exact, greedy, or beam solvers based on instance size (auto mode) or explicit method selection, ensuring a single entry point for all three algorithms.
## @scope Public API facade with auto-dispatch logic, solver exports, and method validation.
## @input target_vectors: list[tuple[int,...]], method: str, **kwargs
## @output (intermediate_vectors: list[tuple[int,...]], step_count: int)
## @links [USES_API(9): solve_exact] [USES_API(9): solve_greedy] [USES_API(9): solve_beam]
## @links_to_spec REQ-FACADE-001
## @invariants
## - solve ALWAYS returns a tuple (steps, step_count).
## - Auto-dispatch ALWAYS selects a valid solver for any instance size.
## - All three solvers are importable from the package.
## @rationale
## Q: Why auto-dispatch by d <= 6 and n <= 6 for exact?
## A: The exact solver's IDA* complexity grows factorially with dimension. Empirical testing shows d <= 6, n <= 6 completes within seconds. Larger instances use greedy (d <= 40) or beam (d > 40) as heuristic fallbacks.
## @changes
## LAST_CHANGE: [v1.0.0 – Facade module with auto-dispatch and all three solver exports]
## @modulemap
## FUNC 3[Public API dispatcher with auto/method routing] => solve
## FUNC 9[Exact IDA* solver] => solve_exact
## FUNC 8[Greedy set-cover solver] => solve_greedy
## FUNC 9[Beam search solver] => solve_beam
## @usecases
## - [solve]: User → SubmitTargetSet → UnifiedSolution
def _module_contract():
    pass
# endregion MODULE_CONTRACT
# GREP_SUMMARY: facade, dispatch, auto routing, unified API, solve, exact solver, greedy solver, beam solver, method selection, import
# STRUCTURE: ⚡ solve(targets,method,**kw)→◇ method=='auto'? → d≤6∧n≤6? 'exact' : d≤40? 'greedy' : 'beam' → ◇ method match → call solver → ⎋ (steps, count)

import logging

from vector_addition_chain.exact_solver import solve_exact
from vector_addition_chain.greedy_solver import solve_greedy
from vector_addition_chain.beam_solver import solve_beam

logger = logging.getLogger(__name__)

__all__ = ['solve', 'solve_exact', 'solve_greedy', 'solve_beam']

VALID_METHODS = frozenset({'auto', 'exact', 'greedy', 'beam'})


# region FUNC_solve [DOMAIN(8): API; CONCEPT(7): FacadeDispatch, AutoRouting; TECH(6): PythonDispatch, kwargs]
## @purpose Provide a single entry point for solving Minimum Vector Addition-Subtraction Chain instances. Auto-dispatch selects exact for small instances (d <= 6, n <= 6), greedy for medium (d <= 40), and beam for large. Explicit method overrides auto-selection.
## @uses solve_exact, solve_greedy, solve_beam
## @io list[tuple[int,...]], str, **kwargs -> tuple[list[tuple[int,...]], int]
## @complexity 3
## @raises ValueError for unknown method
def solve(target_vectors, method='auto', **kwargs):
    if method not in VALID_METHODS:
        raise ValueError(f"Unknown method '{method}'. Valid methods: {sorted(VALID_METHODS)}")

    if method == 'auto':
        if not target_vectors:
            return ([], 0)
        d = len(target_vectors[0])
        n = len(target_vectors)
        if d <= 6 and n <= 6:
            selected_method = 'exact'
        elif d <= 40:
            selected_method = 'greedy'
        else:
            selected_method = 'beam'
        logger.info(f"[IMP:8][solve][AUTO_ROUTE] d={d}, n={n} -> method={selected_method}")
    else:
        selected_method = method
        logger.info(f"[IMP:8][solve][EXPLICIT_ROUTE] method={selected_method}")

    if selected_method == 'exact':
        max_time = kwargs.pop('max_time_seconds', 30)
        logger.info(f"[IMP:7][solve][CALL_EXACT] max_time_seconds={max_time}")
        return solve_exact(target_vectors, max_time_seconds=max_time, **kwargs)
    elif selected_method == 'greedy':
        max_time = kwargs.pop('max_time_seconds', 60)
        logger.info(f"[IMP:7][solve][CALL_GREEDY] max_time_seconds={max_time}")
        return solve_greedy(target_vectors, max_time_seconds=max_time, **kwargs)
    elif selected_method == 'beam':
        max_time = kwargs.pop('max_time_seconds', 60)
        beam_width = kwargs.pop('beam_width', 10)
        logger.info(f"[IMP:7][solve][CALL_BEAM] max_time_seconds={max_time}, beam_width={beam_width}")
        return solve_beam(target_vectors, beam_width=beam_width, max_time_seconds=max_time)
# endregion FUNC_solve
