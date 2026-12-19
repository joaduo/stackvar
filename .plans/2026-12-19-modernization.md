# Plan: Modernización de `stackvar` — release 3.4.0

Fecha: 2026-12-19
Estado: implementado (5 commits en main; publicación a PyPI pendiente —
la hará el usuario manualmente). Verificado localmente: suite completa
verde (16 tests, pydantic 2.14.4), `twine check` PASSED en sdist+wheel,
smoke test del wheel instalado en venv limpio.

Notas de implementación (desvíos menores del plan original):
- `MANIFEST.in` con `prune tests` fue necesario: el sdist de setuptools
  incluye `tests/` por defecto (el wheel nunca lo incluyó).
- `setup.py`/`requirements.txt`/`pytest.ini` se eliminaron en Fase 1 (no en
  Fase 4): el `import six` de `setup.py` rompía el build aislado de `uv`.
- El sdist incluye `setup.cfg`/`stackvar.egg-info/` generados por setuptools
  (artefactos normales del formato, no commiteados).
- Pendiente fuera del repo: pushear a GitHub para que corra el workflow
  (el remoto GitLab se mantiene como espejo).

Renovación del packaging (`setup.py`/`requirements.txt` → `pyproject.toml` +
`uv`), migración de la dependencia a `pydantic>=2`, workflow de GitHub Actions
para los tests, y preparación del release `3.4.0` a PyPI. Basado en el plan de
modernización de `xpathwebdriver` (`/Users/jduo/src/xpathwebdriver/.plans/`).

La eliminación total de pydantic (stdlib para forward refs) queda para un plan
futuro con versión `4.0.0` — pedido explícito del usuario.

## Estado actual (hallazgos)

- `setup.py` (setuptools) con `py_modules=['stackvar']`, `version='3.1.0'` —
  **deriva de versión**: PyPI ya tiene `3.3.0` (publicado 2025-11-24 desde un
  estado no commiteado; el sdist contiene el mismo `stackvar.py`, un `setup.py`
  con `version='3.3.0'`, un `README` RST generado por pandoc, `setup.cfg` de
  egg_info y `stackvar.egg-info/` commiteado). El próximo release es `3.4.0`.
- **Bug de packaging**: `setup.py` hace `open('README')` pero el repo solo
  tiene `README.md` → `readme = "README.md"` en pyproject lo resuelve.
- **Pin desactualizado**: `install_requires=['pydantic<2']` (y
  `requirements.txt` = `pydantic<2`), pero el código soporta pydantic 1 **y** 2
  (commits 2024-08 "Fix pydantic dependency greater than 2"). La rama v2
  (`eval_type_lenient`) nunca se ejercita en producción porque el pin fuerza v1.
- pydantic se usa **solo** para evaluar forward refs en
  `_get_typed_annotation` (`stackvar.py` líneas 14-19 y 312-318), vía APIs
  privadas en ambos majors (`pydantic.typing.evaluate_forwardref` en v1,
  `pydantic._internal._typing_extra.eval_type_lenient` en v2).
- `stackvar.py` es un **módulo único** de 319 líneas. Sin sintaxis 3.10+ →
  `requires-python = ">=3.9"` es viable.
- Tests: `tests/` con 13 archivos pytest; cada uno define `test()` + bloque
  `if __name__ == '__main__'`. **Sin browser, sin red, sin servicios** — suite
  rapidísima. `pytest.ini` solo repite `python_files = test_*.py`, que ya es el
  default de pytest → redundante. `tests/__init__.py` existe (paquete).
  **Brecha de cobertura**: ningún test usa `from __future__ import
  annotations` ni anotaciones string → el path de forward-ref evaluation
  (`_get_typed_annotation`) no está cubierto.
- **No hay CI** (ni GitHub ni GitLab), no hay `CHANGELOG.md`, no hay
  `uv.lock`, no hay `build.sh`.
- Remoto: `gitlab.com/joaduo/stackvar`, rama `main`. El usuario va a pushear el
  repo a GitHub y mantener ambos remotos por un tiempo; GitLab CI queda para
  otro plan.
- `.gitignore` ya cubre `.venv`, `dist/`, `*.egg-info/`, `.pytest_cache/` →
  probablemente no requiera cambios (verificar en Fase 1).
- **Verificado localmente** (2026-12-19): la suite completa pasa con
  `pydantic>=2` (15 tests, pydantic 2.14.x) y también con anotaciones string
  (`from __future__ import annotations`) — la rama v2 funciona. pydantic
  2.14.4 tiene wheels para Python 3.14.9.
- **Verificado**: `uv_build` NO soporta módulos `.py` sueltos (exige
  `stackvar/__init__.py`) → el backend será setuptools.

## Decisiones tomadas

- **Versión**: `3.4.0` directo en `pyproject.toml`. Sin tags previos; el
  usuario publica a PyPI manualmente.
