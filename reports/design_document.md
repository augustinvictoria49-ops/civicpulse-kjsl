# CIVICPULSE PROJECT-Data Design Document

**Client:** Kshipra Jal Seva Limited (KJSL)
**Project:** CivicPulse
**Prepared by:** Ucheoma Victoria Augustine
**Status:** Draft for review

## 1. Introduction

The purpose of this project is to organise KJSL's complaint data so that the company can understand how complaints are handled across its 12 zones.

The project will use twelve monthly complaint files covering November 2025 to October 2026.

The main question we want to answer is:

Which zones miss the leak repair target most often, and is performance getting better or worse over the twelve months?

## 2. Tools We Will Use

| Tool | What we will use it for |
|---|---|
| Python | Reading, cleaning, validating, and processing complaint files. |
| Pandas | Reading, organising, and transforming complaint data. |
| DuckDB | Storing and querying the processed complaint data. |
| SQL | Creating tables, querying data, and calculating the required measures. |
| Pandera | Checking the data against defined validation rules. |
| Parquet | Storing processed data in an efficient file format. |
| Streamlit | Building the interactive dashboard. |
| Docker | Packaging the application and its dependencies for consistent execution. |
| GitHub Actions | Automating project checks and supporting the development workflow. |

## 3. Proposed DuckDB Tables

We plan to create the following tables in DuckDB.

### 3.1 Complaints Table

This table will contain the main information about each complaint received by KJSL. It will serve as the main record for tracking complaints, monitoring their status, calculating resolution times, and analysing service performance across the different zones.

| Column Name | Description |
|---|---|
| complaint_id | A unique internal identifier assigned to each complaint record in the processed database. |
| source_comp_no | The original complaint number provided in the monthly source file. |
| registration_date | The date and time the complaint was registered. |
| closure_date | The date and time the complaint was closed. |
| resolved_date | The date and time the complaint was marked as resolved. |
| category_id | Identifies the type of complaint. |
| zone_id | Identifies the zone where the complaint was registered. |
| status | The current status of the complaint. |
| source | The channel through which the complaint was received. |
| locality | The area where the complaint was reported. |
| source_month | The month of the original complaint file. |
| source_file | The name of the original monthly file from which the record was obtained. |
| source_row_number | The original row position of the record in its source file. |
| source_category | The original complaint category value from the monthly source file. |
| source_zone | The original zone value from the monthly source file. |

**Note:** The RESOLVED_DT field is only available in the monthly complaint files from April 2026 onward. The availability of resolution-date information in the earlier monthly files will need to be reviewed before finalising the resolution-time calculations.

The original complaint number will be retained to support duplicate identification. The internal complaint identifier will be used to uniquely identify records in the processed database.

Customer names and phone numbers will not be included in this processed table.

### 3.2 Categories Table

This table will contain the standardised list of complaint categories used by KJSL. It will help ensure that complaints with different spellings or variations of the same category are grouped consistently during analysis.

| Column Name | Description |
|---|---|
| category_id | A unique identifier assigned to each standardised complaint category. |
| category_name | The approved standard name of the complaint category. |
| description | A short explanation of the complaint category. |

During data cleaning, category names from the original monthly files will be checked and matched to the approved standard category names. This will ensure that variations in spelling do not cause the same complaint type to be counted as different categories.

### 3.3 Zones Table

This table will contain the standardised list of KJSL's 12 operating zones. It will help ensure that complaints are assigned to the correct zones during data processing and reporting.

| Column Name | Description |
|---|---|
| zone_id | A unique identifier assigned to each zone. |
| zone_name | The approved standard name of the operating zone. |

During data cleaning, zone names from the monthly complaint files will be checked and matched to the approved zone names. Different spellings or variations of the same zone name will be standardised.

An additional zone named **Unallocated** will be included for complaints with missing or unmatched zone information.

The assignment of non-consumer complaints to zones will remain subject to clarification.

### 3.4 Calendar Table

The Calendar Table will contain date and working-day information required for calculating complaint resolution times, daily complaint figures, and monthly performance.

It will help the system identify working days, weekends, and public holidays when calculating the time taken to resolve complaints.

