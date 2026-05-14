# Minimum Vector Addition-Subtraction Chain

Поиск минимальной цепи векторных сложений/вычитаний: даны *d* one-hot базисных векторов и *n* целевых векторов с коэффициентами из {−1, 0, 1}. Разрешённые операции: `v_i + v_j` или `v_i − v_j` для любой пары векторов в системе. Цель — получить все целевые вектора (или их инверсии) за минимальное число операций.

## Структура проекта

```
.
├── main.py                          # CLI точка входа
├── targets.txt                      # Пример файла с целевыми векторами
├── plans/
│   └── DevelopmentPlan.md           # План разработки
├── src/vector_addition_chain/
│   ├── __init__.py                  # Фасад: solve() с авто-диспетчеризацией
│   ├── common.py                    # Общие утилиты (векторная арифметика, валидация)
│   ├── exact_solver.py              # Точный IDA*-солвер
│   ├── greedy_solver.py             # Жадный set-cover солвер
│   └── beam_solver.py               # Multi-start greedy ансамбль
└── tests/
    ├── test_exact.py
    ├── test_greedy.py
    ├── test_beam.py
    ├── test_integration.py
    ├── conftest.py
    └── test_guide.md
```

## Установка

Требуется Python 3.9+. Стандартная библиотека — внешних зависимостей нет.

```bash
git clone <repo> && cd <repo>
```

## Запуск

### Демо-примеры

```bash
# Все встроенные примеры (авто-выбор метода)
PYTHONPATH=src python main.py --demo all

# Конкретный пример с точным солвером
PYTHONPATH=src python main.py --demo problem_statement --method exact

# Без логов солвера
PYTHONPATH=src python main.py --demo all --quiet
```

### Случайный инстанс

```bash
# d=5, n=4, seed=42
PYTHONPATH=src python main.py -d 5 -n 4 --seed 42

# Явно greedy
PYTHONPATH=src python main.py -d 10 -n 8 --method greedy
```

### Загрузка из файла

```bash
# targets.txt содержит один вектор на строку
# Формат: целые числа через запятую (строки с # — комментарии)
PYTHONPATH=src python main.py --targets-file targets.txt
```

### Аргументы командной строки

| Аргумент | Описание | По умолчанию |
|---|---|---|
| `--demo [NAME\|all]` | Запуск встроенных примеров | — |
| `--targets VEC [VEC ...]` | Вектора через пробел: `"1,-1,0" "0,1,1"` | — |
| `--targets-file FILE` | Путь к файлу с векторами | — |
| `--method {auto,exact,greedy,beam}` | Выбор алгоритма | `auto` |
| `-d D` | Размерность для случайного инстанса | — |
| `-n N` | Количество целей для случайного инстанса | — |
| `--seed SEED` | Random seed | `42` |
| `--timeout SEC` | Таймаут солвера (сек) | 30 (exact), 60 (greedy/beam) |
| `--beam-width N` | Ширина луча для beam-солвера | `10` |
| `--quiet` | Подавить логи солвера | — |

### Тесты

```bash
PYTHONPATH=src python -m pytest tests/ -v
```

## Алгоритмы

### 1. Exact (точный IDA*-солвер) — `exact_solver.py`

**Принцип:** Iterative Deepening A* — обход пространства состояний с постепенным увеличением глубины. На каждом шаге перебирает все пары доступных векторов и обе операции (+/−). Допустимая эвристика (lower bound) вычисляет нижнюю границу оставшихся шагов: максимум из `ceil(макс. несовпадений_знаков / 2)` и количества непокрытых целей. Transposition table исключает повторное исследование эквивалентных состояний пула. Range filter (`|val| ≤ 2`) отсекает кандидатов с большими по модулю компонентами, предотвращая комбинаторный взрыв.

- **Гарантия:** оптимальное решение (минимальное число шагов)
- **Сложность:** экспоненциальная по глубине, O(b^d) где b — branching factor
- **Применение:** малые инстансы (d ≤ 6, n ≤ 6)
- **Выбор:** `--method exact` или авто-диспетчеризация для d≤6, n≤6

```
СХЕМА:  targets → init pool{one-hot} → ○ depth←0..∞:
        dfs(pool, mask, depth, max_depth)
        → lb=compute_lower_bound → prune if depth+lb>max_depth
        → generate_candidates → sort по coverage → recurse
        → found? return (steps, depth) : depth++
```

