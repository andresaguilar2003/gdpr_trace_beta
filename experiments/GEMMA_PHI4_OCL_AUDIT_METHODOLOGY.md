# Metodologia del Estudio de Auditoria OCL: Phi-4-mini y Gemma-4B

## Objetivo y alcance

Este documento describe la auditoria del catalogo preliminar de 41 reglas OCL
del proyecto. El objetivo es contrastar cada regla con el contrato oficial de
`app/specifications/activity_gdpr_mapping.py`, detectar defectos de forma,
fusiones seguras y brechas de cobertura, y aceptar cambios solo mediante
puertas deterministas verificables.

La comparacion vigente se encuentra en
`experiments/results_Transformer_OCL_comparison/` y es una comparacion
Transformer-a-Transformer: Phi-4-mini y Gemma-4B recibieron las mismas reglas,
el mismo prompt JSON por regla, el mismo mapeo oficial, la misma revision
dirigida y los mismos filtros deterministas.

El informe previo de `experiments/results_OCL_rules/` se conserva como
artefacto historico. Aunque estaba etiquetado como Phi-4, sus metadatos
registran `engine: heuristic` porque Phi-4-mini no estaba disponible entonces.
No se usa para atribuir resultados al modelo Phi-4.

La referencia que debe utilizarse en el articulo o en analisis posteriores es
`experiments/results_Transformer_OCL_comparison/`, no el informe historico.

## Entradas y controles comunes

Las dos ejecuciones reales comparten:

1. Las 41 reglas extraidas de `app/validation/rules.md` y del validador.
2. El vocabulario de `ActivityType`, `GDPREvent`, atributos contextuales y
   posiciones temporales del metamodelo GDPR.
3. El contrato oficial actividad--evidencia de
   `activity_gdpr_mapping.py`.
4. Un prompt estructurado por regla que exige JSON con una clasificacion
   `CORRECTA`, `MODIFICADA` o `FUSIONADA`.
5. Puertas deterministas: nombre del invariante, `context Trace`, parentesis
   balanceados, operador relacional temporal, preservacion de controles y
   validacion estatica de la transformacion propuesta.
6. Revision dirigida de defectos estaticos, duplicados exactos y controles
   oficiales sin cobertura.

El repositorio ejecuta el validador Python determinista, no un compilador OCL
generico. La tasa de ``compilacion'' reportada es una tasa de **validacion
estatica de forma OCL**. La preservacion de cobertura es una aproximacion
trazable de `beh(Phi_raw, G) = beh(Phi_cons, G)`, no una prueba formal completa
de equivalencia semantica.

## Ejecucion de Phi-4-mini

`experiments/code/audit_ocl_rules_phi4.py` ejecuta
`phi4-mini:latest` mediante Ollama. Cada regla se consulta por separado para
obtener una decision auditable y una medida de latencia.

1. Phi-4-mini recibe los metadatos de una regla, los controles GDPR admisibles
   y el esquema JSON restringido.
2. El resultado se valida: una decision no puede modificar el catalogo si no
   conserva los controles requeridos y no aporta OCL verificable.
3. La revision dirigida analiza los defectos mecanicamente demostrables y el
   duplicado exacto entre `DATA_DELETION_RETENTION_REQUIRED` y
   `DATA_DELETION_ERASE_REQUIRED`.
4. La puerta determinista corrige cuatro predicados temporales con operador
   relacional ausente y fusiona el duplicado en
   `MERGED_DATA_DELETION_ERASURE`.
5. Phi-4-mini examina los controles oficiales restantes y sus propuestas se
   materializan solo si pasan la validacion estatica.

Phi-4-mini devolvio 40 respuestas JSON validas de 41 solicitadas (97.56%).
La salida de `DATA_PROCESSING_MINIMISATION` no clasifico la regla solicitada;
el error se conserva en el JSON. El defecto de dicha regla se corrigio por la
puerta determinista, no se atribuye al modelo. La latencia total fue 150.385 s.

## Ejecucion de Gemma-4B

