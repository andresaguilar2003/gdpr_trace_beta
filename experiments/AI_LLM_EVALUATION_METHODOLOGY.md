# Metodología técnica del benchmark de inferencia GDPR

## 1. Propósito, alcance y trazabilidad

Este documento especifica la metodología del experimento comparativo reportado en [Executive_Experiment_Report.pdf](results_LLM/Executive_Experiment_Report.pdf). El experimento compara cuatro implementaciones de IA para dos pasos semánticos previos a la validación determinista de cumplimiento:

1. **Inferencia de contexto GDPR** (`context`), que propone los atributos globales de un `ProcessingContext`.
2. **Tipado de actividades** (`activity_type`), que asigna a cada etiqueta operacional un valor del vocabulario cerrado `ActivityType` de $MM_{\mathit{GDPR}}$.

El benchmark no delega el veredicto jurídico final en un modelo de lenguaje. Sus predicciones constituyen propuestas de enriquecimiento; las reglas OCL y el validador determinista siguen siendo la fuente de diagnósticos de cumplimiento reproducibles.

La implementación ejecutable se encuentra en [evaluate_models.py](code/evaluate_models.py). Los adaptadores de inferencia están en [`app/services/`](../app/services/) y [`app/services/ai/`](../app/services/ai/). Las salidas auditables son `metrics_summary.csv`, `inference_timing.csv`, los CSV de predicciones, los informes de clasificación, las matrices de confusión y el PDF en `experiments/results_LLM/`.

## 2. Corpus, unidades de evaluación y referencia esperada

El procedimiento lee directamente logs XES reales de `data/input/` mediante PM4Py. La ejecución que alimenta el informe usa un máximo de 250 trazas por log:

| Dataset | Dominio | Trazas procesadas | Etiquetas operacionales observadas |
| --- | --- | ---: | ---: |
| Sepsis Cases | Atención sanitaria | 250 | 16 |
| BPI Challenge 2017 | Solicitud y concesión de crédito | 250 | 23 |

Para cada log se crean perfiles por actividad con el nombre de actividad y los atributos presentes en al menos el 50% de sus apariciones; si no existe ninguno, se conservan los cinco atributos más frecuentes. El conjunto de referencia del experimento contiene 37 actividades etiquetadas en total (16 de Sepsis y 21 de BPI) y 11 campos de contexto por dataset (22 decisiones de contexto).

La referencia esperada se declara explícitamente en `DATASETS` dentro de `evaluate_models.py`. Para Sepsis se espera, entre otros valores, dominio sanitario, datos de salud, sujeto paciente y base `legal_obligation`; para BPI se espera dominio bancario, datos estándar, sujeto cliente y base `contract`. Esta referencia es un *gold standard* de evaluación controlado y no una afirmación de que el XES original contenga por sí mismo todos esos atributos regulatorios.

### 2.1 Task 1: inferencia de `ProcessingContext`

Cada modelo recibe un resumen del log y propone los campos:

`purpose`, `legal_basis`, `data_category`, `data_subject_type`, `processing_operation`, `retention_period`, `processing_domain`, `has_third_party_recipients`, `international_transfer`, `transfer_safeguard` y `consent_status`.

Antes de evaluar, los valores se normalizan a minúsculas y a la representación interna esperada. El comparador permite equivalencias de dominio mediante un diccionario de palabras clave; por ejemplo, una predicción de `medical`, `hospital` o `clinic` puede satisfacer el valor esperado `healthcare` cuando procede. Ello evita penalizar diferencias puramente superficiales, pero no convierte una predicción legalmente distinta en correcta.

La métrica de contexto se calcula sobre una etiqueta de impacto por campo:

- `0_COMPLIANT`: el valor es exacto o satisface una equivalencia semántica admitida.
- `1_VIOLATION`: el valor es erróneo en un campo crítico (`legal_basis`, `data_category`, `processing_domain`, `data_subject_type`), desconocido o resultante de una excepción.
- `2_WARNING`: discrepancia no crítica que requiere revisión.

Por tanto, las métricas de `context` cuantifican la adecuación de los campos propuestos al contexto de referencia y su impacto de conformidad; no son una clasificación libre de frases de contexto. En la ejecución actual los 22 objetivos de referencia corresponden a `0_COMPLIANT`. Esta distribución explica que las medidas macro sean más conservadoras que las ponderadas cuando un modelo genera incumplimientos o advertencias.

### 2.2 Task 2: tipado de `ActivityType`