- **pydantic**: `pydantic>=2,<3`. Se simplifica `stackvar.py` a solo la rama v2
  (se elimina el version check y la rama v1). El bound `<3` es porque
  `eval_type_lenient` es API privada y podría cambiar en pydantic 3; la
  eliminación total de la dependencia queda para el plan de `4.0.0`.
- **Backend**: `setuptools>=77` con `py-modules` (PEP 621, sin `setup.py`).
  `uv_build` no soporta el layout de módulo único. Alternativa documentada:
  mover a `stackvar/__init__.py` y usar `uv_build` como xpathwebdriver —
  descartada por ahora para minimizar el diff. `uv build`/`uv publish` son
  agnósticos al backend → misma publicación.
- **Python mínimo**: `>=3.9`, classifiers 3.9–3.14. CI matrix completa.
- **Dev group** (PEP 735): `pytest>=8`.
- **Sin extras** (no hay dependencias opcionales).
- **pytest.ini**: eliminar; la config va a `[tool.pytest.ini_options]` en
  pyproject (`testpaths = ["tests"]`).
- **CI**: GitHub Actions `.github/workflows/tests.yml`, `on: push main +
  pull_request + workflow_dispatch`, matrix Python 3.9–3.14 con `uv`. Sin
  servicios externos. El workflow queda listo para cuando el repo exista en
  GitHub. GitLab CI (`.gitlab-ci.yml`) en plan separado.
- **Eliminados**: `setup.py`, `requirements.txt`, `pytest.ini`. Nuevos:
  `pyproject.toml`, `uv.lock`, `.github/workflows/tests.yml`, `build.sh`
  (estilo xpathwebdriver), `CHANGELOG.md`.
- **URLs**: `project.urls` y README apuntan a GitHub (donde corre el CI);
  GitLab queda como remoto espejo temporal.

## Fase 1 — pyproject.toml + packaging

- [ ] Crear `pyproject.toml`:

```toml
[build-system]
requires = ["setuptools>=77"]
build-backend = "setuptools.build_meta"

[project]
name = "stackvar"
version = "3.4.0"
description = "Dispatch function's parameters through the callstack omitting arguments on intermediary functions. (a.k.a.: stack variable)"
readme = "README.md"
requires-python = ">=3.9"
license = "MIT"
authors = [{name = "Joaquin Duo", email = "joaduo@gmail.com"}]
keywords = ["stack", "callstack", "variable", "parameter"]
classifiers = [
    "Development Status :: 4 - Beta",
    "Intended Audience :: Developers",
    "Operating System :: OS Independent",
    "Programming Language :: Python :: 3",
    "Programming Language :: Python :: 3.9",
    "Programming Language :: Python :: 3.10",
    "Programming Language :: Python :: 3.11",
    "Programming Language :: Python :: 3.12",
    "Programming Language :: Python :: 3.13",
    "Programming Language :: Python :: 3.14",
    "Topic :: Software Development :: Testing",
]

[project.urls]
Homepage = "https://github.com/joaduo/stackvar"
Issues = "https://github.com/joaduo/stackvar/issues"

[project.dependencies]
pydantic = ">=2,<3"

[dependency-groups]
dev = [
    "pytest>=8",
]

[tool.setuptools]
py-modules = ["stackvar"]

[tool.pytest.ini_options]
testpaths = ["tests"]
```

  - La descripción es larga (~130 chars) pero es la misma que ya está en
    PyPI 3.3.0 → mantener por continuidad.
  - `license = "MIT"` SPDX (PEP 639) requiere setuptools>=77 — cubierto.
  - Si más adelante se quiere `uv_build` por consistencia con xpathwebdriver:
    `git mv stackvar.py stackvar/__init__.py` + `[tool.uv.build-backend]
    module-root = "."`.

- [ ] `uv lock` y commitear `uv.lock` (resuelve pydantic 2.x + pytest).
- [ ] `uv sync` → crea `.venv` con deps.
- [ ] `uv build` → inspeccionar artefactos:
  - wheel contiene `stackvar.py` + dist-info; **no** `tests/`.
  - sdist contiene `stackvar.py`, `README.md`, `LICENSE`, `pyproject.toml`;
    **no** `tests/`, `*.egg-info/` ni `README` generado por pandoc.
- [ ] Smoke test: `uv venv /tmp/sv-venv && uv pip install --python
      /tmp/sv-venv/bin/python dist/*.whl && /tmp/sv-venv/bin/python -c "import
      stackvar; print(stackvar.send)"` y correr un send/receive mínimo.

## Fase 2 — pydantic v2 + tests

- [ ] `stackvar.py`: reemplazar las líneas 14-19 (version check + imports
      condicionales) por:

```python
from pydantic._internal._typing_extra import eval_type_lenient as evaluate_forwardref
```

      El call site en `_get_typed_annotation` queda igual
      (`evaluate_forwardref(annotation, globalns, globalns)`).

