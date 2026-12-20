# Changelog

## 4.0.0 (2026-12-19)

### Removed

- **pydantic dependency** — `stackvar` is now zero-dependency (pure
  stdlib). Forward-reference evaluation of string annotations uses `eval`
  on the function's globals instead of `pydantic._internal`.
- **Implicit "current namespace" leftovers** — `receive.CURRENT`,
  `CURRENT_NAMESPACE`, and the `send()`/`get()` code paths that called
  the long-removed `_storage.get_current_namespace()` (they raised
  `AttributeError` since 2021). Namespaces are now always explicit:
  `send()` and `get()` raise `StackVarTypeError` when no namespace is
  provided.

### Changed

- `inspect._empty` replaced by the public `inspect.Parameter.empty`.
- Variable storage now uses `contextvars.ContextVar` instead of a
  per-thread stack of sent packs. Thread isolation is preserved and
  `asyncio` tasks are now isolated as well.
- Stack variable injection now binds caller arguments with
  `inspect.Signature.bind_partial` instead of positional-index
  bookkeeping, so every parameter kind (`/`, `*`, keyword-only) is handled
  natively. `get_stack_variables` now returns `inspect.Parameter` objects
  (internal API).
- Parameters whose value resolves to their plain declared default are no
  longer passed explicitly — Python applies the default natively.

### Fixed

- Stack variables are no longer lost when extra positional arguments are
  passed to functions mixing `*args`/keyword-only parameters (e.g.
  `def f(*args, foo: Variable)` called as `f(1, 2, 3)` now receives `foo`).
- Functions with non-class annotations (`Optional[int]`, `Callable[...]`,
  etc.) on sibling parameters no longer crash at decoration time.
- Positional-only parameters with a declared default now fall back to the
  default instead of raising `TypeError`.
- Stack variables no longer leak between coroutines sharing the same
  thread: each `asyncio` task sees only the variables sent inside its
  own context (tasks created within a `send` context still inherit
  them).

### Added

- `StackVarTypeError` with clear messages for unsupported signatures:
  `Variable` annotation on `*args`/`**kwargs` parameters, unresolvable
  string annotations, and injection into positional-only parameters.
- Signature-matrix and callable-variation tests
  (`tests/test_signatures.py`, `tests/test_callables.py`).

## 3.4.0 (2026-12-19)

### Changed

- Packaging migrated from `setup.py`/`requirements.txt` to `pyproject.toml`
  (setuptools backend, PEP 621) with `uv.lock`.
- Tests now run on GitHub Actions: matrix over Python 3.9–3.14 using `uv`.
- Project URLs now point to GitHub
  (`https://github.com/joaduo/stackvar`); the GitLab repo remains as a mirror.

### Breaking

- The `pydantic` dependency changed from `pydantic<2` to `pydantic>=2,<3`.
  Environments pinned to pydantic 1.x will get pydantic 2 installed. The
  code has supported pydantic 2 since 2024; the `<2` pin was outdated.

### Fixed

- `pydantic<2` pin removed — the pydantic v1 compatibility branch is gone
  and only the v2 code path remains.
- String/forward-ref annotations (e.g. with `from __future__ import
  annotations`) are now covered by a dedicated test.
- Source distributions no longer ship the `tests/` directory.