| Column Name | Description |
|---|---|
| calendar_date | The specific calendar date. |
| day | The day of the month. |
| month | The month number. |
| year | The calendar year. |
| weekday | The name of the day of the week. |
| is_working_day | Indicates whether the date is a normal working day. |
| is_public_holiday | Indicates whether the date is an official public holiday. |

**Working Time Rules:**

- Normal working hours are 10:00 AM to 5:30 PM, Monday to Saturday.
- Sundays are not counted as working days.
- Public holidays are excluded when calculating working time.
- Sewer overflow and no-water complaints use a 24-hour clock rather than normal working hours.

These rules will be applied when calculating resolution times, based on the complaint category and the approved business requirements.

### 3.5 Daily Complaint Summary Table

The Daily Complaint Summary Table will provide a daily overview of complaint activities across different categories and zones. It will help the team monitor complaints received, resolved, closed, and still outstanding each day.

| Column Name | Description |
|---|---|
| summary_date | The date on which the complaint activity is recorded. |
| category_id | The unique identifier for the complaint category. |
| zone_id | The unique identifier for the zone. |
| complaints_opened | The number of complaints registered on that date. |
| complaints_marked_resolved | The number of complaints marked as resolved on that date. |
| complaints_marked_closed | The number of complaints marked as closed on that date. |
| complaints_still_open | The number of complaints that remain open at the end of the reporting day. |

The daily summary will be grouped by date, complaint category, and zone.

**Note:** The final rule for determining whether a complaint is considered resolved or closed remains subject to confirmation. The daily summary will preserve these events separately until the business rule is confirmed.
The calculation of complaints still open at the end of each day will follow the final agreed complaint status and resolution rules.

### 3.6 Incidents Table

The Incidents Table will group related complaints that may be connected to the same service problem. This will help KJSL identify situations where multiple customers report the same issue within a short period.

Complaints will be grouped based on the same complaint type, zone, and locality when they are reported within a six-hour period.

| Column Name | Description |
|---|---|
| incident_id | A unique identifier assigned to each incident. |
| category_id | The complaint category associated with the incident. |
| zone_id | The zone where the incident was reported. |
| locality | The locality where the complaints were reported. |
| first_complaint_time | The date and time the first related complaint was registered. |
| last_complaint_time | The date and time the most recent related complaint was registered. |
| complaint_count | The total number of complaints linked to the incident. |

**Note:** The final rule for determining when an incident is considered resolved has not yet been confirmed and will remain subject to clarification.

### 3.7 Incident Complaint Link Table

This table will link individual complaints to the incidents they belong to. It will allow the team to identify which complaints have been grouped together as part of the same service problem.

| Column Name | Description |
|---|---|
| incident_id | The unique identifier of the incident. |
| complaint_id | The unique internal identifier of the complaint linked to the incident. |

Each row in this table will represent a link between a complaint and an incident. This will allow the team to analyse incidents while retaining the details of the individual complaints.

### 3.8 Targets Table

The Targets Table will store the approved complaint resolution targets provided in the targets file. It will allow the system to identify the applicable resolution target for each complaint when calculating resolution performance.

| Column Name | Description |
|---|---|
| target_id | A unique identifier assigned to each resolution target record. |
| category_id | Identifies the complaint category to which the target applies. |
| target_duration | The approved time allowed for resolving the complaint. |
| target_time_basis | Indicates whether the target is measured using normal working hours or a 24-hour clock. |
| effective_from | The date from which the target becomes applicable. |
| effective_to | The date on which the target stops being applicable, where applicable. |
| source_file | The name of the targets file from which the target information was obtained. |

The target values and their applicable dates will be taken from the approved targets file. Where targets have changed during the reporting period, the applicable target will be selected using the date and assignment rule confirmed by the business.

The final structure and mapping of the targets will be confirmed after reviewing the targets file and clarifying any outstanding business requirements.

## 4. Data Checks and Reason Codes

Before complaint records are loaded into the database, they will be checked to ensure that they follow the expected data structure and meet the required data-quality rules.

Every source record that is not loaded into the complaint dataset will be set aside and assigned an appropriate reason code or classification. This includes records that fail validation and valid source records that are excluded from the complaint dataset.

The proposed validation reason codes are listed below:

| Reason Code | Description |
|---|---|
| MISSING_COMP_NO | The complaint record has no original complaint number. |
| INVALID_REG_DATE | The registration date is missing or cannot be interpreted. |
| INVALID_CLOSE_DATE | A provided closure date cannot be interpreted. |
| CLOSE_BEFORE_REG | The closure date is earlier than the registration date. |
| UNKNOWN_CATEGORY | The complaint category cannot be matched to an approved category. |
| INVALID_STATUS | The complaint status is missing or does not match an accepted status. |
| INVALID_RECORD_STRUCTURE | The record does not follow the expected data structure and cannot be processed correctly. |

The reason codes listed above will be reviewed and finalised during data validation.

**Additional Handling Rules:**

- Records with missing or unmatched zones will be assigned to Unallocated rather than rejected for that reason alone.
- TEST records will be set aside and excluded from the complaint dataset because they are not genuine complaints.
- Valid billing complaints will be retained in the database but excluded from all agreed measures.
- Duplicate complaints reported through different channels will be identified so that the same complaint is not counted more than once. Duplicate source rows that are not loaded separately will be set aside and linked to the retained complaint record where a match is confirmed.
- Blank closure dates will be allowed for complaints that are still open.
- Original source records will be retained separately so that loaded, excluded, duplicated, and validation-failed records can be traced back to their source files.

The reason or classification assigned to each source record will support the loading log and monthly data-quality reporting.

## 5. Row Checking and Counting

Every monthly complaint file will be checked during the loading process to ensure that all source records are properly accounted for.

The system will maintain a loading log for each file and record the following information:

| Item | Description |
|---|---|
| File Name | The name of the monthly file being processed. |
| Rows Read | The total number of records read from the original file. |
| Rows Loaded | The number of valid complaint records successfully loaded into the database. |
| Rows Set Aside | The number of source records not loaded into the complaint dataset. This includes records that fail validation, TEST records, and duplicate channel entries. |
| Load Date and Time | The date and time the file was processed. |

Each source row must have one processing outcome: loaded or set aside. These outcomes must not overlap.

**Row Reconciliation Rule:**

Rows Read = Rows Loaded + Rows Set Aside

Records set aside will be assigned appropriate reason codes or classifications to distinguish between validation failures, TEST records, and duplicate channel entries. This will allow the team to understand why each record was not loaded.

Valid billing complaints will be retained in the database and counted as loaded records. However, they will be excluded from all agreed measures.

The loading process will support loading monthly files in any order and repeat processing without creating duplicate records or losing previously applied corrections.

Duplicate source rows will be recorded in the processing log and linked to the retained complaint record where a duplicate match is confirmed.

**Monthly Data-Quality Note:**

A data-quality note will be prepared for each monthly file after processing. It will summarise:

- The total number of source records read, loaded, and set aside.
- The main validation errors and their reason codes.
- Missing or unmatched zone information.
- Duplicate channel entries and TEST records identified.
- Other significant data-quality issues found during processing.

The note will help the team monitor data quality across all twelve monthly files and identify recurring problems that may affect the analysis.

## 6. Main Measures and Project Outputs

The project will use the following measures to monitor complaint volumes, resolution performance, and service delivery across KJSL's 12 zones.

| Measure | Description |
|---|---|
| Total Complaints Registered | The total number of eligible complaints registered during the reporting period. |
| Total Complaints Resolved | The total number of eligible complaints recorded as resolved during the reporting period. |
| Total Open Complaints | The number of eligible complaints that remain unresolved at the reporting date. |
| Median Resolution Time | The middle resolution time when completed eligible complaint resolution times are arranged from shortest to longest. |
| 90th Percentile Resolution Time (P90) | The resolution time within which 90% of completed eligible complaints fall. |
| Within-Target Resolution Rate | The percentage of eligible complaints resolved within their approved target time. |
| Leak Repair Complaints Missing Target | The number of eligible leak repair complaints that exceed their approved resolution target. |
| Leak Repair Target Achievement Rate | The percentage of eligible leak repair complaints resolved within their approved resolution target. |
| Monthly Zone Performance | A month-by-month comparison of leak repair target achievement across the 12 zones. |
| Daily Complaint Activity | Daily counts of complaints opened, resolved, closed, and still open, grouped by complaint category and zone. |
| Daily Backlog | The number of eligible complaints that remain open at the end of each day. |
| Complaint Age | The amount of time an unresolved complaint has remained open. |
| Monthly Regulator Return | A monthly summary of complaints by complaint type for regulatory reporting. |