Cada perfil operacional se clasifica en el vocabulario cerrado del metamodelo:

`CASE_START`, `DATA_COLLECTION`, `DATA_ACCESS`, `DATA_PROCESSING`, `AUTOMATED_DECISION`, `DATA_TRANSFER`, `STORAGE_MANAGEMENT`, `USER_RIGHT_REQUEST`, `DATA_DELETION`, `GDPR_COMPLIANCE`, `CASE_END` y `OTHER`.

La salida se normaliza tanto si el adaptador devuelve el valor de la enumeración como si devuelve su nombre. Una etiqueta ajena al catálogo no se acepta como un tipo GDPR válido. La evaluación compara el tipo normalizado contra la referencia de actividad configurada para cada dataset.

## 3. Arquitectura de inferencia por modelo

### 3.1 Phi-3: generación instruida y JSON textual

Phi-3 se invoca localmente mediante Ollama (`phi3:latest`) a través de `LLMClient`. El cliente usa `temperature=0` y `num_predict=512`, de modo que la inferencia es determinista respecto del servicio y de su estado de ejecución. Es un enfoque generativo: recibe una instrucción completa, produce texto y el sistema extrae el primer objeto JSON balanceado antes de limpiarlo y deserializarlo.

Para contexto, Phi-3 recibe el inventario de actividades, las veinte más frecuentes, el inventario de atributos y los veinte más frecuentes. Para actividades, recibe el contexto inferido, la lista de nombres y los atributos globales; la instrucción incluye definiciones de las categorías y un ejemplo de tres actividades. Es, por tanto, una estrategia principalmente *zero-shot instruction-following* con una demostración compacta para el tipado, no un ajuste fino supervisado realizado dentro del benchmark.

La estructura JSON se impone mediante el prompt y el parser local. No debe describirse como un mecanismo de `JSON Schema` validado por el proveedor de inferencia: el transporte de Ollama devuelve texto y la garantía práctica procede de la instrucción, de la extracción de llaves equilibradas y de la normalización posterior. Ante una respuesta de actividad incompleta, el adaptador heredado completa los perfiles ausentes con `OTHER`; este comportamiento se conserva para medir de manera transparente la robustez del baseline generativo.

### 3.2 RoBERTa: clasificación NLI de vocabulario cerrado

RoBERTa emplea `FacebookAI/roberta-large-mnli` mediante el *pipeline* `zero-shot-classification` de Transformers. Aunque RoBERTa es un modelo de lenguaje enmascarado, en este experimento se utiliza su cabeza entrenada para inferencia de lenguaje natural (NLI): el texto del log se contrasta con cada etiqueta candidata y se selecciona la de mayor puntuación de entailment.

El adaptador `RobertaTraceContextInferer` combina candidatos cerrados con salvaguardas léxicas deterministas para datos de salud, base legal, sujeto y retención. `RobertaActivityClassifier` aplica primero heurísticas de alta precisión para etiquetas operacionales conocidas y, cuando no bastan, evalúa el texto contra el catálogo de `ActivityType`. La etiqueta textual ganadora se traduce con `ACTIVITY_MAP` a una enumeración real, por lo que los logits del modelo nunca se interpretan como índices ordinales de tipos GDPR.

### 3.3 DeBERTa-v3-small: NLI compacto con el mismo contrato semántico

DeBERTa se integra con el checkpoint NLI `mrm8488/deberta-v3-small-finetuned-mnli`, correspondiente a la familia DeBERTa-v3-small. Se usa `HuggingFaceZeroShotClient`, que crea un *pipeline* de clasificación zero-shot sobre GPU cuando está disponible y CPU en caso contrario. Se requiere `sentencepiece` y `protobuf` para su tokenizador.

`DebertaTraceContextInferer` reutiliza el esquema, los candidatos y las guardas deterministas del inferidor RoBERTa, sustituyendo exclusivamente el motor NLI. `DebertaActivityClassifier` hereda el clasificador NLI común, conserva las heurísticas de actividad de RoBERTa y restringe candidatos semánticamente imposibles antes de puntuar. Por ejemplo, `user right request` se excluye si el texto no contiene indicadores de derechos, y `GDPR compliance` se excluye si no hay indicadores de consentimiento, base legal, aviso, retención o cumplimiento.

### 3.4 ELECTRA-small: NLI compacto y control de afinidad de etiquetas

