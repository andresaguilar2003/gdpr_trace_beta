# GDPR Trace Compliance Framework

> A model-driven and LLM-assisted framework for enriching process-mining event
> logs with GDPR semantics and validating compliance evidence through
> deterministic rules and OCL-inspired constraints.

## Overview

The **GDPR Trace Compliance Framework** bridges Process Mining, Model-Driven
Engineering (MDE), and GDPR compliance analysis. It transforms operational
event logs into GDPR-aware traces by making the regulatory meaning that is
normally absent from XES data explicit: processing purposes, legal bases,
special categories of personal data, data-subject roles, retention obligations,
and evidence of compliance controls.

The repository contains a desktop application and a reproducible experimental
suite. Together, they support the following end-to-end workflow:

```text
XES event log
    -> trace and process extraction
    -> activity typing and ProcessingContext inference
    -> insertion of GDPR evidence events
    -> deterministic OCL-style validation
    -> mutation-based compliance testing and reports
```

The framework has been exercised on healthcare and financial process-mining
logs. It is designed to keep the boundary between AI assistance and compliance
verification explicit: language models can propose semantic annotations, while
the final compliance diagnostics are produced by deterministic validation.

## Key Capabilities

| Area | Capability |
| --- | --- |
| Event-log processing | Imports `.xes` and `.xes.gz` logs through PM4Py and preserves trace, event, timestamp, resource, and attribute information. |
| GDPR-aware enrichment | Infers and represents `ProcessingContext`, `ActivityType`, GDPR roles, legal basis, purpose, data category, safeguards, transfers, and retention information. |
| Evidence materialisation | Inserts explicit GDPR control events such as legal-basis verification, privacy notice, minimisation, access control, retention, erasure, and data-subject-right evidence. |
| Deterministic validation | Evaluates enriched traces with reproducible, inspectable GDPR constraints implemented by the deterministic validator. |
| Mutation testing | Injects structural, temporal, and contextual faults to measure whether the catalogue detects compliance defects. |
| LLM experimentation | Benchmarks generative and discriminative models for context inference, activity typing, T5 validation, and OCL-rule auditing. |
| Audit reporting | Produces CSV, JSON, Markdown, charts, and executive PDF reports for experiments and OCL catalogue analysis. |

## Architecture

The project is organised around a layered architecture:

1. **Process layer.** PM4Py reads XES logs and provides an event-log
   representation. Internal builders translate it into domain traces and
   `OriginalEvent` instances.
2. **Semantic enrichment layer.** Activity labels are mapped to controlled
   `ActivityType` values, and AI-assisted services can infer a
   `ProcessingContext` for traces and events.
3. **Model-driven compliance layer.** The official activity-to-GDPR-evidence
   mapping activates `GDPREvent` instances representing required control
   evidence.
4. **Validation layer.** The deterministic validator checks existence,
   ordering, uniqueness, and contextual consistency of the enriched evidence.
5. **Evaluation layer.** Mutation operators, model benchmarks, and OCL audits
   assess coverage, robustness, performance, and traceability.

## Quick Start

### Requirements

