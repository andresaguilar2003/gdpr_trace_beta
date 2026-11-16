# Historical OCL Rules Catalog

## 1. `CASE_START_VERIFY_LEGAL_BASIS`

- **Scope/events:** `CASE_START`, `verify_legal_basis`
- **Original OCL:**

```ocl
context Trace
inv CASE_START_VERIFY_LEGAL_BASIS:
for all e in events where e.type = CASE_START:
exists g in events such that
g.name = verify_legal_basis AND
g.position = AFTER AND
g.order > e.order
```

## 2. `DATA_COLLECTION_NOTICE`

- **Scope/events:** `DATA_COLLECTION`, `privacy_notice_disclosed`
- **Original OCL:**

```ocl
context Trace
inv DATA_COLLECTION_NOTICE:
for all e where e.type = DATA_COLLECTION:
exists g where
g.name = privacy_notice_disclosed AND
g.position = AFTER AND
g.order >= e.order
```

## 3. `DATA_COLLECTION_CONSENT_REQUIRED`

- **Scope/events:** `DATA_COLLECTION`, `check_consent`
- **Original OCL:**

```ocl
context Trace
inv DATA_COLLECTION_CONSENT_REQUIRED:
if legal_basis = consent:
exists g where
g.name = check_consent AND
g.position = BEFORE AND
g.order  e.order
```

## 4. `USER_RIGHT_ACCESS_DATA_COPY`

- **Scope/events:** `USER_RIGHT_REQUEST`, `provide_data_copy`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_ACCESS_DATA_COPY:
for all e where e.type = USER_RIGHT_REQUEST and e.user_right_type = ACCESS:
exists g where g.name = provide_data_copy AND g.order > e.order
```

## 5. `USER_RIGHT_RECTIFICATION_COMPLIANCE`

- **Scope/events:** `USER_RIGHT_REQUEST`, `notify_data_rectification_to_recipients`, `propagate_rectification_to_replicas`, `update_primary_record`, `verify_rectification_consistency`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_RECTIFICATION_COMPLIANCE:
for all e where
e.type = USER_RIGHT_REQUEST and
e.user_right_type = RECTIFICATION:
exists g1 where
g1.name = update_primary_record and
g1.order > e.order
and exists g2 where
g2.name = propagate_rectification_to_replicas and
g2.order > e.order
and exists g3 where
g3.name = notify_data_rectification_to_recipients and
g3.order > e.order
and exists g4 where
g4.name = verify_rectification_consistency and
g4.order > e.order
```

## 6. `USER_RIGHT_ERASURE_COMPLIANCE`

- **Scope/events:** `USER_RIGHT_REQUEST`, `erase_primary_record`, `notify_third_party_deletion`, `propagate_erasure_to_replicas`, `verify_erasure_completion`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_ERASURE_COMPLIANCE:
for all e where
e.type = USER_RIGHT_REQUEST and
e.user_right_type = ERASURE:
exists g1 where
g1.name = erase_primary_record and
g1.order > e.order
and exists g2 where
g2.name = propagate_erasure_to_replicas and
g2.order > e.order
and exists g3 where
g3.name = notify_third_party_deletion and
g3.order > e.order
and exists g4 where
g4.name = verify_erasure_completion and
g4.order > e.order
```

## 7. `USER_RIGHT_RESTRICTION_COMPLIANCE`

- **Scope/events:** `USER_RIGHT_REQUEST`, `respond_user_right`, `verify_request_identity`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_RESTRICTION_COMPLIANCE:
for all e where
e.type = USER_RIGHT_REQUEST and
e.user_right_type = RESTRICTION:
exists g0 where
g0.name = verify_request_identity and
g0.order  e.order
and exists g3 where
g3.name = respond_user_right and
g3.order > g2.order
```

## 8. `USER_RIGHT_PORTABILITY_FORMAT`

- **Scope/events:** `USER_RIGHT_REQUEST`, `generate_interoperable_format`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_PORTABILITY_FORMAT:
for all e where e.type = USER_RIGHT_REQUEST and e.user_right_type =
PORTABILITY:
exists g where g.name = generate_interoperable_format AND g.order > e.order
```

## 9. `USER_RIGHT_PORTABILITY_TRANSMISSION`

- **Scope/events:** `USER_RIGHT_REQUEST`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_PORTABILITY_TRANSMISSION:
for all e where e.type = USER_RIGHT_REQUEST and e.user_right_type =
PORTABILITY:
exists g where g.name = transmit_data_to_new_controller AND g.order >
e.order
```