- [ ] Agregar `tests/test_string_annotations.py` con
      `from __future__ import annotations` al inicio — cubre por primera vez
      el path de evaluación de forward refs (hoy sin tests).
- [ ] `uv run pytest` → suite verde con pydantic 2.x (~15 tests + el nuevo).
- [ ] Verificar que `pip install stackvar` resuelva `pydantic>=2,<3` (ver
      smoke test de Fase 1).

## Fase 3 — GitHub Actions

- [ ] Crear `.github/workflows/tests.yml`:

```yaml
name: tests
on:
  push:
    branches: [main]
  pull_request:
  workflow_dispatch:

jobs:
  tests:
    runs-on: ubuntu-latest
    strategy:
      fail-fast: false
      matrix:
        python: ["3.9", "3.10", "3.11", "3.12", "3.13", "3.14"]
    steps:
      - uses: actions/checkout@v4   # o SHA pineado como xpathwebdriver
      - uses: astral-sh/setup-uv@v10   # o SHA pineado (xpathwebdriver usa SHA)
      - name: Install Python ${{ matrix.python }}
        run: uv python install ${{ matrix.python }}
      - name: Sync dependencies
        run: uv sync --locked --python ${{ matrix.python }}
      - name: Run tests
        run: uv run pytest -q
```

- [ ] Notas:
  - Rama `main` (default de GitLab; xpathwebdriver usa `master` pero aquí
    `main`).
  - Sin xvfb/browser/red/servicios — los tests son pytest puro.
  - El workflow solo correrá cuando el repo se pushee a GitHub; el usuario lo
    hará por su cuenta. GitLab CI (`.gitlab-ci.yml`) en plan separado.

## Fase 4 — Docs, build y release

- [ ] README:
  - [ ] "More docs": link `gitlab.com/joaduo/stackvar` →
        `https://github.com/joaduo/stackvar`.
  - [ ] "Disadvantages": actualizar la mención de pydantic → `pydantic>=2`
        (sigue siendo dependencia; su eliminación total → plan 4.0.0).
  - [ ] Installing: `pip install -U stackvar` sigue igual; opcional badge de
        versión PyPI.
- [ ] Crear `CHANGELOG.md` con entrada `3.4.0`. **Destacar**: el pin cambia
      de `pydantic<2` a `pydantic>=2,<3` — es el único cambio con impacto en
      usuarios (un entorno con pydantic 1 recibirá pydantic 2). Justificación:
      el código ya soportaba v2 desde 2024-08; el pin era un bug.
- [ ] Crear `build.sh` (copia de xpathwebdriver): `uv build` +
      `uvx twine check dist/*` + hint `uv publish`.
- [ ] Eliminar `setup.py`, `requirements.txt`, `pytest.ini`.
- [ ] `uv build` final + smoke test del wheel/sdist en venv limpio.
- [ ] Commits ordenados por fase; tag `v3.4.0` opcional (sin convención
      previa). Publicación a PyPI manual por el usuario (`uv publish`).
      Mantener remote GitLab; agregar GitHub cuando el usuario pushee.

## Riesgos / notas

- `eval_type_lenient` es API privada de pydantic 2 — mitigado con `<3`; la
  eliminación de pydantic en el plan 4.0.0 resuelve la fragilidad de raíz.
- `pydantic<2` → `pydantic>=2,<3` puede romper entornos que dependan de
  pydantic 1 — documentado en CHANGELOG; es intencional (el código ya
  soportaba v2).
- setuptools sdist: con `py-modules` explícito `tests/` no debería incluirse;
  el paso de inspección del wheel/sdist lo confirma.
- `uv.lock`: en Python 3.9 el resolver elegirá la última pydantic 2.x
  compatible (todas las recientes requieren >=3.9) — ok.
- Repo dual GitLab/GitHub temporal: URLs de `pyproject.toml`/README apuntan a
  GitHub (donde corre CI). Cuando se retire GitLab solo cambia el remoto.
- Si setuptools diera problemas con PEP 639 `license = "MIT"`, fallback:
  `license = {text = "MIT"}` o classifier `License :: OSI Approved :: MIT License`.

## Verificación final

- [ ] `uv lock && uv sync` limpio; `.venv/` creado.
- [ ] `uv run pytest` verde en local (macOS) con pydantic 2.x, incluyendo el
      nuevo test de anotaciones string.
- [ ] `uv build` produce sdist + wheel correctos (solo `stackvar.py`, sin
      tests, con `README.md`+`LICENSE`).
- [ ] Smoke test del wheel instalado: `import stackvar` + send/receive.
- [ ] CI verde en GitHub Actions con matrix 3.9–3.14 (cuando el repo exista
      en GH).
- [ ] `stackvar 3.4.0` publicado en PyPI por el usuario.