- Python 3.10 or newer.
- A virtual environment is recommended.
- Optional: [Ollama](https://ollama.com/) for local generative-model
  experiments such as Phi-3, Phi-4-mini, and Gemma-4B.

Install the project dependencies:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements-ml.txt
```

### Run the Desktop Application

```powershell
.\.venv\Scripts\python.exe app\run_app.py
```

The application imports an XES log, enriches traces with GDPR context and
evidence, visualises the resulting process information, and runs deterministic
validation and mutation workflows.

### Run Selected Experiments

```powershell
# Context inference and activity-typing benchmark
.\.venv\Scripts\python.exe experiments\code\evaluate_models.py

# T5 validation benchmark
.\.venv\Scripts\python.exe experiments\code\evaluate_t5_validator.py

# OCL catalogue audit with Gemma-4B
.\.venv\Scripts\python.exe experiments\code\audit_ocl_rules_gemma.py --backend ollama

# OCL catalogue audit with Phi-4-mini
.\.venv\Scripts\python.exe experiments\code\audit_ocl_rules_phi4.py --backend ollama
```

The model-dependent experiments require the corresponding local model to be
available. Outputs are written to dedicated result folders under
`experiments/` and never overwrite the original input logs.

## Repository Structure

```text
gdpr_trace/
├── app/                         Main application source code
│   ├── controllers/             Import, enrichment, export, and workflow coordination
│   ├── models/                  Domain and GDPR context models
│   ├── mutations/               Mutation operators and registry
│   ├── services/                PM4Py, enrichment, AI, trace, and XES services
│   ├── specifications/          Activity-to-GDPR-evidence mapping
│   ├── ui/                      PySide6 desktop interface
│   └── validation/              Deterministic GDPR validator, rules, and fixtures
├── OCL_rules/                   Standalone OCL-rule catalogue and descriptions
├── experiments/                 Experimental code, reports, metrics, and methodology
│   ├── code/                    Benchmarking and OCL-audit scripts
│   ├── results_LLM/             Context and activity-typing model results
│   ├── results_Phi4_OCL_rules/  Executed Phi-4-mini OCL audit artefacts
│   ├── results_Gemma_OCL_rules/ Executed Gemma-4B OCL audit artefacts
│   └── results_Transformer_OCL_comparison/
│                                Comparable Phi-4-mini vs. Gemma-4B reports
├── data/                        Input and output event-log locations
└── requirements-ml.txt          Python and ML dependencies
```

## Core Components

### Application (`app/`)

The desktop application is built with PySide6. Its main flow supports:

- importing XES logs;
- semantic enrichment of process traces;
- GDPR context inference and activity typing;
- visual process exploration;
- deterministic compliance validation;
- controlled mutation injection and consolidated validation results.

PM4Py is the principal process-mining dependency. It reads and writes XES
logs, converts logs to event-log structures, and supports process metrics and
directly-follows graph analysis. For global XES metadata that is outside an
individual trace, selected services use Python's `xml.etree.ElementTree`.

### GDPR Specifications and Validation

`app/specifications/activity_gdpr_mapping.py` defines the official mapping
between controlled activity types and the GDPR evidence events that they
activate. The deterministic validator in
`app/validation/validators/gdpr_enrichment_validator.py` uses this contract to
check evidence existence, temporal ordering, contextual conditions, and
compliance diagnostics.

The project distinguishes between semantic assistance and final validation:

- AI services may propose a context or an activity type.
- The deterministic validator produces the compliance result.
- A model suggestion cannot silently weaken a rule or remove mandatory
  evidence from the official mapping.

### OCL Catalogue (`OCL_rules/`)

The standalone [OCL Rule Catalogue](OCL_rules/OCL_Rules_Catalog.md) documents
the GDPR validation rules independently of experiment outcomes. Rules identify
their GDPR motivation, expected evidence, and executable OCL-style form.

### Experiments (`experiments/`)

The experimental suite includes:

- **LLM/SLM benchmarking:** context inference and `ActivityType` classification
  with Phi-3, RoBERTa, DeBERTa-v3-small, and ELECTRA-small.
- **T5 validation study:** comparison of JSON-oriented and DSL-oriented GDPR
  validation representations.
- **OCL rule auditing:** audit, refinement, consolidation, and coverage
  analysis of preliminary OCL rules.
- **Transformer OCL comparison:** equivalent per-rule JSON audits with
  Phi-4-mini and Gemma-4B, followed by deterministic admission gates.

Experiment methodology and conclusions are documented in:

- [AI/LLM Evaluation Methodology](experiments/AI_LLM_EVALUATION_METHODOLOGY.md)
- [Phi-4-mini and Gemma-4B OCL Audit Methodology](experiments/GEMMA_PHI4_OCL_AUDIT_METHODOLOGY.md)

## Reproducibility Notes

- The deterministic validator and the activity-to-evidence mapping are the
  normative reference for compliance diagnostics.
- LLM outputs are treated as candidates and are checked before they influence
  an audit catalogue or an enriched trace.
- Generated reports record model backend, structured-output completion,
  latency, rule status, coverage, and validation indicators where applicable.
- The OCL audit reports distinguish static OCL-shape validation from a full
  generic OCL compilation proof.

## Datasets

Due to licensing terms (4TU General Terms of Use), copies of the original event
logs are not redistributed in this repository. You can download them directly
from their official sources using their DOIs:

- **Sepsis Cases - Event Log:** Mannhardt, Felix (2016): *Sepsis Cases - Event
  Log*. Version 1. 4TU.ResearchData. dataset.
  https://doi.org/10.4121/uuid:915d2bfb-7e84-49ad-a286-dc35f063a460
- **BPI Challenge 2017:** van Dongen, Boudewijn (2017): *BPI Challenge 2017*.
  Version 1. 4TU.ResearchData. dataset.
  https://doi.org/10.4121/uuid:5f3067df-f10b-45da-b98b-86ae4c7a310b

Place downloaded source logs under `data/input/`. Enriched, mutated, and
derived logs are written under `data/output/`.

## Funding

This work has been funded by PID2021-122215NB-C32,
MICIU/AEI/10.13039/501100011033 and FEDER, UE.