ELECTRA se integra mediante `pszemraj/electra-small-discriminator-zeroshot-v1.1`, un checkpoint NLI de la familia ELECTRA-small. No se utiliza el discriminador base sin una cabeza adecuada, porque sus salidas no proporcionan una correspondencia fiable con las clases del dominio.

`ElectraTraceContextInferer` y `ElectraActivityClassifier` usan el mismo contrato de entrada y el mismo mapa cerrado que DeBERTa. El *pipeline* de Transformers calcula internamente los logits NLI, normaliza las puntuaciones de las hipótesis candidatas y devuelve la etiqueta de mayor afinidad. El código valida que esa etiqueta pertenezca al conjunto candidato y después la convierte mediante `ACTIVITY_MAP`; evita, por diseño, asociar directamente el índice de un logit con una etiqueta GDPR. El filtrado previo de candidatos reduce las asignaciones espurias de actividades genéricas a `USER_RIGHT_REQUEST` o `GDPR_COMPLIANCE`.

### 3.5 Manejo de errores, memoria y repetibilidad

Cada inferencia de modelo queda envuelta por `safe_run`. Las excepciones generan `traceback.print_exc()` y un registro de error trazable; no se silencian sustituyéndolas por una predicción aparentemente válida. Los modelos Hugging Face se liberan tras su evaluación y se vacía la caché CUDA cuando procede, una precaución relevante para GPU con memoria limitada.

El script conserva resultados completos de modelos previamente ejecutados si existen predicciones, F2, tiempos y firmas de implementación compatibles para ambas tareas. Esta caché permite, por ejemplo, repetir solamente DeBERTa y ELECTRA con `--models deberta,electra` sin recalcular Phi-3 y RoBERTa. La caché no altera los datos originales y queda declarada en `evaluation_results.json`.

## 4. Plantillas de entrada e instrucciones

### 4.1 Prompt de contexto para Phi-3

La plantilla efectiva se construye en `TraceContextInferer.infer_dataset_context_with_phi3`. Su estructura es la siguiente; los marcadores se sustituyen por estadísticas extraídas del XES:

```text
You are an expert in GDPR and business process analysis.

Infer the GDPR processing context of a dataset of event log traces.
...
Activities observed:
{activities}

Most frequent activities:
{top_activities}

Attributes observed:
{attributes}

DATA CATEGORY TYPES:
STANDARD, SPECIAL, HEALTH, BIOMETRIC, GENETIC, CHILDREN,
VULNERABLE, PROFILING, INTERNATIONAL_TRANSFER, RESEARCH

Return ONLY JSON.
{
  "purpose": "",
  "legal_basis": "",
  "data_category": "standard",
  "data_subject_type": "",
  "processing_operation": "",
  "retention_period": "",
  "processing_domain": "",
  "has_third_party_recipients": false,
  "international_transfer": "none",
  "transfer_safeguard": "none",
  "consent_status": "not_needed"
}
```

### 4.2 Prompt de tipado para Phi-3

El tipado usa una instrucción de dominio acompañada de definiciones operacionales y de una demostración mínima:

```text
You are an expert in GDPR process analysis and process mining.
Your task is to classify activities of an event log into GDPR ActivityTypes.

DATASET CONTEXT
{context_text}

ACTIVITIES & ATTRIBUTES
Activities to classify: {activity_names}
Global attributes observed in this process: {attributes_json}

DATA_COLLECTION: Primary entry point ...
DATA_PROCESSING: ... evaluate, diagnose, treat, or calculate.
AUTOMATED_DECISION: ... final decision.
...
Return ONLY JSON
{"activities": [{"name":"activity name", "type":"ActivityType",
                 "reasoning":"brief 5-word explanation"}]}

Ensure the JSON is syntactically correct and complete.
Do NOT include markdown code blocks. Every input activity MUST be present.
```

La plantilla añade el principio de persistencia para que un cierre o alta no se confunda automáticamente con borrado de datos. La única demostración incluida establece `User Registration -> DATA_COLLECTION`, `Blood Test -> DATA_PROCESSING` y `Loan Approval -> AUTOMATED_DECISION`.

### 4.3 Plantillas discriminativas para RoBERTa, DeBERTa y ELECTRA

Los modelos discriminativos no producen JSON libre. Reciben un resumen de contexto del estilo:

```text
Activities: {top_40_activity_names}. Attributes: {top_40_attribute_names}.
```

El resumen se prueba frente a conjuntos cerrados de etiquetas mediante hipótesis específicas:

