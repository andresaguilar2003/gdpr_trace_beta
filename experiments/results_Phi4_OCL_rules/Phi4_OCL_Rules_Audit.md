# Phi-4-mini OCL Rules Audit

## Execution protocol

This is an executed Phi-4-mini run, not the historical heuristic artefact.
It uses the same one-rule JSON prompt, official mapping, static admission gates,
targeted review, and metric definitions as the Gemma-4B execution.

## Metrics

- Engine: `phi4`
- Backend: `ollama`
- Model: `phi4-mini:latest`
- Latency: `150.385` seconds
- Initial rules: `41`
- Final rules: `43`
- Compression ratio: `-0.0488`
- Merge groups: `1`
- Suggested rules: `3`
- Static OCL-shape validation: `100.00%`
- Catalogue evidence coverage: `91.18%`
- Candidate evidence coverage: `100.00%`

## Rule decisions

| Rule | Status | Merge group | Finding |
| --- | --- | --- | --- |
| `AUTOMATED_DECISION_DISCLOSURE_REQUIRED` | `CORRECTA` | `--` | Rule is correct and meets GDPR requirements |
| `CASE_END_ERASURE` | `CORRECTA` | `--` | Rule is correct |
| `CASE_END_MISSING_RETENTION_CONTEXT` | `CORRECTA` | `--` | retention_period missing |
| `CASE_END_RETENTION_VERIFY` | `CORRECTA` | `--` | Rule is correctly implemented |
| `CASE_START_VERIFY_LEGAL_BASIS` | `CORRECTA` | `--` | Rule is correctly implemented |
| `CASE_START_VERIFY_LEGAL_BASIS_DUPLICATED` | `CORRECTA` | `--` | Rule is correctly implemented |
| `DATA_ACCESS_CONTROL_DUPLICATED` | `CORRECTA` | `--` | duplicate rule |
| `DATA_ACCESS_CONTROL_FORBIDDEN` | `CORRECTA` | `--` | Rule is correct and meets GDPR requirements |
| `DATA_ACCESS_CONTROL_REQUIRED` | `MODIFICADA` | `--` | The rule is missing an explicit relational temporal predicate to correctly enforce the temporal relationship between 'g.order' and 'e.order'. Adding 'AND g.order < e.order' would clarify the intended temporal relationship and ensure the rule's correctness. |
| `DATA_COLLECTION_CONSENT_FORBIDDEN` | `CORRECTA` | `--` | Data collection without consent is forbidden |
| `DATA_COLLECTION_CONSENT_REQUIRED` | `MODIFICADA` | `--` | The rule lacks an explicit relational temporal predicate to correctly enforce the temporal relationship between the consent check and the order event. Adding 'AND e.order' clarifies that the consent must be obtained before the order event occurs, which is essential for the rule's intent. |
| `DATA_COLLECTION_LEGAL_BASIS_FLOW` | `CORRECTA` | `--` | Rule is correctly implemented |
| `DATA_COLLECTION_NOTICE` | `CORRECTA` | `--` | Rule is correctly implemented |
| `DATA_COLLECTION_PURPOSE_REQUIRED` | `CORRECTA` | `--` | purpose defined |
| `DATA_DELETION_ERASE_REQUIRED` | `FUSIONADA` | `MERGED_DATA_DELETION_ERASURE` | The two preliminary OCL rules are textually identical and require the same erase_data evidence for DATA_DELETION. Consolidating them into one invariant would not lose any distinct diagnostic as they are redundant. |
| `DATA_DELETION_RETENTION_REQUIRED` | `FUSIONADA` | `MERGED_DATA_DELETION_ERASURE` | The two preliminary OCL rules are textually identical and require the same erase_data evidence for DATA_DELETION. Consolidating them into one invariant would not lose any distinct diagnostic as they are redundant. |
| `DATA_PROCESSING_ENCRYPTION_FORBIDDEN` | `CORRECTA` | `--` | Data processing without encryption is forbidden |
| `DATA_PROCESSING_ENCRYPTION_REQUIRED` | `CORRECTA` | `--` | Rule is correctly implemented |
| `DATA_PROCESSING_LOG_REQUIRED` | `CORRECTA` | `--` | Rule is correct and meets GDPR requirements |
| `DATA_PROCESSING_MINIMISATION` | `MODIFICADA` | `--` | The rule DATA_PROCESSING_MINIMISATION lacks an explicit relational temporal predicate to correctly express the temporal relationship between 'g.position' and 'e.order'. Adding a relational temporal predicate such as 'g.position < e.order' would clarify the intended temporal ordering and ensure the rule's correctness. |
| `DATA_TRANSFER_INTERNATIONAL_FORBIDDEN` | `CORRECTA` | `--` | Rule is correct and in place |
| `DATA_TRANSFER_INTERNATIONAL_REQUIRED` | `CORRECTA` | `--` | Rule is correctly implemented |
| `DATA_TRANSFER_THIRD_PARTY_FORBIDDEN` | `CORRECTA` | `--` | Third-party data transfer is forbidden |
| `DATA_TRANSFER_THIRD_PARTY_REQUIRED` | `CORRECTA` | `--` | Rule is correct and up-to-date |
| `USER_RIGHT_ACCESS_COMPLIANCE` | `CORRECTA` | `--` | Rule is compliant with GDPR |
| `USER_RIGHT_ACCESS_DATA_COPY` | `CORRECTA` | `--` | Rule is correctly implemented |
| `USER_RIGHT_AUTOMATED_DECISION_CONTEST` | `CORRECTA` | `--` | Rule exists |
| `USER_RIGHT_AUTOMATED_DECISION_REVIEW_COMPLIANCE` | `CORRECTA` | `--` | Rule is correctly implemented |
| `USER_RIGHT_ERASURE_COMPLIANCE` | `CORRECTA` | `--` | Rule is correctly implemented |
| `USER_RIGHT_IDENTITY_VERIFICATION` | `CORRECTA` | `--` | Rule is correctly implemented |
| `USER_RIGHT_INFORMATION_COMPLIANCE` | `CORRECTA` | `--` | Rule is compliant with GDPR |
| `USER_RIGHT_INFORMATION_TRANSPARENCY` | `CORRECTA` | `--` | no issues found |
| `USER_RIGHT_OBJECTION_COMPLIANCE` | `CORRECTA` | `--` | Rule is compliant with GDPR |
| `USER_RIGHT_OBJECTION_GROUNDS_VERIFICATION` | `CORRECTA` | `--` | no issues found |
| `USER_RIGHT_OBJECTION_HALT` | `CORRECTA` | `--` | Rule matches requested rule |
| `USER_RIGHT_PORTABILITY_COMPLIANCE` | `CORRECTA` | `--` | Rule is compliant with GDPR |
| `USER_RIGHT_PORTABILITY_FORMAT` | `CORRECTA` | `--` | no issues found |
| `USER_RIGHT_PORTABILITY_TRANSMISSION` | `CORRECTA` | `--` | Rule is correctly implemented |
| `USER_RIGHT_RECTIFICATION_COMPLIANCE` | `CORRECTA` | `--` | Rule is compliant with GDPR |
| `USER_RIGHT_REQUEST_RESPONSE_REQUIRED` | `CORRECTA` | `--` | Rule is correct |
| `USER_RIGHT_RESTRICTION_COMPLIANCE` | `MODIFICADA` | `--` | The rule lacks an explicit relational temporal predicate to ensure that the 'g3.order' is strictly greater than 'g2.order' at the time of 'g3' being evaluated. Adding a temporal predicate would clarify the intended temporal relationship between 'g2.order' and 'g3.order'. |

