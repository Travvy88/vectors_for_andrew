# region MODULE_CONTRACT [DOMAIN(6): Testing; CONCEPT(7): AntiLoopProtocol, Reproducibility; TECH(7): pytest, JSON]
## @modulecontract
## @purpose Implement the Anti-Loop Protocol for the test suite using .test_counter.json to track failed run attempts, preventing infinite retry loops by autonomous agents. Counter resets to 0 only on 100% PASS.
## @scope Session-level hooks for pytest: sessionstart reads/initializes counter, sessionfinish updates counter based on pass/fail.
## @input .test_counter.json (optional, persisted between runs).
## @output Updated .test_counter.json with attempt count.
## @links [USES_API(5): json, os, pathlib]
## @links_to_spec AC_ANTI_LOOP
## @invariants
## - test_counter ALWAYS resets to 0 when 100% of tests pass.
## - test_counter ALWAYS increments by 1 on any test failure.
## - File read/write failures are logged and non-fatal.
## @rationale
## Q: Why persist counter in JSON file rather than environment variable?
## A: Environment variables don't survive between terminal sessions. A JSON file in the tests/ directory is scoped to the test suite, survives shell restarts, and is inspectable by any agent.
## @changes
## LAST_CHANGE: [v1.0.0 – Initial anti-loop protocol implementation]
## @modulemap
## FUNC 5[Read test counter from JSON] => _read_counter
## FUNC 5[Write test counter to JSON] => _write_counter
## HOOK 6[Session start counter init] => pytest_sessionstart
## HOOK 6[Session finish counter update] => pytest_sessionfinish
## @usecases
## - [pytest_sessionstart]: TestRunner → InitializeCounter → ReadyForTesting
## - [pytest_sessionfinish]: TestRunner → EvaluateResults → UpdateCounter
def _module_contract():
    pass
# endregion MODULE_CONTRACT
# GREP_SUMMARY: anti-loop, conftest, test counter, session hooks, pytest, JSON, retry protection
# STRUCTURE: ⚡ sessionstart → ┌.test_counter.json┐ → read_failed_count → ⊕ log counter ┇ ⚡ sessionfinish → ◇ exitstatus==0? → write(0) : write(counter+1)

import json
import os
import logging

logger = logging.getLogger(__name__)

COUNTER_FILE = os.path.join(os.path.dirname(__file__), ".test_counter.json")


def _read_counter():
    if os.path.exists(COUNTER_FILE):
        try:
            with open(COUNTER_FILE, "r") as f:
                data = json.load(f)
                return data.get("failed_count", 0)
        except (json.JSONDecodeError, IOError) as e:
            logger.warning(f"[IMP:9][conftest][COUNTER_READ_ERROR] Failed to read counter file: {e}")
            return 0
    return 0


def _write_counter(value):
    try:
        with open(COUNTER_FILE, "w") as f:
            json.dump({"failed_count": value}, f, indent=2)
    except IOError as e:
        logger.critical(f"[IMP:10][conftest][COUNTER_WRITE_ERROR] Failed to write counter file: {e}")


def pytest_sessionstart(session):
    current_count = _read_counter()
    logger.info(f"[IMP:9][conftest][SESSION_START] Current failed attempt count: {current_count}")
    session.config._anti_loop_initial_count = current_count


def pytest_sessionfinish(session, exitstatus):
    initial_count = getattr(session.config, "_anti_loop_initial_count", 0)

    if exitstatus == 0:
        _write_counter(0)
        logger.info(f"[IMP:9][conftest][SESSION_FINISH] All tests passed. Counter reset to 0 (was {initial_count}).")
    else:
        new_count = initial_count + 1
        _write_counter(new_count)
        logger.info(f"[IMP:9][conftest][SESSION_FINISH] Tests failed. Counter: {initial_count} → {new_count}")

        if new_count >= 3:
            logger.warning(f"[IMP:9][conftest][LOOP_WARNING] Attempt {new_count}: consider using external help (MCP tavily/Context7).")
        if new_count >= 4:
            logger.critical(f"[IMP:10][conftest][LOOP_DANGER] Attempt {new_count}: potential looping detected. Reflect on strategy.")
        if new_count >= 5:
            logger.critical(f"[IMP:10][conftest][LOOP_ESCALATE] Attempt {new_count}: agent looping. STOP and request operator help.")
