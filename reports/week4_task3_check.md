# Week 4 Task 3 – Privacy and Pipeline Rebuild Check

**Date:** 28 December 2026

## 1. Privacy check

The repository was searched for customer names, phone numbers, mobile numbers and address-related fields, excluding the original raw data and database folder.

The search returned references in application code, SQL comments and project documentation. These were reviewed and found to be explanatory text, complaint category labels or code references rather than exposed customer information.

The pipeline removes the CONSUMER and MOBILE columns before processing.

Dashboard exports were checked and contain aggregate reporting data only. No individual customer names, phone numbers or complaint IDs were found in their headers.

Raw monthly complaint files remain separate from version control.

## 2. Pipeline rebuild check

The existing database was backed up before the rebuild.

The active database was deleted and rebuilt using the pipeline with all twelve monthly complaint files.

Result:
- Pipeline completed without errors.
- All 12 monthly files loaded successfully.
- All 11 database tables were recreated.
- Records read: 31,845.
- Records loaded: 29,717.
- Records set aside: 2,128.
- Reconciliation difference: 0.
- All 12 monthly reconciliations passed.

## 3. Automated tests

The outdated tests were updated to match the current pipeline and measures functions.

Result: 7 tests passed.

## 4. Conclusion

The repository privacy search and clean database rebuild checks were completed successfully. No customer personal information was identified in the reviewed processed outputs, reports or dashboard exports.

## 5. Follow-up after targeted pipeline corrections

The row counts and reconciliation above document the rebuild completed on 28 December 2026, before the targeted tanker-request and resolution-date validation changes.

The current pipeline change under review:
- records tanker requests in a separate `service_requests_excluded` table and adds their count to the load log;
- checks for `RESOLVED_BEFORE_REG` and sets those complaint records aside without altering their dates.

After that change is merged, a new clean rebuild using all twelve original monthly files is required. Replace or supplement the counts above with the new three-way reconciliation:

`Rows read = complaint rows loaded + complaint rows set aside + tanker service requests excluded`

The dashboard exports, findings report metrics, and any submission screenshots that depend on the rebuilt database must be refreshed and checked before they are described as reflecting the corrected pipeline. The figures in Section 2 above are historical pre-correction evidence and must not be presented as post-correction results.
