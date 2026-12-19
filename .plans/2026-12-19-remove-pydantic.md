# Plan: Eliminar pydantic — `stackvar` standalone (release 4.0.0)

Fecha: 2026-12-19
Estado: implementado (3 commits en main; publicación a PyPI pendiente —
la hará el usuario manualmente). Verificado localmente: 16 tests verdes
en Python 3.9, 3.12 y 3.14; wheel instala solo `stackvar` (sin
Requires-Dist); smoke test funcional + edge cases (anotación
doble-comillada resuelve, no resoluble → TypeError igual que antes).

Notas de implementación:
- `3.4.0` ya estaba publicada en PyPI al ejecutar → 4.0.0 quedó como
  release limpio encima; CHANGELOG de 3.4.0 marcado con fecha.
- El smoke test de anotación no resoluble crashea en **decoración**
  (`get_stack_variables` → `issubclass`), no en la llamada — mismo
  comportamiento que con pydantic, verificado.

Quitar la única dependencia externa (`pydantic`) reemplazando la evaluación
de forward references por stdlib, convirtiendo `stackvar` en un paquete
**zero-dependency**. Segundo paso del plan de modernización
(`.plans/2026-12-19-modernization.md`), que fijó `pydantic>=2` como medida
transitoria.

## Estado actual (hallazgos)

- `stackvar.py` usa pydantic **solo** para `evaluate_forwardref`
  (`eval_type_lenient` de `pydantic._internal._typing_extra`, API privada)
  en `_get_typed_annotation` — el import (línea 14) y una llamada
  (`evaluate_forwardref(annotation, globalns, globalns)`). Todo lo demás es
  stdlib (`collections`, `inspect`, `threading`, `uuid`, `functools`,
  `typing`).
- `pyproject.toml`: `dependencies = ["pydantic>=2,<3"]`, dev group = pytest.
  `uv.lock` arrastra `pydantic`, `pydantic-core`, `annotated-types`,
  `typing-inspection`.
- Versión en repo: `3.4.0` (commiteada, **sin publicar** — PyPI sigue en
  3.3.0). Este plan produce `4.0.0`.
- Tests: 16 verdes, incluyendo `test_string_annotations.py` (cubre el path
  de forward refs con `from __future__ import annotations`).
- **Python 3.14 (PEP 649/749)**: `inspect.signature` devuelve `str` para
  **todas** las anotaciones (lazy por defecto, con o sin
  `from __future__ import annotations`) → el path de evaluación corre en el
  100% de las funciones decoradas en 3.14. Verificado en 3.14.9:
  `x: Variable` → `'Variable'` (str); `y: "Variable"` → `"'Variable'"`
  (string doble-comillado, requiere doble evaluación).
- `eval_type_lenient` de pydantic envuelve el string en `ForwardRef` y lo
  evalúa recursivamente (`ForwardRef._evaluate` re-evalúa strings
  resultantes y convierte `None`→`NoneType`). Un `eval()` simple NO hace
  eso — hay que replicarlo.
- `inspect._empty` (API privada de inspect) se usa en `receive.wrapper` —
  `inspect.Parameter.empty` es el mismo objeto público.
- CI (`tests.yml`, matrix 3.9–3.14) y `build.sh` no requieren cambios
  estructurales.

## Decisiones tomadas

- **Reemplazo**: `eval()` stdlib sobre `param.annotation` cuando es `str`,
  con `globalns = call.__globals__` (igual que hoy). Reglas:
  - Loop mientras el resultado siga siendo `str` (cubre strings
    doble-comillados tipo `"'Variable'"`), con guard contra ciclos.
  - `None` → `type(None)` (igual que `ForwardRef._evaluate`).
  - `NameError` → devolver `ForwardRef(annotation)` sin resolver (mismo
    resultado que `eval_type_lenient`, que retorna el ForwardRef sin
    evaluar). Otros errores propagan, como hoy.
  - Anotaciones no-string pasan intactas.
  - Sin `localns` (igual que hoy: solo `__globals__`).
- **Versión**: `4.0.0` — remoción de dependencia + cambio de metadata es
  breaking para consumidores que dependían de pydantic transitivo.
  **Prerrequisito**: publicar `3.4.0` primero (ya está commiteada y
  verificada). Si el usuario decide no publicarla, consolidar: este
  release absorbería los cambios de 3.4.0 y el CHANGELOG se reestructura.
- **`requires-python`**: se mantiene `>=3.9` (sin deps ya no hay piso
  externo; 3.8 está EOL — no expandir soporte).
- **`inspect._empty` → `inspect.Parameter.empty`**: mismo objeto, API
  pública (limpieza menor del mismo espíritu).
- **Sin nuevos tests de framework**: los existentes cubren el path; el
  nuevo test de string annotations ya existe. Verificación extra en
  Python 3.14 local (donde TODO pasa por eval).
- **README/CHANGELOG**: quitar mención a pydantic en Disadvantages
  ("zero dependencies"), entrada 4.0.0 en CHANGELOG.
- **Fuera de alcance**: modernizar typing (`Dict`→`dict`, etc.) ni
  reformatear el archivo — diff mínimo.