## 10. `USER_RIGHT_OBJECTION_HALT`

- **Scope/events:** `USER_RIGHT_REQUEST`, `halt_processing_activities`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_OBJECTION_HALT:
for all e where e.type = USER_RIGHT_REQUEST and e.user_right_type = OBJECTION:
exists g where g.name = halt_processing_activities AND g.order > e.order
```

## 11. `USER_RIGHT_OBJECTION_GROUNDS_VERIFICATION`

- **Scope/events:** `USER_RIGHT_REQUEST`, `verify_compelling_legitimate_grounds`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_OBJECTION_GROUNDS_VERIFICATION:
for all e where e.type = USER_RIGHT_REQUEST and e.user_right_type = OBJECTION:
exists g where g.name = verify_compelling_legitimate_grounds AND g.position
= BEFORE
```

## 12. `USER_RIGHT_AUTOMATED_DECISION_CONTEST`

- **Scope/events:** `AUTOMATED_DECISION`, `USER_RIGHT_REQUEST`, `contest_automated_decision`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_AUTOMATED_DECISION_CONTEST:
for all e where e.type = USER_RIGHT_REQUEST and e.user_right_type =
AUTOMATED_DECISION_REVIEW:
exists g where
g.name = contest_automated_decision AND
g.order > e.order
```

## 13. `USER_RIGHT_INFORMATION_TRANSPARENCY`

- **Scope/events:** `USER_RIGHT_REQUEST`, `provide_transparency_details`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_INFORMATION_TRANSPARENCY:
for all e where e.type = USER_RIGHT_REQUEST and e.user_right_type =
INFORMATION:
exists g where
g.name = provide_transparency_details AND
g.position = AFTER AND
g.order > e.order
Capítulo IV — Responsable y encargado
del tratamiento
(Artículos 24–43)
```

## 14. `DATA_PROCESSING_MINIMISATION`

- **Scope/events:** `DATA_PROCESSING`, `minimisation_check`
- **Original OCL:**

```ocl
context Trace
inv DATA_PROCESSING_MINIMISATION:
for all e where e.type = DATA_PROCESSING:
exists g where
g.name = minimisation_check AND
g.position = BEFORE AND
g.order  e.order
```

## 15. `DATA_ACCESS_CONTROL_REQUIRED`

- **Scope/events:** `DATA_ACCESS`, `access_control_check`
- **Original OCL:**

```ocl
context Trace
inv DATA_ACCESS_CONTROL_REQUIRED:
if data_category in {HEALTH, SPECIAL}:
exists g where
g.name = access_control_check AND
g.position = BEFORE AND
g.order  e.order
```

## 16. `CASE_END_RETENTION_VERIFY`

- **Scope/events:** `CASE_END`, `retention_period_verify`
- **Original OCL:**

```ocl
context Trace
inv CASE_END_RETENTION_VERIFY:
for all e in events where e.type = CASE_END:
exists g in events such that
g.name = 'retention_period_verify' AND
g.position = BEFORE AND
g.order < e.order
```

## 17. `CASE_END_ERASURE`

- **Scope/events:** `CASE_END`, `confirm_data_erasure`
- **Original OCL:**

```ocl
context Trace
inv CASE_END_ERASURE:
for all e in events where e.type = CASE_END:
if not context.retention_period.oclIsUndefined() then
exists g in events such that
g.name = 'confirm_data_erasure' AND
g.position = BEFORE AND
g.order < e.order
else
true
endif
```

## 18. `DATA_COLLECTION_CONSENT_FORBIDDEN`**Scope/events:**`DATA_COLLECTION`, `check_consent`

- **Original OCL:**

```ocl
context Trace
inv DATA_COLLECTION_CONSENT_FORBIDDEN:
if legal_basis != consent:
not exists g where g.name = check_consent
```

## 19. `DATA_PROCESSING_ENCRYPTION_FORBIDDEN`

- **Scope/events:** `DATA_PROCESSING`, `encryption_applied`
- **Original OCL:**

```ocl
context Trace
inv DATA_PROCESSING_ENCRYPTION_FORBIDDEN:
if data_category = STANDARD:
not exists g where g.name = encryption_applied
```