```text
This event log belongs to the {} domain.
The GDPR legal basis is {}.
The data category is {}.
```

Para una actividad, el texto normalizado es:

```text
Dataset context: {context_or_unknown}.
Activity name: {name}.
Observed attributes: {json_attribute_names}.
```

y se contrasta con los candidatos de `ActivityType` usando:

```text
This activity is an example of {}.
```

Si procede clasificar el subtipo de una solicitud de derecho, se usa la hipótesis `This user rights request is about {}.` sobre un vocabulario separado de acceso, rectificación, supresión, restricción, portabilidad, oposición, revisión de decisión automatizada, información y desconocido.

### 4.4 Controles contra alucinación y ambigüedad

Los mecanismos de control son complementarios:

- **Vocabulario cerrado:** los clasificadores NLI sólo pueden devolver etiquetas candidatas permitidas y se valida su pertenencia antes del mapeo al metamodelo.
- **Guardas de dominio:** indicadores como `sepsis`, `patient`, `CRP` o `loan`, `offer`, `application` evitan que una clasificación NLI contradiga señales inequívocas de salud o banca.
- **Salida estructurada y parser defensivo:** Phi-3 recibe un contrato JSON, se extrae el objeto balanceado y se limpia antes de su uso; los campos se normalizan con alias y palabras clave controladas.
- **Errores visibles:** una excepción se registra con *stack trace* y se convierte en impacto `1_VIOLATION` para el cálculo, en vez de ser aceptada como una respuesta semántica.

El modelo `Context` usado por el benchmark no genera actualmente un atributo explícito `resolutionStatus` con valores `MISSING` o `UNCERTAIN`. Un valor `unknown`, vacío o con error sí se trata como fallo crítico en la evaluación. Si se incorpora `resolutionStatus` al metamodelo y a la referencia futura, deberán añadirse esos valores al esquema de Phi-3, al conjunto de candidatos NLI y al comparador de contexto; no es correcto afirmar que dicha distinción ya sea una salida modelada por la ejecución actual.

## 5. Métricas y justificación formal

Sea $N$ el número de unidades evaluadas, $y_i$ el valor de referencia y $\hat{y}_i$ la predicción. Para cada clase se emplean precisión $P = TP/(TP+FP)$ y exhaustividad $R = TP/(TP+FN)$, con división segura cuando un denominador es cero.

### 5.1 Accuracy

La exactitud mide la proporción de predicciones correctas:

$$
\mathrm{Accuracy} = \frac{1}{N}\sum_{i=1}^{N}\mathbf{1}(y_i = \hat{y}_i).
$$

Es una lectura directa de aciertos globales. Debe interpretarse junto a medidas por clase cuando el soporte es desigual, como sucede en `DATA_PROCESSING` frente a tipos infrecuentes.

### 5.2 F1 macro y F1 weighted

Para cada clase $c$, el F1 es:

$$
F1_c = 2\,\frac{P_cR_c}{P_c+R_c}.
$$

`F1 Macro` es la media no ponderada de $F1_c$ sobre las clases. Cada clase tiene el mismo peso, por lo que evidencia una pérdida de capacidad en clases minoritarias o ausentes. `F1 Weighted` pondera cada $F1_c$ por el soporte de la clase en la referencia, por lo que describe mejor el comportamiento esperado sobre la distribución concreta de los logs evaluados. Ambos valores se exportan junto a sus análogos micro de precisión, recall y F1.

### 5.3 F2 macro y F2 weighted

El experimento incorpora $F_\beta$ con $\beta=2$:

$$
F_2 = (1 + 2^2) \cdot \frac{\mathrm{Precision}\cdot\mathrm{Recall}}
{(2^2\cdot\mathrm{Precision}) + \mathrm{Recall}}
= 5\cdot\frac{\mathrm{Precision}\cdot\mathrm{Recall}}
{4\cdot\mathrm{Precision}+\mathrm{Recall}}.
$$

`F2 Macro` promedia ese valor sin ponderar clases y `F2 Weighted` lo pondera por soporte. El factor cuatro aplicado al recall hace explícita una preferencia metodológica relevante para RGPD: omitir un hecho, categoría o riesgo GDPR verdaderamente presente (*false negative*) puede impedir que se active una obligación o una verificación; una advertencia redundante (*false positive*) suele poder ser revisada posteriormente por un operador. F2 no reemplaza a F1 ni a la validación OCL; aporta una lectura más sensible a la cobertura del enriquecimiento.

### 5.4 Mean ms: coste de inferencia

