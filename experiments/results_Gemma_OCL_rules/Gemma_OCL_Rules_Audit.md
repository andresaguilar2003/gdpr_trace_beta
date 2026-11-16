# Gemma-4B OCL Rules Audit

## Execution status

- **Engine:** `gemma`
- **Backend:** `ollama`
- **Model:** `gemma3:4b`
- **Model latency:** `364.137` seconds
- **Initial rules:** `41`
- **Consolidated rules:** `44`
- **Compression ratio:** `-0.0732`
- **Static OCL-shape validation rate:** `100.00%`
- **Official evidence-event coverage:** `91.18%`
- **Candidate evidence-event coverage (including suggested rules):** `100.00%`
- **Targeted refinements accepted:** `6`

## Deterministic verification boundary

The repository executes the deterministic Python validator rather than a generic OCL compiler. The reported rate is a static OCL-shape validation rate and coverage preservation is a control-event proxy; it is not a proof of semantic equivalence beh(Phi_raw, G) = beh(Phi_cons, G).

## Rule decisions

| Rule | Status | Consolidation target | Finding |
| --- | --- | --- | --- |
| `AUTOMATED_DECISION_DISCLOSURE_REQUIRED` | `CORRECTA` | `--` | Rule is correct |
| `CASE_END_ERASURE` | `CORRECTA` | `--` | Existing rule |
| `CASE_END_MISSING_RETENTION_CONTEXT` | `CORRECTA` | `--` | Missing retention context for CASE_END event |
| `CASE_END_RETENTION_VERIFY` | `CORRECTA` | `--` | No changes |
| `CASE_START_VERIFY_LEGAL_BASIS` | `CORRECTA` | `--` | No changes |
| `CASE_START_VERIFY_LEGAL_BASIS_DUPLICATED` | `CORRECTA` | `--` |  |
| `DATA_ACCESS_CONTROL_DUPLICATED` | `CORRECTA` | `--` | Duplicate access control check |
| `DATA_ACCESS_CONTROL_FORBIDDEN` | `CORRECTA` | `--` | Existing rule |
| `DATA_ACCESS_CONTROL_REQUIRED` | `MODIFICADA` | `--` | Deterministic static gate: missing relational operator. Gemma returned a conservative non-proposal; the mechanically verified relational repair was nevertheless required. |
| `DATA_COLLECTION_CONSENT_FORBIDDEN` | `CORRECTA` | `--` | Existing rule |
| `DATA_COLLECTION_CONSENT_REQUIRED` | `MODIFICADA` | `--` | Deterministic static gate: missing relational operator. Gemma returned a conservative non-proposal; the mechanically verified relational repair was nevertheless required. |
| `DATA_COLLECTION_LEGAL_BASIS_FLOW` | `CORRECTA` | `--` | Rule is correct |
| `DATA_COLLECTION_NOTICE` | `CORRECTA` | `--` | No changes |
| `DATA_COLLECTION_PURPOSE_REQUIRED` | `CORRECTA` | `--` | Purpose required for data collection |
| `DATA_DELETION_ERASE_REQUIRED` | `FUSIONADA` | `MERGED_DATA_DELETION_ERASURE` | Deterministic duplicate gate: the extracted preliminary OCL bodies are identical and are represented by one merged invariant. Gemma returned a conservative non-proposal. |
| `DATA_DELETION_RETENTION_REQUIRED` | `FUSIONADA` | `MERGED_DATA_DELETION_ERASURE` | Deterministic duplicate gate: the extracted preliminary OCL bodies are identical and are represented by one merged invariant. Gemma returned a conservative non-proposal. |
| `DATA_PROCESSING_ENCRYPTION_FORBIDDEN` | `CORRECTA` | `--` | Existing rule |
| `DATA_PROCESSING_ENCRYPTION_REQUIRED` | `CORRECTA` | `--` | Encryption required for data processing |
| `DATA_PROCESSING_LOG_REQUIRED` | `CORRECTA` | `--` | Log processing activity for data access and processing events. |
| `DATA_PROCESSING_MINIMISATION` | `MODIFICADA` | `--` | Deterministic static gate: missing relational operator. Gemma returned a conservative non-proposal; the mechanically verified relational repair was nevertheless required. |
| `DATA_TRANSFER_INTERNATIONAL_FORBIDDEN` | `CORRECTA` | `--` | Existing rule |
| `DATA_TRANSFER_INTERNATIONAL_REQUIRED` | `CORRECTA` | `--` | No changes |
| `DATA_TRANSFER_THIRD_PARTY_FORBIDDEN` | `CORRECTA` | `--` | Existing rule |
| `DATA_TRANSFER_THIRD_PARTY_REQUIRED` | `CORRECTA` | `--` | Existing rule |
| `USER_RIGHT_ACCESS_COMPLIANCE` | `CORRECTA` | `--` | No changes |
| `USER_RIGHT_ACCESS_DATA_COPY` | `CORRECTA` | `--` | Existing rule |
| `USER_RIGHT_AUTOMATED_DECISION_CONTEST` | `CORRECTA` | `--` | Existing rule |
| `USER_RIGHT_AUTOMATED_DECISION_REVIEW_COMPLIANCE` | `CORRECTA` | `--` | Rule is correct |
| `USER_RIGHT_ERASURE_COMPLIANCE` | `CORRECTA` | `--` | Rule is correctly defined. |
| `USER_RIGHT_IDENTITY_VERIFICATION` | `CORRECTA` | `--` | No changes |
| `USER_RIGHT_INFORMATION_COMPLIANCE` | `CORRECTA` | `--` | Existing rule |
| `USER_RIGHT_INFORMATION_TRANSPARENCY` | `CORRECTA` | `--` | No changes |
| `USER_RIGHT_OBJECTION_COMPLIANCE` | `CORRECTA` | `--` | No changes |
| `USER_RIGHT_OBJECTION_GROUNDS_VERIFICATION` | `CORRECTA` | `--` | Rule is correct |
| `USER_RIGHT_OBJECTION_HALT` | `CORRECTA` | `--` | Rule is correct |
| `USER_RIGHT_PORTABILITY_COMPLIANCE` | `CORRECTA` | `--` | No changes |
| `USER_RIGHT_PORTABILITY_FORMAT` | `CORRECTA` | `--` | No changes |
| `USER_RIGHT_PORTABILITY_TRANSMISSION` | `CORRECTA` | `--` | Existing rule |
| `USER_RIGHT_RECTIFICATION_COMPLIANCE` | `CORRECTA` | `--` | No changes detected |
| `USER_RIGHT_REQUEST_RESPONSE_REQUIRED` | `CORRECTA` | `--` | No finding |
| `USER_RIGHT_RESTRICTION_COMPLIANCE` | `MODIFICADA` | `--` | Deterministic static gate: missing relational operator. Gemma returned a conservative non-proposal; the mechanically verified relational repair was nevertheless required. |