## 20. `DATA_ACCESS_CONTROL_FORBIDDEN`

- **Scope/events:** `DATA_ACCESS`, `access_control_check`
- **Original OCL:**

```ocl
context Trace
inv DATA_ACCESS_CONTROL_FORBIDDEN:
if data_category not in {HEALTH, SPECIAL}:
not exists g where g.name = access_control_check
```

## 21. `DATA_TRANSFER_THIRD_PARTY_FORBIDDEN`

- **Scope/events:** `DATA_TRANSFER`, `check_third_party_agreement`
- **Original OCL:**

```ocl
context Trace
inv DATA_TRANSFER_THIRD_PARTY_FORBIDDEN:
if has_third_party_recipients = false:
not exists g where g.name = check_third_party_agreement
```

## 22. `DATA_TRANSFER_INTERNATIONAL_FORBIDDEN`

- **Scope/events:** `DATA_TRANSFER`, `verify_international_safeguard`
- **Original OCL:**

```ocl
context Trace
inv DATA_TRANSFER_INTERNATIONAL_FORBIDDEN:
if international_transfer != "third_country":
not exists g where g.name = verify_international_safeguard
```

## 23. `CASE_START_VERIFY_LEGAL_BASIS_DUPLICATED`

- **Scope/events:** `CASE_START`, `verify_legal_basis`
- **Original OCL:**

```ocl
context Trace
inv CASE_START_VERIFY_LEGAL_BASIS_DUPLICATED:
    for all e where e.type = CASE_START:
        events where name = CASE_START count <= 1
```

## 24. `CASE_END_MISSING_RETENTION_CONTEXT`

- **Scope/events:** `CASE_END`
- **Original OCL:**

```ocl
context Trace
inv CASE_END_MISSING_RETENTION_CONTEXT:
    for all e where e.type = CASE_END:
        context.retention_period is not undefined
```

## 25. `DATA_COLLECTION_LEGAL_BASIS_FLOW`

- **Scope/events:** `CASE_START`, `DATA_COLLECTION`
- **Original OCL:**

```ocl
context Trace
inv DATA_COLLECTION_LEGAL_BASIS_FLOW:
    for all e where e.type = CASE_START:
        exists g where
            g.name = CASE_START AND
            g.position = BEFORE AND
            g.order < e.order
```

## 26. `DATA_COLLECTION_PURPOSE_REQUIRED`

- **Scope/events:** `CASE_START`, `DATA_COLLECTION`
- **Original OCL:**

```ocl
context Trace
inv DATA_COLLECTION_PURPOSE_REQUIRED:
    for all e where e.type = CASE_START:
        exists g where
            g.name = CASE_START AND
            g.position = BEFORE AND
            g.order < e.order
```

## 27. `DATA_PROCESSING_ENCRYPTION_REQUIRED`

- **Scope/events:** `DATA_PROCESSING`, `encryption_applied`
- **Original OCL:**

```ocl
context Trace
inv DATA_PROCESSING_ENCRYPTION_REQUIRED:
    for all e where e.type = DATA_PROCESSING:
        not exists g where g.name = encryption_applied
```

## 28. `DATA_PROCESSING_LOG_REQUIRED`

- **Scope/events:** `DATA_ACCESS`, `DATA_PROCESSING`, `log_processing_activity`
- **Original OCL:**

```ocl
context Trace
inv DATA_PROCESSING_LOG_REQUIRED:
    for all e where e.type = DATA_ACCESS:
        exists g where
            g.name = log_processing_activity AND
            g.position = BEFORE AND
            g.order < e.order
```

## 29. `DATA_ACCESS_CONTROL_DUPLICATED`

- **Scope/events:** `DATA_ACCESS`, `access_control_check`
- **Original OCL:**

```ocl
context Trace
inv DATA_ACCESS_CONTROL_DUPLICATED:
    for all e where e.type = DATA_ACCESS:
        events where name = access_control_check count <= 1
```

## 30. `DATA_TRANSFER_THIRD_PARTY_REQUIRED`

- **Scope/events:** `DATA_TRANSFER`, `check_third_party_agreement`
- **Original OCL:**

```ocl
context Trace
inv DATA_TRANSFER_THIRD_PARTY_REQUIRED:
    for all e where e.type = DATA_TRANSFER:
        not exists g where g.name = check_third_party_agreement
```

