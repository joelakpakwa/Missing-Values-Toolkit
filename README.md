# Introduction

Every programming language has a way to say "there is no value here", and every language does it differently. Those differences cause silent bugs: wrong answers with no error message.

This project is a Python tool that scans a pandas table and reports missing values, including disguised ones like `-999`, `"N/A"` and empty strings. **`missing_xlang/`**: is a language-neutral test suite (10 experiments) showing how Python, SQL, C++, R and Julia each treat missing values, with a runner that executes the code and checks the results.

## Why this matters

A few results from the test suite:

| Question | Python | SQL | R | Julia |
|---|---|---|---|---|
| Is a missing value equal to another missing value? | `true` | unknown | unknown | unknown |
| `1 NOT IN (2, <missing>)` | `true` | unknown | `true` | unknown |
| Sum of `1, <missing>, 3` | error (builtin), `4.0` (pandas) | `4` | missing | missing |

In SQL, a `NOT IN` filter over a column containing `NULL` can return **no rows at all**. In pandas, one missing value turns a whole integer column into floats. And `bool(float("nan"))` is `True` in Python.

The full table is in [`missing_xlang/matrix.md`](missing_xlang/matrix.md).

## Quick start

You need Python 3 and two packages:

```bash
pip install -r requirements.txt
```

### Audit a table

```python
import pandas as pd
from missing_audit import audit

df = pd.read_csv("your_file.csv")
print(audit(df))
```

To see it work on built-in sample data:

```bash
python missing_audit.py
```

The report has one row per column: missing count and percentage, the kinds of missing value present, any disguised missing values, and plain-language warnings.

### Choose how missing values are handled

`safe_mean` refuses to guess. You must pick a policy:

```python
from missing_audit import safe_mean

safe_mean([1, None, 3], missing="skip")       # 2.0
safe_mean([1, None, 3], missing="propagate")  # nan
safe_mean([1, None, 3], missing="raise")      # ValueError
```

### Run the cross-language checks

```bash
cd missing_xlang
python run_spec.py
```

This prints PASS or FAIL for each check and rewrites `matrix.md`. SQL checks use SQLite, which ships with Python. C++ checks need the `g++` compiler; if it isn't installed they are reported as SKIPPED instead of failing.

## Repository layout

```
missing_audit.py          # the audit tool and safe_mean
missing_xlang/
  spec.json               # the 10 experiments, language-neutral
  run_spec.py             # executes the experiments and compares results
  matrix.md               # side-by-side results table
requirements.txt
LICENSE
```

## What is verified, and what is not

| Language | Status |
|---|---|
| Python (builtin, NumPy, pandas) | Executed and verified |
| SQL (SQLite) | Executed and verified |
| C++ (g++, C++17) | Executed and verified |
| R | Documented, not executed. Marked † in `matrix.md` |
| Julia | Documented, not executed. Marked † in `matrix.md` |

When this was written, all 30 executable checks passed. The 20 R and Julia expectations were written from knowledge of those languages and have not been run. Contributions that add R and Julia runners are very welcome: `spec.json` already stores the code for both.

Tested with Python 3, pandas 3.0.6 and NumPy 2.5.4. Behavior can differ across pandas versions (for example, how `None` is stored in string columns).

## Limitations

- Disguised-value detection is a heuristic. It flags sentinel numbers only when they fall outside the range of the rest of the column, and it can miss cases or occasionally flag real data. Treat warnings as hints to investigate.
- pandas converts `None` to `NaN` in most column types, so the "mixed missing kinds" warning mainly fires on `object` columns.
- The audit tool reads flat tables only. Nested JSON is not supported yet.

## Roadmap

- [ ] Flatten nested JSON and distinguish an absent key, `null` and an empty list
- [ ] R and Julia runners to verify the documented results
- [ ] A pytest suite for the audit tool
- [ ] A linter for risky patterns such as `NOT IN` over nullable columns

## License

MIT. See [LICENSE](LICENSE).