## Accepted coverage candidates

### `RECORDPURPOSEBEFOREDATACOLLECTION`

To ensure GDPR compliance by enforcing that the record_purpose attribute is set before any DATA_COLLECTION occurs.

```ocl
context Trace
inv RECORDPURPOSEBEFOREDATACOLLECTION:
  self.events->select(e | e.activityType = ActivityType::DATA_COLLECTION)->forAll(e |
    self.events->exists(g |
      g.oclIsTypeOf(GDPREvent) and
      g.oclAsType(GDPREvent).name = 'record_purpose' and
      g.oclAsType(GDPREvent).appliesTo = e and
      g.oclAsType(GDPREvent).position = EventPosition::BEFORE and
      g.order < e.order))
```
### `GDPR_RECORDRETENTIONCOMPLIANCE`

The explicit GDPR rule concerning record_retention_period for DATA_DELETION is not being enforced before the deletion process, indicating a gap in compliance.

```ocl
context Trace
inv GDPR_RECORDRETENTIONCOMPLIANCE:
  self.events->select(e | e.activityType = ActivityType::DATA_DELETION)->forAll(e |
    self.events->exists(g |
      g.oclIsTypeOf(GDPREvent) and
      g.oclAsType(GDPREvent).name = 'record_retention_period' and
      g.oclAsType(GDPREvent).appliesTo = e and
      g.oclAsType(GDPREvent).position = EventPosition::BEFORE and
      g.order < e.order))
```
### `VERIFYRESTRICTIONLIFTBEFOREREQUEST`

An OCL invariant is needed to ensure that the GDPR rule regarding the verification of restriction lift conditions is enforced before any USER_RIGHT_REQUEST is processed.

```ocl
context Trace
inv VERIFYRESTRICTIONLIFTBEFOREREQUEST:
  self.events->select(e | e.activityType = ActivityType::USER_RIGHT_REQUEST)->forAll(e |
    self.events->exists(g |
      g.oclIsTypeOf(GDPREvent) and
      g.oclAsType(GDPREvent).name = 'verify_restriction_lift_conditions' and
      g.oclAsType(GDPREvent).appliesTo = e and
      g.oclAsType(GDPREvent).position = EventPosition::BEFORE and
      g.order < e.order))
```

## Verification boundary

The repository executes the deterministic Python validator rather than a generic OCL compiler. The reported rate is a static OCL-shape validation rate and coverage preservation is a control-event proxy; it is not a proof of semantic equivalence beh(Phi_raw, G) = beh(Phi_cons, G).
