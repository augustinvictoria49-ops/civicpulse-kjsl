# CIVICPULSE PROJECT – DATA DESIGN DOCUMENT

**Client:** Kshipra Jal Seva Limited (KJSL)  
**Project:** CivicPulse – Service Analytics Platform  
**Prepared by:** Ucheoma Victoria Augustine  
**Reporting period:** November 2025 – October 2026  
**Status:** Updated draft for technical review

## 1. Project purpose

CivicPulse organises KJSL's monthly complaint records so that service performance can be reviewed across the operating zones.

The primary business question is:

**Which zones miss the leak repair target most often, and is performance getting better or worse over the twelve-month period?**

The project also supports broader complaint-performance reporting, data-quality checks, and an interactive dashboard. Incident-level reporting is part of the intended design, but incident results must not be reported until incident records and complaint-to-incident links are populated and validated.

## 2. Tools and project components

| Component | Purpose and current project evidence |
|---|---|
| Python | Runs the monthly loading pipeline, date transformations, validation logic, and supporting scripts. |
| Pandas | Reads and transforms the monthly complaint files; used directly in `src/run_pipeline.py`. |
| DuckDB | Stores the processed complaint records and analytical tables; used by the pipeline and measure calculations. |
| SQL | Creates the reporting dimensions and fact tables and supports the analytical model. |
| Streamlit | Runs the interactive complaint-performance dashboard in `dashboard/app.py`. |
| Git and GitHub | Provides version control, pull-request review, source-code storage, and project documentation. |
| Docker | Provides a containerisation setup through the repository's `Dockerfile` and Docker instructions in the README. The current Docker setup still needs correction and an end-to-end run check before it can be described as working. |
| Pandera | Listed in `requirements.txt` as a data-validation dependency. Its use is not currently integrated into the main loading pipeline reviewed on `main`. |
| Parquet / PyArrow | Parquet is listed in the README and `pyarrow` is listed in `requirements.txt`. The current main pipeline does not show a Parquet read/write step, so this is recorded as declared format support rather than a verified pipeline output. |
| GitHub Actions | Included in the earlier tooling plan, but no workflow files are present on the current `main` branch. It is not described as an active automation component. |

The repository also contains the project pipeline, SQL table definitions, automated tests, dashboard code, supporting reports, and deployment-related files.

## 3. Data sources and processing

The reporting period covers twelve monthly complaint files from November 2025 through October 2026. The source files are retained separately from the processed database and are not stored in the public GitHub repository.

The processing workflow is:

1. Read each monthly source file and record the number of rows received.
2. Remove customer-identifying fields such as consumer names and mobile numbers before data is written to processed outputs.
3. Parse registration, closure, and resolution dates using the supported source formats.
4. Apply the approved date, target, and source-classification rules.
5. Identify records that must be set aside and attach a reason code or exclusion classification.
6. Load eligible complaint records into DuckDB and build the reporting tables.
7. Reconcile source rows against loaded complaints, set-aside records, and separately classified service requests.
8. Run validation checks and tests before publishing dashboard and report outputs.

Each source row must have one documented outcome. The reconciliation must account for every source row without overlap or omission.

### Source traceability and repeatable loading

The earlier design also called for retaining the source complaint reference, original source row position, source category, source zone, source month, and source filename so that processed records can be traced back to their monthly source. The raw files must remain unchanged and outside version control.

**Current schema distinction:** The current pipeline writes the source `COMP_NO` value into `complaint_id`; it does not create a separate internal complaint key and `source_comp_no` field. The current complaint fact table also does not retain `source_row_number`, `source_category`, or `source_zone` as separate columns. These are lineage fields from the earlier design and should be retained in a staging or audit layer if row-level source tracing is required. Do not describe them as already implemented.

Monthly files should be loadable in any order, and repeat processing should not create duplicate complaint records. Duplicate source rows should be recorded, and where a duplicate match is confirmed, the set-aside record should retain a reference to the complaint record kept as the canonical record. The current pipeline checks previously loaded files and duplicate complaint numbers, but it does not yet retain a canonical-record link for set-aside duplicates.