`experiments/code/audit_ocl_rules_gemma.py` ejecuta `gemma3:4b` mediante
Ollama bajo el mismo protocolo. Gemma recibio una consulta JSON por regla,
paso por la misma admision determinista y la misma revision de brechas.

Gemma devolvio 41 respuestas JSON validas de 41 (100%). Inicialmente fue
conservador y marco la mayoria de reglas como correctas. Tambien rechazo
proponer cuatro reparaciones temporales y una fusion exacta. Como esos cambios
eran mecanicamente verificables, las puertas deterministas los aplicaron y
registraron su procedencia; no se presentan como creatividad de Gemma. La
latencia total de la ejecucion fue 364.137 s.

## Resultados de las ejecuciones reales

| Indicador | Phi-4-mini | Gemma-4B |
| --- | ---: | ---: |
| Reglas iniciales | 41 | 41 |
| Decisiones JSON validas | 40/41 (97.56%) | 41/41 (100.00%) |
| Reglas finales, incluidas sugerencias | 43 | 44 |
| Ratio de compresion `CR` | -0.0488 | -0.0732 |
| Grupos de fusion | 1 | 1 |
| Reglas sugeridas | 3 | 4 |
| Validacion estatica | 100.00% | 100.00% |
| Cobertura del catalogo | 91.18% | 91.18% |
| Cobertura con candidatos | 100.00% | 100.00% |
| Latencia | 150.385 s | 364.137 s |

La tasa de completitud JSON debe interpretarse junto con la latencia:
Phi-4-mini fue mas rapido en este entorno, pero Gemma proporciono una salida
estructurada completa. Las tasas de validacion y cobertura iguales muestran
que las puertas deterministas normalizaron los cambios finalmente admitidos.

Los valores negativos de `CR` no representan una averia de la optimizacion.
El catalogo se expande porque se agregan controles oficiales sin cobertura. La
compresion debe leerse junto con cobertura, no de forma aislada.

## Reglas modificadas y fusionadas

Los dos catalogos finales contienen las mismas cuatro modificaciones y el
mismo grupo de fusion. Ademas, el OCL optimizado aceptado es identico en ambos
casos. La diferencia esta en la procedencia de la decision: Phi-4-mini la
propuso durante la revision dirigida; Gemma-4B mantuvo una respuesta
conservadora y la puerta determinista aplico el cambio al existir evidencia
mecanica suficiente.

| Tipo | Regla o grupo | Cambio aplicado | Phi-4-mini | Gemma-4B |
| --- | --- | --- | --- | --- |
| Modificada | `DATA_COLLECTION_CONSENT_REQUIRED` | Se explicita `g.order < e.order` para que `check_consent` preceda a `DATA_COLLECTION`. | Propuesta aceptada. | Correccion de puerta estatica; no propuesta por Gemma. |
| Modificada | `DATA_PROCESSING_MINIMISATION` | Se explicita `g.order < e.order` para que `minimisation_check` preceda al procesamiento. | Propuesta aceptada en revision dirigida. | Correccion de puerta estatica; no propuesta por Gemma. |
| Modificada | `DATA_ACCESS_CONTROL_REQUIRED` | Se explicita `g.order < e.order` para el control de acceso previo a datos sensibles. | Propuesta aceptada. | Correccion de puerta estatica; no propuesta por Gemma. |
| Modificada | `USER_RIGHT_RESTRICTION_COMPLIANCE` | Se hacen explicitas las relaciones de orden para identidad, restriccion y respuesta. | Propuesta aceptada. | Correccion de puerta estatica; no propuesta por Gemma. |
| Fusionada | `MERGED_DATA_DELETION_ERASURE` | Fusion de `DATA_DELETION_RETENTION_REQUIRED` y `DATA_DELETION_ERASE_REQUIRED`, cuyos cuerpos preliminares eran identicos. | Fusion propuesta y aceptada. | Fusion aplicada por puerta de duplicado exacto; no propuesta por Gemma. |

