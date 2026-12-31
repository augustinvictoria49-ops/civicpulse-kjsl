# CivicPulse KJSL – Approved Measure Definitions and Calculation Rules

**Project:** CivicPulse – Service Analytics Platform  
**Client:** Kshipra Jal Seva Limited (KJSL)  
**Status:** Current working reference  
**Reporting period covered by the current analysis:** November 2025 – October 2026

This document records the performance measures and calculation rules to use in the CivicPulse analysis. It preserves the useful measure definitions from the earlier Week 3 Task 4 submission and incorporates the later client clarifications applied during the project.

## 1. Measures

All five measures are defined separately for complaints and incidents. Incident-level results must only be reported when incident records and complaint-to-incident links are populated and validated.

| Measure | Definition |
|---|---|
| **1. Volume** | The number of distinct complaints registered, and the number of distinct incidents recorded, during the selected reporting period. Report complaints and incidents separately. |
| **2. Median time to resolution** | The median elapsed time from registration to the RESOLVED event for eligible resolved complaints or incidents. Report complaints and incidents separately and apply the relevant time basis. |
| **3. 90th percentile time to resolution (P90)** | The 90th percentile of elapsed time from registration to the RESOLVED event for eligible resolved complaints or incidents. Report complaints and incidents separately and apply the relevant time basis. |
| **4. Open backlog** | The number of complaints or incidents that remain unresolved at the reporting cut-off. Report complaints and incidents separately. An incident is considered resolved when at least 90% of its linked complaints are resolved. |
| **5. Share resolved within target** | The percentage of eligible resolved complaints or incidents that met the applicable service target. Calculate separately for complaints and incidents, using only records eligible for target assessment. |

## 2. Resolution endpoint and date handling

- The resolution clock stops at **RESOLVED**, not CLOSED.
- `CLOSE_DT` is the system's automatic three-day close date. It is not, by itself, the actual resolution date.
- Use the actual `RESOLVED_DT` where it is available and valid.
- For records registered from November 2025 through March 2026, where an actual `RESOLVED_DT` is unavailable, the client-approved historical estimate is `CLOSE_DT` minus three days. Keep estimated dates distinguishable from actual dates.
- From April 2026 onward, if `RESOLVED_DT` is unavailable, leave the resolution date missing. Do not estimate it from `CLOSE_DT`.
- If a resolution date is earlier than the registration date, treat the record as a data error and set it aside with the appropriate reason code. Do not silently correct or reverse the dates.

## 3. Working-time and target rules

### 3.1 Working-time basis

- Monday through Saturday are working days.
- Sunday is a non-working day.
- Apply the working-day and holiday flags already available in the project's calendar dimension.
- The normal office working hours specified in the BRD are 10:00 AM to 5:30 PM.
- Sewer overflow and no-water complaints use a 24-hour clock rather than the normal office-hours basis, as specified in the project requirements.

### 3.2 Leak repair target

The applicable leakage repair target is selected using the complaint registration date:

| Complaint registration date | Leak repair target |
|---|---:|
| Before 1 April 2026 | 48 working hours |
| On or after 1 April 2026 | 24 working hours |

Assess target compliance using the applicable target and the approved time basis. Do not compare the two periods as though the target duration remained unchanged.

## 4. Calculation population and interpretation

- Calculate resolution-time measures only for records with usable registration and resolution timestamps and valid date order.
- Calculate the within-target share using eligible resolved records for which the applicable target can be assessed. State the eligible denominator and the number meeting target alongside the percentage.
- Keep missing resolution dates, estimated resolution dates, invalid date-order records, and other exclusions visible in data-quality reporting. Do not silently include them in performance denominators.
- Keep complaint-level and incident-level measures separate. Do not infer incident performance from complaint totals.
- The current findings report records that incident tables and complaint-to-incident links are not yet populated. Therefore, incident-level results are not currently available and must not be presented as zero performance or as evidence that no incidents occurred.

## 5. Relationship to earlier Week 3 Task 4 files

The earlier `sql/review_figures.sql` file is retained only as historical review material on its original branch. It uses old field names and calendar-hour calculations and must not be treated as the current production calculation query without revalidation against the current database schema and approved working-time rules.

The earlier client-confirmation note also predates later resolution-date clarification. In particular, the `CLOSE_DT` minus three days estimate applies only to the November 2025–March 2026 period when `RESOLVED_DT` is unavailable; it must not be applied from April 2026 onward.

This document is a definitions reference. It does not claim that incident-level metrics or the historical SQL queries have been implemented and validated.
