# Project Instructions

## Code Quality
- There are language specific skills available that you should consult before
changing existing code, e.g.:

| Skill | Description |
|---|---|
| `python-*` | Specifies formatting and generic design guidelines for Python code. |
| `bash-design` | Specifies generic Bash script design guidelines. |
- Do not use existing code as a standard for new code, use the skills.
- Write tests for new functionality.
- Do not use magic numbers or magic strings, whenever a
non-trivial value (non-zero, not one, etc) is neede
make it a module constant and document it as in:

```python
_RGXPR : Final[str] = r'brem_(xx\d)_b(\d)_(?:rk|rkst)_(?:ee|mm)_(scale|reso)_flt'
'''Regex for non-fractions'''
_RGXFR : Final[str] = r'(brem|block)_brem_([x012]{3})_b(\d)(_reso)?_flt'
'''Regex for fractions'''
```
i.e. use `Final` to declare these variables as constant.

## Workflow
- Before editting any piece of code, run pyrefly and ruff on it with the configuration
in `pyrefly.toml` and `ruff.toml`. Store the diagnostics.
- Once the changes have been approved, look for comments starting with `REVIEW:`. 
Those are meant to contain instructions for further changes in the code. 
    - Implement those changes
    - Remove the review comments
    - present the updated code for further approval
- After editting any piece of code, run pyrefly and ruff on it with the configuration
in `pyrefly.toml` and `ruff.toml`. Diff with the diagnostics stored originally in order
to find breaking changes.
- Do not attempt fixing static type checker errors that were already present.
- Remove unused imports if any was found.
- Run relevant tests after modifying code.

## Code navigation and editing

- Use `rg` (ripgrep) instead of `grep` for text and code search.
- Use `fd` instead of `find`
- When grepping over the repository execute:
```bash
git grep -n "string" -- "*.{EXTENSION}"
```
which will show you only files that are tracked with git of a given extension.
- Do not read entire files when a symbol overview or a 
  single symbol body is enough.