## 4. Confirmed client business rules

### 4.1 Resolution endpoint and date handling

- The resolution clock stops at **RESOLVED**, not CLOSED.
- `CLOSE_DT` is the system's automatic three-day close date. It is not the actual resolution date.
- Use the actual `RESOLVED_DT` when it is available and valid.
- For records from November 2025 through March 2026, where `RESOLVED_DT` is unavailable, estimate the resolution date as `CLOSE_DT` minus three days. Keep estimated values distinguishable from actual resolution timestamps.
- From April 2026 onward, a missing `RESOLVED_DT` remains missing. Do not estimate it from `CLOSE_DT`.
- If the resolution date is earlier than the registration date, set the record aside with a specific reason code. Do not correct, reverse, or silently replace the date.

### 4.2 Working time and service targets

- Monday through Saturday are working days.
- Sunday is a non-working day.
- Use the working-day and public-holiday information already available in the existing project calendar. Do not describe the working-day calculations as provisional solely because a separate calendar confirmation is pending.
- Normal office working hours are 10:00 AM to 5:30 PM.
- Sewer overflow and no-water complaints use a 24-hour clock, as specified in the business requirements.

The applicable leakage repair target is selected using the complaint registration date:

| Complaint registration date | Leak repair target |
|---|---:|
| Before 1 April 2026 | 48 working hours |
| On or after 1 April 2026 | 24 working hours |

Performance comparisons across April 2026 must explain that the leakage target changed on that date. The two periods are not a like-for-like comparison of an unchanged target.

### 4.3 September 2026 timestamps

The September 2026 source timestamps were supplied in UTC following a server change. Add five hours and thirty minutes (UTC+05:30) to convert those timestamps to Indian Standard Time (IST) before analysis. Apply the conversion consistently to the relevant September registration, closure, and resolution timestamps.

### 4.4 Zone labels and locality mapping

- Preserve differently formatted source zone labels separately until the official locality-to-zone mapping is received and approved.
- Do not combine labels such as `ZONE 4`, `Zone 4`, `ZONE-4`, and `Z-04` based only on their appearance.
- The official locality-to-zone mapping list (covering approximately 300 locality names in the earlier project notes) is still outstanding from Mr. Verma. When received and approved, use it to assign localities, including non-consumer records, to their correct zones.
- Until the mapping is received and applied, unmatched or unallocated records must remain clearly identified rather than assigned to an assumed zone.

### 4.5 Tanker requests and deployments

Tanker requests are service requests, not consumer complaints.

- Exclude tanker requests from no-water complaint counts and complaint performance measures.
- Keep tanker requests separately identifiable in the processing reconciliation. Do not mix them with validation failures or describe them as ordinary complaint records.
- Report tanker deployments separately by zone using the client's tanker deployment log.
- The tanker deployment log remains outstanding. The absence of this log does not prevent the zone-level leak-repair figures or late-repair analysis from being completed.

**Implementation note:** The pipeline change in this branch classifies rows where `COMP_TYPE` is `TANKER REQUEST` into a separate `service_requests_excluded` table rather than loading them as complaints or mixing them with validation failures. The load log gains a separate service-request exclusion count. This change still requires review, automated test execution, and a clean twelve-month rebuild before the resulting counts can be treated as verified.

## 5. Data validation, exclusions, and reconciliation

Records are checked before they enter the complaint fact table. The project should retain clear reason codes or classifications for records that are not loaded as complaints.

The validation and exclusion categories include:

| Reason code or classification | Treatment |
|---|---|
| `MISSING_COMP_NO` | Set aside because the complaint reference is missing. |
| `INVALID_REG_DATE` | Set aside because the registration date is missing or cannot be parsed. |
| `INVALID_CLOSE_DATE` | Set aside when a supplied closure date cannot be parsed. |
| `CLOSE_BEFORE_REG` | Set aside when the closure date precedes registration, where this is the applicable validation check. |
| `RESOLVED_BEFORE_REG` | Set aside when the resolution date precedes registration. |
| `UNKNOWN_CATEGORY` | Set aside or flagged for review when the complaint category cannot be mapped to an approved category. |
| `INVALID_STATUS` | Set aside or flagged when the status is not accepted by the agreed validation rules. |
| `INVALID_RECORD_STRUCTURE` | Record or file does not follow the expected structure and cannot be safely processed. |
| `TEST_RECORD` | Exclude from complaint measures and set aside. |
| `DUPLICATE_REVIEW` | Set aside duplicate source rows; where a duplicate match is confirmed, retain a reference to the canonical complaint record. |
| `TANKER_REQUEST` | Classify separately as a non-complaint service request; exclude from complaint measures. |

Blank closure dates are valid for records that remain open. Missing or unmatched zone values alone do not make a complaint invalid; retain those records with an Unallocated or source-zone label as appropriate.

**Implementation notes:** The pipeline change in this branch adds a `RESOLVED_BEFORE_REG` validation check after applying the approved actual/estimated resolution-date rules. A record with a parsed resolution date before registration is set aside without changing either date. Automated test execution and a clean twelve-month rebuild are still pending. The loader also does not currently generate row-level `UNKNOWN_CATEGORY`, `INVALID_STATUS`, or `INVALID_RECORD_STRUCTURE` reason codes; unknown categories can pass through the left join with a missing category key. These checks must be implemented or their treatment explicitly documented before the validation design is described as complete.

The earlier design stated that valid billing complaints should be retained but excluded from agreed performance measures. The current approved category dimension contains six categories and does not include a billing category. Therefore, this earlier rule is retained as an item requiring clarification if billing records occur in the source files; do not silently map them to another category or count them as an approved complaint category.

The reconciliation must separately identify:
- rows loaded as eligible complaint records;
- complaint rows set aside for validation, test, or duplicate review; and
- tanker service requests excluded from complaint processing.

The row counts must reconcile to the total number of source rows. Once tanker requests are separately classified by the pipeline, the reconciliation should be:

`Rows read = eligible complaints loaded + complaint rows set aside + tanker service requests excluded`

Each outcome must be mutually exclusive. The current loader does not yet maintain a separate tanker-exclusion count, so this three-way reconciliation is a required implementation change, not a claim about the present load log.

A monthly data-quality note should also be prepared for each source file. It should report rows read, loaded, set aside, and separately excluded; reason-code counts; duplicate records; missing or unmatched zone values; and other material data-quality issues. The current repository contains aggregate checks and reports, but the reviewed main branch does not yet provide a complete twelve-file set of these monthly notes.

## 6. Data model

The DuckDB reporting model uses dimensions, facts, a relationship table, and daily summaries. The key fields below reflect the current SQL definitions in the repository.

| Table | Key fields and purpose |
|---|---|
| `dim_category` | `category_id`, `category_name`, and `description`; contains the approved complaint categories. |
| `dim_zone` | `zone_id` and `zone_name`; retains distinct source zone labels and an Unallocated value. Do not consolidate labels until the approved mapping is received. |
| `dim_calendar` | `calendar_date`, `day`, `month`, `year`, `weekday`, `is_working_day`, and `is_public_holiday`; supplies the date and working-time attributes used by the measures. |
| `fact_complaints` | `complaint_id`, `registration_date`, `closure_date`, `resolved_date`, `resolved_date_source`, `category_id`, `zone_id`, `complaint_type`, `status`, `source`, `locality`, `source_month`, and `source_file`; contains complaint-level records for reporting. In the current pipeline, `complaint_id` is populated from source `COMP_NO`. |
| `fact_targets` | `target_id`, `category_id`, `target_duration`, `target_time_basis`, `effective_from`, `effective_to`, and `source_file`; stores approved targets and effective periods. The end date is exclusive. |
| `fact_incidents` | `incident_id`, `category_id`, `zone_id`, `locality`, `first_complaint_time`, `last_complaint_time`, and `complaint_count`; provides the incident-level structure when populated. |
| `bridge_incident_complaint` | `incident_id` and `complaint_id`; links individual complaints to incidents. |
| `daily_complaint_summary` | `summary_date`, `category_id`, `zone_id`, `complaints_opened`, `complaints_marked_resolved`, `complaints_marked_closed`, and `complaints_still_open`; supports daily activity reporting. |