### 2. Greedy (жадный set-cover) — `greedy_solver.py`

**Принцип:** На каждом шаге генерирует всех кандидатов `v_i ± v_j` из текущего пула, оценивает каждый по скоринговой функции и добавляет лучший в пул. Скоринг учитывает:

- **Direct hits** (×1000): кандидат совпадает с непокрытой целью (или её инверсией)
- **One-step hits** (×100): кандидат в комбинации с одним существующим вектором даёт непокрытую цель. Предвычисляется через `precompute_desired_counter` — O(|targets|·|pool|) вместо O(|targets|·|pool|·|candidates|)
- **Hamming proximity** (×5): близость к непокрытым целям (число совпадающих координат)
- **Subpattern match** (×3): совпадение ненулевых координат (игнорирует нули, устойчивее на разреженных векторах)
- **Range penalty** (−50 за каждую |coord| > 1): подавляет magnitude explosion

**Post-оптимизация:** удаляет избыточные промежуточные вектора проверкой `check_solution_valid` в обратном порядке.

- **Гарантия:** эвристика, empirical gap ≤ 1.4× от оптимального на малых инстансах
- **Сложность:** O(iterations × |pool|² × d)
- **Применение:** средние инстансы (d ≤ 40)
- **Выбор:** `--method greedy` или авто-диспетчеризация для d≤40

```
СХЕМА:  targets → init pool{basis} → ○ loop while uncovered:
        precompute counters → ◇ generate_candidates(pool, max_abs_val=2)
        → ⊕ compute_score each → pick max → add to pool → mark covered
        → ⚡ post-optim: ○ rev steps: try remove, check coverage
        → ⎋ (steps, len(steps))
```

### 3. Beam (multi-start greedy ансамбль) — `beam_solver.py`

**Принцип:** Запускает greedy-солвер `beam_width` раз с разными random seed (через `shuffle_candidates=True`). Каждый запуск исследует альтернативную жадную траекторию, поскольку порядок обхода кандидатов влияет на выбор при близких scores. Возвращается лучший результат по всем запускам. При `beam_width=1` вырождается в обычный greedy.

- **Гарантия:** `result ≤ greedy_result` (не хуже одиночного greedy)
- **Сложность:** O(beam_width × greedy_runtime)
- **Применение:** большие инстансы (d > 40) или когда нужно улучшить greedy
- **Выбор:** `--method beam --beam-width N` или авто-диспетчеризация для d>40

```
СХЕМА:  targets → ◇ for i←0..beam_width:
        random.seed(i) → solve_greedy(shuffle_candidates=True)
        → ⊕ track best → ◇ timeout? → stop
        → ⎋ (best_steps, best_count)
```

### Сравнение алгоритмов

| | Exact | Greedy | Beam |
|---|---|---|---|
| Оптимальность | точная | heuristic | heuristic (≥ greedy) |
| d ≤ 6, n ≤ 6 | ✓ оптимально за ≤10s | ~1× gap | ~1× gap |
| d ≤ 20 | ✗ (exp. взрыв) | ✓ за 10-60s | ✓ за 30-120s |
| d > 40 | ✗ | ✗ (медленно) | ✓ (≈greedy×beam_width) |
| Когда использовать | малые инстансы, эталон | средние, быстро | большие, улучшить greedy |

## Формат входных данных

### Через аргументы CLI

```bash
PYTHONPATH=src python main.py --targets "1,-1,0,1" "-1,1,0,0" "0,1,1,0"
```

### Через файл (`targets.txt`)

```
# Комментарии начинаются с #
# Один вектор на строку, координаты через запятую
1,-1,0,1
-1,1,0,0
0,1,1,0
```

### Через Python API

```python
from vector_addition_chain import solve

targets = [(1, -1, 0, 1), (-1, 1, 0, 0), (0, 1, 1, 0)]

# Авто-выбор алгоритма
steps, count = solve(targets)

# Явный выбор
steps, count = solve(targets, method='exact', max_time_seconds=30)
steps, count = solve(targets, method='greedy')
steps, count = solve(targets, method='beam', beam_width=10)
```
