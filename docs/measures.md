# CivicPulse KJSL – Measure Definitions

These measure definitions have been reviewed and confirmed by the client, Rekha Chouhan.

All five measures must be reported separately for complaints and incidents.

1. **Complaint Volume:** The total number of distinct complaints and distinct incidents registered during the selected reporting period.

2. **Median Time to Close:** The median elapsed time from registration to RESOLVED, calculated separately for complaints and incidents.

3. **90th Percentile Time to Close (P90):** The 90th percentile of elapsed time from registration to RESOLVED, calculated separately for complaints and incidents.

4. **Open Backlog:** The number of complaints and incidents that remain unresolved at the reporting date. An incident is considered resolved when at least 90% of its linked complaints are resolved.

5. **Share Closed Within Target:** The percentage of resolved complaints and incidents that met their applicable service targets, calculated separately.

## Client-Confirmed Calculation Rules

- The resolution clock stops at **RESOLVED**, not CLOSED.
- For records before April 2026 where RESOLVED_DT is unavailable, estimate the resolution date using CLOSE_DT minus three days.
- Leak repair targets are 48 hours before 1 April 2026 and 24 hours from 1 April 2026.
- Incident-level measures must be calculated separately from complaint-level measures.
- An incident is resolved when at least 90% of its linked complaints are resolved.
