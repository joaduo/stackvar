# Changelog

## 4.0.0 (unreleased)

### Removed

- **pydantic dependency** — `stackvar` is now zero-dependency (pure
  stdlib). Forward-reference evaluation of string annotations uses `eval`
  on the function's globals instead of `pydantic._internal`.

### Changed

- `inspect._empty` replaced by the public `inspect.Parameter.empty`.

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