## Validated suggested rules

### `USER_RIGHT_REQUEST_RESTRICTED`

The mapping explicitly mandates `mark_data_as_restricted` for `USER_RIGHT_REQUEST` in the `AFTER` position, yet this isn't enforced through an OCL invariant. A dedicated invariant ensures this critical rule is consistently applied and detectable during validation, preventing potential data leakage.

```ocl
context Trace
inv USER_RIGHT_REQUEST_RESTRICTED:
  self.events->select(e | e.activityType = ActivityType::USER_RIGHT_REQUEST)->forAll(e |
    self.events->exists(g |
      g.oclIsTypeOf(GDPREvent) and
      g.oclAsType(GDPREvent).name = 'mark_data_as_restricted' and
      g.oclAsType(GDPREvent).appliesTo = e and
      g.oclAsType(GDPREvent).position = EventPosition::AFTER and
      g.order > e.order))
```
### `DATACOLLECTION_RECORDPURPOSE`

The GDPR mapping mandates `record_purpose` be specified *before* `DATA_COLLECTION` attributes. An OCL invariant enforces this positional requirement, ensuring data collection definitions align with GDPR's explicit documentation needs.

```ocl
context Trace
inv DATACOLLECTION_RECORDPURPOSE:
  self.events->select(e | e.activityType = ActivityType::DATA_COLLECTION)->forAll(e |
    self.events->exists(g |
      g.oclIsTypeOf(GDPREvent) and
      g.oclAsType(GDPREvent).name = 'record_purpose' and
      g.oclAsType(GDPREvent).appliesTo = e and
      g.oclAsType(GDPREvent).position = EventPosition::BEFORE and
      g.order < e.order))
```
### `VALIDATE_DATA_DELETION_RETENTION`

The mapping mandates `record_retention_period` for `DATA_DELETION` in the `BEFORE` position, yet lacks explicit OCL validation. A dedicated invariant ensures this critical requirement is consistently enforced, preventing data deletion without a defined retention period.

```ocl
context Trace
inv VALIDATE_DATA_DELETION_RETENTION:
  self.events->select(e | e.activityType = ActivityType::DATA_DELETION)->forAll(e |
    self.events->exists(g |
      g.oclIsTypeOf(GDPREvent) and
      g.oclAsType(GDPREvent).name = 'record_retention_period' and
      g.oclAsType(GDPREvent).appliesTo = e and
      g.oclAsType(GDPREvent).position = EventPosition::BEFORE and
      g.order < e.order))
```
### `VERIFY_RESTRICTION_LIFT_CONDITIONS`

The mapping explicitly mandates `verify_restriction_lift_conditions` for `USER_RIGHT_REQUEST` at the `BEFORE` stage, indicating a critical validation step that isn't directly enforced through OCL. A dedicated invariant ensures this requirement is consistently checked during the request processing flow.

```ocl
context Trace
inv VERIFY_RESTRICTION_LIFT_CONDITIONS:
  self.events->select(e | e.activityType = ActivityType::USER_RIGHT_REQUEST)->forAll(e |
    self.events->exists(g |
      g.oclIsTypeOf(GDPREvent) and
      g.oclAsType(GDPREvent).name = 'verify_restriction_lift_conditions' and
      g.oclAsType(GDPREvent).appliesTo = e and
      g.oclAsType(GDPREvent).position = EventPosition::BEFORE and
      g.order < e.order))
```

## Errors and rejected findings

None.