## Fase 1 — Reemplazo del código

- [ ] En `stackvar.py`, eliminar el import de pydantic (línea 14) y
      reescribir `_get_typed_annotation` (~líneas 307-313):

```python
def _get_typed_annotation(param: inspect.Parameter, globalns: Dict[str, Any]) -> Any:
    # From FastAPI (MIT License)
    # https://github.com/tiangolo/fastapi/blob/0.105.0/fastapi/dependencies/utils.py#L31
    annotation = param.annotation
    if isinstance(annotation, str):
        seen = set()
        while isinstance(annotation, str) and annotation not in seen:
            seen.add(annotation)
            try:
                annotation = eval(annotation, globalns)
            except NameError:
                return ForwardRef(annotation)
            if annotation is None:
                annotation = type(None)
    return annotation
```

      - `eval` sobre anotaciones del propio código del usuario: mismo nivel
        de confianza que el intérprete (las anotaciones deferred se evalúan
        igual). No hace falta sanitizar.
      - `ForwardRef` ya está importado (línea 12).
      - Cambio de `inspect._empty` → `inspect.Parameter.empty` en
        `receive.wrapper` (línea ~114).

- [ ] `uv lock` (regenera sin pydantic) + `uv sync`.
- [ ] `uv run pytest` → 16 tests verdes en Python default (3.12).
- [ ] `uv run --python 3.14 pytest` → **crítico**: en 3.14 todas las
      anotaciones llegan como str → todo pasa por `eval`. Debe dar 16 verdes.
- [ ] `uv run --python 3.9 pytest` → sanity del piso (uv descarga el
      intérprete).

## Fase 2 — Packaging y docs

- [ ] `pyproject.toml`: `version = "4.0.0"`; eliminar `dependencies`
      (dejar la key vacía o quitarla — preferir quitarla y dejar el
      proyecto sin deps declaradas). `dev` group sigue = pytest.
- [ ] `uv lock` de nuevo tras el cambio de versión/deps.
- [ ] `uv build` → verificar METADATA del wheel **sin** `Requires-Dist`;
      `twine check` PASSED.
- [ ] README:
  - [ ] "Disadvantages": eliminar la bala de dependencias pydantic →
        destacar "zero dependencies".
  - [ ] Installing: sin cambios (`pip install -U stackvar`).
- [ ] `CHANGELOG.md`: entrada `## 4.0.0` — "Removed: pydantic
      dependency (stackvar is now zero-dependency)". Si 3.4.0 se publicó,
      dejar su entrada; si no, consolidar.
- [ ] `build.sh`: sin cambios (ya es `uv build` + `twine check` + hint).

## Fase 3 — Verificación y release

- [ ] Smoke test del wheel en venv limpio **sin pydantic instalado**:
      `uv venv /tmp/sv4-venv && uv pip install --python
      /tmp/sv4-venv/bin/python dist/*.whl` → verificar que NO se instaló
      pydantic (`uv pip list`) y que send/receive funciona.
- [ ] Test extra manual: función con `y: "Variable"` (doble-comillado) y
      anotación no resoluble → mismo comportamiento que antes
      (`TypeError` por `issubclass`, no crash nuevo).
- [ ] Commits por fase. Tag `v4.0.0` opcional.
- [ ] Publicación manual a PyPI por el usuario (`uv publish dist/*`).

## Riesgos / notas

- **Semántica de `eval` vs `ForwardRef._evaluate`**: cubiertos `None`→
  `NoneType`, strings anidados (loop), `NameError`→ForwardRef. Casos
  patológicos (anotación que evalúa a no-tipo, refs cíclicas) ya crasheaban
  hoy vía `issubclass` → comportamiento equivalente.
- **3.14 evalúa todo como str**: aumenta la superficie del path nuevo —
  mitigado corriendo la suite en 3.14 local antes de commitear (Fase 1).
- **`eval` no tiene `localns`**: métodos de clase cuyas anotaciones string
  referencian atributos de clase → `NameError` → ForwardRef → `TypeError`
  en `issubclass`. Idéntico a hoy (pydantic tampoco recibía localns).
- **Usuarios que importaban pydantic "gratis"** vía stackvar: edge case
  improbable; documentado en CHANGELOG.
- **`uv.lock`**: al quitar deps el lock se achica (~pydantic-core es el
  paquete más pesado del árbol). Sin riesgo.
- **Orden de releases**: 3.4.0 debe publicarse antes que 4.0.0 (o
  consolidarse) — PyPI no permite reutilizar versiones y el CHANGELOG debe
  reflejar la historia real.

## Verificación final

- [ ] `uv.lock` sin pydantic ni paquetes de pydantic.
- [ ] `uv run pytest` verde en 3.9, 3.12 y 3.14.
- [ ] Wheel METADATA sin `Requires-Dist`; instalación en venv limpio no
      trae pydantic.
- [ ] `twine check` PASSED; sdist/wheel sin `tests/`.
- [ ] `stackvar 4.0.0` publicado en PyPI por el usuario.