Para cada combinación de dataset, modelo y tarea, se mide una invocación de inferencia por lote y se repite diez veces. Se calcula:

$$
\overline{t}_{ms} = \frac{1}{10}\sum_{k=1}^{10} t_k,
$$

donde $t_k$ es tiempo de pared en milisegundos. La carga, descarga y deserialización inicial del modelo se realizan fuera del bloque temporizado; se sincroniza el acelerador cuando corresponde. Para `context`, una invocación infiere todos los campos del contexto de un dataset; para `activity_type`, procesa todos los perfiles etiquetados de ese dataset. La tabla agregada promedia los dos lotes de dataset. Por ello `Mean ms` no representa el coste de un único evento individual y no debe usarse como tal.

## 6. Lectura de la ejecución incluida en el informe

La siguiente tabla resume los valores de `metrics_summary.csv` usados para regenerar el informe. Los tiempos son medias agregadas por tarea y dataset, en milisegundos.

| Tarea | Modelo | Accuracy | F1 macro | F2 macro | F1 weighted | F2 weighted | Mean ms |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Contexto | Phi-3 | 0.727 | 0.281 | 0.256 | 0.842 | 0.769 | 13,846.79 |
| Contexto | RoBERTa | 0.909 | 0.476 | 0.463 | 0.952 | 0.926 | 7,200.71 |
| Contexto | DeBERTa-v3-small | 0.909 | 0.476 | 0.463 | 0.952 | 0.926 | 1,561.21 |
| Contexto | ELECTRA-small | 0.818 | 0.300 | 0.283 | 0.900 | 0.849 | 2,720.01 |
| Actividades | Phi-3 | 0.595 | 0.501 | 0.514 | 0.462 | 0.529 | 24,593.44 |
| Actividades | RoBERTa | 0.892 | 0.742 | 0.750 | 0.915 | 0.898 | 1,689.73 |
| Actividades | DeBERTa-v3-small | 0.892 | 0.840 | 0.877 | 0.904 | 0.893 | 568.75 |
| Actividades | ELECTRA-small | 0.892 | 0.896 | 0.906 | 0.897 | 0.892 | 942.77 |

Estos resultados caracterizan la implementación, los candidatos, las guardas de dominio y los logs evaluados; no constituyen una comparación universal de las familias de modelos. En particular, los resultados de los clasificadores compactos se benefician deliberadamente de un espacio de salida cerrado y de heurísticas que forman parte del pipeline de enriquecimiento. La comparación es útil para seleccionar una arquitectura operativa dentro de este framework, no para inferir superioridad general fuera de esta configuración.

## 7. Reproducción y artefactos

Desde la raíz del repositorio:

```powershell
# Instalar dependencias, incluidas protobuf y sentencepiece para DeBERTa.
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt

# Ejecutar los cuatro modelos; una caché válida evita repeticiones innecesarias.
.\.venv\Scripts\python.exe experiments\code\evaluate_models.py

# Evaluar exclusivamente los adaptadores NLI actualizados.
.\.venv\Scripts\python.exe experiments\code\evaluate_models.py --models deberta,electra

# Ejecutar sólo los modelos sin artefactos de caché completos.
.\.venv\Scripts\python.exe experiments\code\evaluate_models.py --only-missing
```

Los siguientes artefactos permiten auditar o reutilizar los resultados:

- `experiments/results_LLM/metrics_summary.csv`: métricas agregadas por modelo y tarea.
- `experiments/results_LLM/inference_timing.csv`: diez observaciones temporales por lote, modelo, tarea y dataset.
- `experiments/results_LLM/context_predictions.csv` y `activity_predictions.csv`: referencia, predicción y valores de contexto aceptables para cada unidad.
- `experiments/results_LLM/evaluation_results.json`: metadatos de modelos, checkpoints, caché, errores y reportes de clasificación serializados.
- `experiments/results_LLM/*_classification_report.txt`, `*_confusion_matrix.png` y gráficos comparativos: material de diagnóstico y de publicación.
- `experiments/results_LLM/Executive_Experiment_Report.pdf`: consolidado ejecutivo de la ejecución.

Una repetición experimental debe registrar la versión del código, el dispositivo seleccionado (`--hf-device`), el valor de `--max-traces`, el número de repeticiones temporales y el estado de caché. Si se cambia el checkpoint, la referencia o las guardas de normalización, deben invalidarse los artefactos afectados y regenerarse todas las métricas comparables.
