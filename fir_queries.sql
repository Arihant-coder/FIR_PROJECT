-- ============================================================
--  Police FIR Tracking System — SQL Analysis Queries
--  Run these directly in psql or any PostgreSQL client
--  (DBeaver, pgAdmin, TablePlus, etc.)
-- ============================================================


-- ──────────────────────────────────────────
-- Q1. Total FIR count by status
-- ──────────────────────────────────────────
SELECT
    status,
    COUNT(*) AS total_firs
FROM fir_records
GROUP BY status
ORDER BY total_firs DESC;


-- ──────────────────────────────────────────
-- Q2. Top 5 most common crime types
-- ──────────────────────────────────────────
SELECT
    crime_type,
    COUNT(*) AS total_firs
FROM fir_records
GROUP BY crime_type
ORDER BY total_firs DESC
LIMIT 5;


-- ──────────────────────────────────────────
-- Q3. FIR count by district
-- ──────────────────────────────────────────
SELECT
    district,
    COUNT(*) AS total_firs
FROM fir_records
GROUP BY district
ORDER BY total_firs DESC;


-- ──────────────────────────────────────────
-- Q4. Officer workload (total + open cases)
-- ──────────────────────────────────────────
SELECT
    officer_assigned,
    COUNT(*)                                      AS total_cases,
    COUNT(*) FILTER (WHERE status = 'OPEN')       AS open_cases,
    COUNT(*) FILTER (WHERE status = 'CLOSED')     AS closed_cases
FROM fir_records
GROUP BY officer_assigned
ORDER BY total_cases DESC;


-- ──────────────────────────────────────────
-- Q5. Monthly FIR filing trend
-- ──────────────────────────────────────────
SELECT
    TO_CHAR(date_filed, 'YYYY-MM') AS month,
    COUNT(*)                        AS firs_filed
FROM fir_records
WHERE date_filed IS NOT NULL
GROUP BY month
ORDER BY month;


-- ──────────────────────────────────────────
-- Q6. Open FIRs older than 60 days
--     (cases needing urgent attention)
-- ──────────────────────────────────────────
SELECT
    fir_number,
    date_filed,
    crime_type,
    location,
    officer_assigned,
    CURRENT_DATE - date_filed AS days_open
FROM fir_records
WHERE status = 'OPEN'
  AND date_filed < CURRENT_DATE - INTERVAL '60 days'
ORDER BY date_filed ASC;


-- ──────────────────────────────────────────
-- Q7. Crime type breakdown per district
-- ──────────────────────────────────────────
SELECT
    district,
    crime_type,
    COUNT(*) AS total
FROM fir_records
GROUP BY district, crime_type
ORDER BY district, total DESC;


-- ──────────────────────────────────────────
-- Q8. Resolution rate (% closed) per district
-- ──────────────────────────────────────────
SELECT
    district,
    COUNT(*)                                        AS total,
    COUNT(*) FILTER (WHERE status = 'CLOSED')       AS closed,
    ROUND(
        100.0 * COUNT(*) FILTER (WHERE status = 'CLOSED') / COUNT(*),
        1
    ) AS closure_rate_pct
FROM fir_records
GROUP BY district
ORDER BY closure_rate_pct DESC;


-- ──────────────────────────────────────────
-- Q9. Search FIRs by complainant name
--     (replace the search string as needed)
-- ──────────────────────────────────────────
SELECT
    fir_number,
    date_filed,
    complainant_name,
    crime_type,
    status
FROM fir_records
WHERE LOWER(complainant_name) LIKE LOWER('%Sharma%')
ORDER BY date_filed DESC;


-- ──────────────────────────────────────────
-- Q10. All FIRs involving a specific accused
-- ──────────────────────────────────────────
SELECT
    fir_number,
    date_filed,
    complainant_name,
    accused_name,
    crime_type,
    status,
    officer_assigned
FROM fir_records
WHERE LOWER(accused_name) LIKE LOWER('%Anil%')
ORDER BY date_filed DESC;