The pipeline also uses operational tables for staged complaints, set-aside records, separately excluded service requests, and monthly load history. The `service_requests_excluded` table retains the source request reference, source row number, request type, registration date, zone, status, channel, locality, source month, and source filename; it excludes consumer names and mobile numbers. The load log records the source file, rows read, rows loaded, rows set aside, separately excluded service requests, and run time.

### Incident grouping design

The earlier design proposed grouping complaints into a common incident when they share the same complaint type/category, zone, and locality and are reported within a six-hour period. This is retained here as a **proposed grouping approach**, not as a separately reconfirmed client rule. The current repository creates the incident and complaint-link table structures, but the findings report states that they are not populated. The grouping logic and incident links must therefore be implemented and validated before any incident figures are reported. The confirmed incident resolution rule remains that an incident is resolved when at least 90% of its linked complaints are resolved.

The Week 4 Task 3 rebuild check records that eleven database tables are recreated during a clean rebuild.

**Category mapping note:** The current `dim_category` contains six approved categories. The complaint fact SQL matches source complaint types to those names after trimming and case normalisation; other category variations are not automatically mapped. Unknown values need an explicit review or mapping rule rather than being silently grouped.

**Calendar implementation note:** The current `sql/dim_calendar.sql` still contains comments describing the working-day values as provisional and inserts `NULL` for `is_public_holiday`. This is inconsistent with the instruction to use the working-day and holiday flags already available in the existing calendar. The SQL and calendar source must be aligned and verified before a new database rebuild is treated as final.

## 7. Performance measures and reporting outputs

The five core measures are defined separately for complaints and incidents:

| Measure | Definition |
|---|---|
| Volume | Number of distinct complaints or incidents registered in the selected period. |
| Median time to resolution | Median elapsed time from registration to RESOLVED for eligible records. |
| 90th percentile time to resolution (P90) | 90th percentile of elapsed time from registration to RESOLVED for eligible records. |
| Open backlog | Number of complaints or incidents unresolved at the reporting cut-off. An incident is resolved when at least 90% of its linked complaints are resolved. |
| Share resolved within target | Eligible resolved complaints or incidents that met the applicable target, divided by eligible resolved records assessed. |

For within-target measures, report the numerator and eligible denominator alongside the percentage. Keep actual, estimated, missing, and invalid resolution-date groups visible in data-quality reporting.

Additional complaint reporting includes leak repairs missing their target, leak repair target attainment by zone and month, daily complaint activity, daily backlog, complaint age for unresolved complaints, and the monthly regulatory return. Tanker deployments by zone remain a separate reporting output dependent on the outstanding deployment log. The formal monthly return must follow the client's prescribed format and filing requirements.

Display percentages in project reports and dashboards to one decimal place. Present whole-number figures in monthly regulatory returns where required by the regulator's reporting format.

Incident-level measures must not be inferred from complaint totals. The current findings report states that incident records and complaint-to-incident links are not populated; incident-level results are therefore not currently available.

## 8. Dashboard and findings report

The Streamlit dashboard supports complaint-performance analysis through reporting-period, complaint-category, and zone filters. Its current code includes headline measures, an area/zone complaint and backlog summary, a daily complaint trend, and zone/month leakage target-performance views. The earlier dashboard design also called for a ranked zone-performance table and daily backlog trend; these should remain part of the intended dashboard scope where the available output data supports them. Incident-level views must not be presented until incident records and links have been populated and validated.