Por tanto, los resultados no indican que los modelos hayan seleccionado dos
conjuntos distintos de correcciones finales. Indican que Phi-4-mini identifico
los cinco casos de forma util dentro del protocolo, mientras que Gemma-4B fue
mas conservador; la capa determinista garantizo que ambos catalogos aceptasen
solo el mismo conjunto verificable de transformaciones.

### Reglas sugeridas para brechas de cobertura

Las propuestas de cobertura no son exactamente iguales, aunque tres cubren las
mismas obligaciones del mapeo oficial:

| Obligacion cubierta | Phi-4-mini | Gemma-4B | Relacion |
| --- | --- | --- | --- |
| `record_purpose` antes de `DATA_COLLECTION` | `RECORDPURPOSEBEFOREDATACOLLECTION` | `DATACOLLECTION_RECORDPURPOSE` | Misma obligacion; distinto identificador. |
| `record_retention_period` antes de `DATA_DELETION` | `GDPR_RECORDRETENTIONCOMPLIANCE` | `VALIDATE_DATA_DELETION_RETENTION` | Misma obligacion; distinto identificador. |
| `verify_restriction_lift_conditions` antes de `USER_RIGHT_REQUEST` | `VERIFYRESTRICTIONLIFTBEFOREREQUEST` | `VERIFY_RESTRICTION_LIFT_CONDITIONS` | Misma obligacion; distinto identificador. |
| `mark_data_as_restricted` despues de una solicitud de restriccion | No se propone una regla separada. | `USER_RIGHT_REQUEST_RESTRICTED` | Exclusiva de Gemma; Phi-4 ya la cubre dentro de la regla modificada `USER_RIGHT_RESTRICTION_COMPLIANCE`. |

Esta diferencia explica que Phi-4-mini necesite tres sugerencias y Gemma-4B
cuatro, manteniendo ambos 100% de cobertura candidata. No es una discrepancia
normativa: es una diferencia de granularidad entre una regla compuesta y una
invariante dedicada.

## Limites de la comparacion

El estudio permite comparar completitud de salida estructurada, latencia,
propuestas aceptadas, compresion, cobertura y validez estatica bajo el mismo
protocolo. No demuestra una superioridad semantica general de un modelo: las
correcciones y fusiones admitidas son gobernadas por las mismas reglas
deterministas, y las latencias dependen del hardware, del estado de carga de
Ollama y de la configuracion CPU/GPU local.

## Reproducibilidad

Las ejecuciones se reproducen desde la raiz del repositorio. Es necesario que
Ollama este activo y que los modelos `phi4-mini:latest` y `gemma3:4b` esten
disponibles localmente.

```powershell
.\.venv\Scripts\python.exe experiments\code\audit_ocl_rules_phi4.py `
  --backend ollama --ollama-model phi4-mini:latest --max-new-tokens 120

.\.venv\Scripts\python.exe experiments\code\audit_ocl_rules_gemma.py `
  --backend ollama --ollama-model gemma3:4b --max-new-tokens 120
```

Para regenerar solamente las visualizaciones y la tabla comparativa Phi-4 vs.
Gemma, sin ejecutar inferencia de nuevo:

```powershell
.\.venv\Scripts\python.exe experiments\code\audit_ocl_rules_phi4.py --render-only
```

## Artefactos relacionados

- `experiments/code/audit_ocl_rules_phi4.py`: ejecucion real Phi-4-mini.
- `experiments/code/audit_ocl_rules_gemma.py`: ejecucion real Gemma-4B.
- `experiments/results_Phi4_OCL_rules/Phi4_OCL_Rules_Optimization_Report.pdf`:
  informe individual de Phi-4-mini.
- `experiments/results_Gemma_OCL_rules/Gemma_OCL_Rules_Optimization_Report.pdf`:
  informe individual de Gemma-4B.
- `experiments/results_Transformer_OCL_comparison/Phi4_vs_Gemma_Comparison_Report.pdf`:
  comparacion visual y tabular de las dos ejecuciones reales.