## 31. `DATA_TRANSFER_INTERNATIONAL_REQUIRED`

- **Scope/events:** `AUTOMATED_DECISION`, `DATA_TRANSFER`, `check_third_party_agreement`
- **Original OCL:**

```ocl
context Trace
inv DATA_TRANSFER_INTERNATIONAL_REQUIRED:
    for all e where e.type = AUTOMATED_DECISION:
        not exists g where g.name = check_third_party_agreement
```

## 32. `AUTOMATED_DECISION_DISCLOSURE_REQUIRED`

- **Scope/events:** `AUTOMATED_DECISION`, `automated_logic_disclosure`
- **Original OCL:**

```ocl
context Trace
inv AUTOMATED_DECISION_DISCLOSURE_REQUIRED:
    for all e where e.type = AUTOMATED_DECISION:
        exists g where
            g.name = automated_logic_disclosure AND
            g.position = BEFORE AND
            g.order < e.order
```

## 33. `USER_RIGHT_REQUEST_RESPONSE_REQUIRED`

- **Scope/events:** `USER_RIGHT_REQUEST`, `respond_user_right`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_REQUEST_RESPONSE_REQUIRED:
    for all e where e.type = USER_RIGHT_REQUEST:
        exists g where
            g.name = respond_user_right AND
            g.position = BEFORE AND
            g.order < e.order
```

## 34. `USER_RIGHT_IDENTITY_VERIFICATION`

- **Scope/events:** `respond_user_right`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_IDENTITY_VERIFICATION:
    for all e in events:
        exists g where
            g.name = respond_user_right AND
            g.position = BEFORE AND
            g.order < e.order
```

## 35. `USER_RIGHT_ACCESS_COMPLIANCE`

- **Scope/events:** `provide_data_copy`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_ACCESS_COMPLIANCE:
    for all e in events:
        exists g where
            g.name = provide_data_copy AND
            g.position = AFTER AND
            g.order > e.order
```

## 36. `USER_RIGHT_PORTABILITY_COMPLIANCE`

- **Scope/events:** `OTHER`, `generate_interoperable_format`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_PORTABILITY_COMPLIANCE:
    for all e where e.type = OTHER:
        exists g where
            g.name = generate_interoperable_format AND
            g.position = BEFORE AND
            g.order < e.order
```

## 37. `USER_RIGHT_OBJECTION_COMPLIANCE`

- **Scope/events:** `AUTOMATED_DECISION`, `halt_processing_activities`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_OBJECTION_COMPLIANCE:
    for all e where e.type = AUTOMATED_DECISION:
        exists g where
            g.name = halt_processing_activities AND
            g.position = BEFORE AND
            g.order < e.order
```

## 38. `USER_RIGHT_AUTOMATED_DECISION_REVIEW_COMPLIANCE`

- **Scope/events:** `AUTOMATED_DECISION`, `contest_automated_decision`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_AUTOMATED_DECISION_REVIEW_COMPLIANCE:
    for all e where e.type = AUTOMATED_DECISION:
        exists g where
            g.name = contest_automated_decision AND
            g.position = AFTER AND
            g.order > e.order
```

## 39. `USER_RIGHT_INFORMATION_COMPLIANCE`

- **Scope/events:** `DATA_DELETION`, `provide_transparency_details`
- **Original OCL:**

```ocl
context Trace
inv USER_RIGHT_INFORMATION_COMPLIANCE:
    for all e where e.type = DATA_DELETION:
        exists g where
            g.name = provide_transparency_details AND
            g.position = AFTER AND
            g.order > e.order
```

## 40. `DATA_DELETION_RETENTION_REQUIRED`

- **Scope/events:** `DATA_DELETION`, `erase_data`
- **Original OCL:**

```ocl
context Trace
inv DATA_DELETION_RETENTION_REQUIRED:
    for all e where e.type = DATA_DELETION:
        exists g where
            g.name = erase_data AND
            g.position = BEFORE AND
            g.order < e.order
```

## 41. `DATA_DELETION_ERASE_REQUIRED`

- **Scope/events:** `DATA_DELETION`, `erase_data`
- **Original OCL:**

```ocl
context Trace
inv DATA_DELETION_ERASE_REQUIRED:
    for all e where e.type = DATA_DELETION:
        exists g where
            g.name = erase_data AND
            g.position = BEFORE AND
            g.order < e.order
```