The findings report covers November 2025 through October 2026 and answers the primary question about missed leak-repair targets by source zone label and monthly trend. It contains no more than six charts and no more than three recommendations.

The report must disclose important limitations, including inconsistent source zone labels, invalid date sequences, estimated or missing resolution dates, and the changed leakage target from 1 April 2026. It must not present unverified incident measures or imply that the tanker deployment analysis is complete while the tanker log is outstanding.

## 9. Privacy and data protection

- Customer names and mobile numbers must not appear in processed datasets, dashboards, reports, logs, screenshots, or GitHub submissions.
- Original raw monthly complaint files must remain outside version control.
- Processing must be performed on working copies; the original source files must not be modified.
- Shared outputs should contain only the fields and level of detail required for analysis and reporting.
- Dashboard exports and demonstration materials must be checked for personal information before sharing.

The Week 4 privacy and clean-rebuild check is documented in `reports/week4_task3_check.md`.

## 10. Implementation status and remaining actions

| Area | Current status |
|---|---|
| Twelve-month pipeline and database rebuild | Rebuild documented in the Week 4 Task 3 check. |
| Resolution endpoint and historical date estimation | Actual/estimated date handling is in the main pipeline; a targeted `RESOLVED_BEFORE_REG` validation change is prepared, pending test execution and clean rebuild. |
| Leak repair target change | Approved rule is documented and used in the analysis. |
| September UTC-to-IST conversion | Implemented in the main pipeline. |
| Zone label handling | Source labels remain separate pending the official locality-to-zone mapping. |
| Tanker request exclusion | A targeted pipeline change is prepared to store tanker requests separately and record their count; automated tests and a clean twelve-month rebuild are pending. |
| Tanker deployment reporting | Pending receipt of the separate tanker log. |
| Calendar holiday flags | SQL currently needs alignment with the instruction to use the existing calendar flags. |
| Incident-level measures | Not available until incident records and bridge links are populated and validated. |
| Incident grouping | The earlier six-hour same-type/category, zone, and locality rule is retained as a proposed design pending confirmation and implementation. |
| Source row lineage | Source file and month are retained; separate source row number, source category, source zone, and canonical duplicate link are not present in the current fact/set-aside schema. |
| Row-level validation codes | Resolution-before-registration, unknown category, invalid status, and invalid record structure checks require implementation or verification in the main pipeline. |
| Duplicate audit trail | Duplicate complaint numbers are detected, but a link from a set-aside duplicate to the retained canonical complaint is not currently stored. |
| Monthly data-quality notes | A per-file quality summary remains a reporting requirement; a full set of monthly notes is not present in the reviewed main branch. |
| Billing complaint treatment | Earlier design required valid billing complaints to be retained but excluded from measures; the current approved category dimension has no billing category, so treatment needs confirmation if such rows occur. |
| Complaint age | Retained from the earlier output scope as an additional analysis for unresolved complaints; not identified as a current dashboard measure in the reviewed app. |
| Category mapping | The six approved category names are matched after case/whitespace normalisation; a complete exception/mapping workflow for unknown category values still needs implementation. |
| Privacy checks | Documented in the Week 4 Task 3 check. |
| Docker packaging | A Dockerfile and README instructions exist. The image definition currently omits the SQL directory and its default command does not provide the required monthly filenames; end-to-end Docker execution is not verified. |
| Pandera validation | Dependency is listed, but integration into the main pipeline is not present in the reviewed code. |
| Parquet processing | README and dependency list mention Parquet/PyArrow; a current pipeline read/write step has not been verified. |
| GitHub Actions | No workflow files are present on the current main branch. |
| Technical review and final approval | Pending. |

## 11. Review and approval

This document records the current design, client-confirmed business rules, principal data model, and known implementation gaps. It is an updated draft for technical review, not a claim that every listed requirement has already been implemented.

Before final approval, the remaining implementation actions above should be completed, tested, and reflected in the pipeline and database rebuild evidence. The official locality-to-zone mapping and tanker deployment log remain client dependencies for their respective reporting outputs.