**Calculation Requirements:**

1. Resolution times will be calculated using the applicable working-hour rules and approved complaint resolution targets.
2. Public holidays will be excluded from normal working-time calculations.
3. Sewer overflow and no-water complaints will use a 24-hour clock.
4. TEST records and duplicate channel entries will not be counted more than once as complaints.
5. Billing complaints will be excluded from all measures but retained in the database.
6. Leak repair performance will be compared across zones and months to identify where targets are missed most often and whether performance is improving or declining.
7. Percentages in project reports and dashboards will be displayed to one decimal place.
8. Monthly regulator returns will use whole-number figures, as required by the reporting requirements.

The final calculation rules will take into account the outstanding business questions, including whether the resolution clock stops at RESOLVED or CLOSED and how applicable resolution targets are assigned.

### 6.1 Dashboard Requirements

The Streamlit dashboard will provide an interactive view of complaint volumes, service performance, and outstanding complaints.

The dashboard will include:

- Filters for the relevant reporting period, complaint category, and zone.
- A ranked zone performance table showing leak repair target achievement.
- A daily complaint trend showing complaint activity over time.
- A backlog trend showing how the number of outstanding complaints changes over time.

The dashboard will support the comparison of zone performance and help identify areas where service targets are frequently missed.

### 6.2 Findings Report

A findings report will be prepared to communicate the main results of the analysis.

The report will:

- Present the key findings from the twelve-month complaint dataset.
- Include no more than six charts.
- Provide no more than three recommendations based on the findings.
- Highlight important trends in leak repair performance across the zones.

The findings and recommendations will be based on the results of the completed analysis.

## 7. Outstanding Questions

The following business requirements still need clarification. These questions may affect data processing, resolution-time calculations, incident analysis, and service performance reporting.

| No. | Outstanding Question | Why It Matters |
|---|---|---|
| 1 | Should complaint resolution time stop when a complaint is marked RESOLVED or CLOSED? | This determines which date and time will be used to calculate resolution time. |
| 2 | What should determine when an incident is considered resolved? | This is needed to measure incident resolution and reporting accurately. |
| 3 | Have complaint resolution targets changed during the twelve-month period? | This ensures that complaints are assessed against the correct targets for each period. |
| 4 | How should non-consumer complaints be assigned to zones? | This ensures that non-consumer complaints are correctly classified for zone reporting. |
| 5 | How should tanker requests be classified and measured? | This ensures consistent treatment of tanker-related requests in the analysis. |
| 6 | How should the different structure of the September 2026 file be handled? | This ensures that September records are correctly mapped and loaded. |

These questions will remain open until the relevant requirements are clarified. Any decisions made will be documented before they are applied to the final analysis.

## 8. Data Protection

Customer information must be protected throughout the CivicPulse project. The following data protection measures will be applied:

1. Customer names and phone numbers must never appear in processed datasets, dashboards, reports, loading logs, screenshots, or GitHub submissions.
2. Original raw monthly complaint files must be kept separate and must never be uploaded to GitHub.
3. Original raw complaint files must never be modified. All data cleaning and processing will be carried out on separate working copies.
4. Only the information required for data processing, analysis, and reporting will be included in the processed datasets.
5. Files shared for review, testing, or demonstration must not expose customers' personal information.
6. Processed data and project outputs must be handled carefully to prevent unauthorised access or disclosure.

These measures will help protect customer privacy and ensure that project outputs are safe to use and share.

## 9. Review and Approval

This document presents the proposed data structure, validation rules, loading process, and performance measures for the CivicPulse project.

The design will be reviewed to ensure that it meets the requirements outlined in the Business Requirements Document (BRD) and can be implemented using the proposed project tools.

Any outstanding questions, technical issues, or changes identified during the review will be documented and addressed before final approval.

| Review Item | Status |
|---|---|
| Design Document Prepared | Completed |
| Technical Review | Pending |
| Business Requirements Confirmation | Pending |
| Final Approval | Pending |

The document will remain a draft until the required reviews and approval have been completed.