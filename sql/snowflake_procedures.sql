-- ─────────────────────────────────────────────────────────────
-- Snowflake Schema + Stored Procedures
-- compliance-monitoring-microservice
-- ─────────────────────────────────────────────────────────────

CREATE DATABASE IF NOT EXISTS COMPLIANCE_DB;
CREATE SCHEMA IF NOT EXISTS COMPLIANCE_DB.MONITORING;

-- ── Exception Report Table ────────────────────────────────────
CREATE TABLE IF NOT EXISTS COMPLIANCE_DB.MONITORING.EXCEPTION_REPORT (
    ACCOUNT_ID              VARCHAR(20),
    BREACH_TYPE             VARCHAR(50),
    BREACH_COUNT            INTEGER,
    TOTAL_AMOUNT_FLAGGED    FLOAT,
    FIRST_BREACH            TIMESTAMP,
    LAST_BREACH             TIMESTAMP,
    LOADED_AT               TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
)
CLUSTER BY (BREACH_TYPE);

-- ── Breach Summary Table ──────────────────────────────────────
CREATE TABLE IF NOT EXISTS COMPLIANCE_DB.MONITORING.BREACH_SUMMARY (
    BREACH_TYPE             VARCHAR(50),
    TOTAL_BREACHES          INTEGER,
    ACCOUNTS_AFFECTED       INTEGER,
    TOTAL_VALUE_FLAGGED     FLOAT,
    REPORT_DATE             DATE DEFAULT CURRENT_DATE()
);

-- ── Raw Transactions Audit Log ────────────────────────────────
CREATE TABLE IF NOT EXISTS COMPLIANCE_DB.MONITORING.TXN_AUDIT_LOG (
    TXN_ID          VARCHAR(20),
    ACCOUNT_ID      VARCHAR(20),
    AMOUNT          FLOAT,
    TIMESTAMP       TIMESTAMP,
    TXN_TYPE        VARCHAR(10),
    IS_FLAGGED      BOOLEAN DEFAULT FALSE,
    LOADED_AT       TIMESTAMP DEFAULT CURRENT_TIMESTAMP()
);

-- ── STORED PROCEDURE: Source vs Reported Reconciliation ───────
CREATE OR REPLACE PROCEDURE COMPLIANCE_DB.MONITORING.RECONCILE()
RETURNS STRING
LANGUAGE SQL
AS
$$
DECLARE
    audit_count     INTEGER;
    flagged_count   INTEGER;
    report_count    INTEGER;
    result          STRING;
BEGIN
    SELECT COUNT(*)
        INTO audit_count
        FROM COMPLIANCE_DB.MONITORING.TXN_AUDIT_LOG;

    SELECT COUNT(*)
        INTO flagged_count
        FROM COMPLIANCE_DB.MONITORING.TXN_AUDIT_LOG
        WHERE IS_FLAGGED = TRUE;

    SELECT SUM(BREACH_COUNT)
        INTO report_count
        FROM COMPLIANCE_DB.MONITORING.EXCEPTION_REPORT;

    result := 'AUDIT_LOG: '     || audit_count   ||
              ' | FLAGGED: '    || flagged_count  ||
              ' | EXCEPTION_REPORT_TOTAL: ' || report_count ||
              ' | MATCH: '      || (flagged_count = report_count);
    RETURN result;
END;
$$;

-- ── STORED PROCEDURE: Daily Exception Report Refresh ─────────
CREATE OR REPLACE PROCEDURE COMPLIANCE_DB.MONITORING.REFRESH_EXCEPTION_REPORT()
RETURNS STRING
LANGUAGE SQL
AS
$$
BEGIN
    TRUNCATE TABLE COMPLIANCE_DB.MONITORING.EXCEPTION_REPORT;

    INSERT INTO COMPLIANCE_DB.MONITORING.EXCEPTION_REPORT
        (ACCOUNT_ID, BREACH_TYPE, BREACH_COUNT, TOTAL_AMOUNT_FLAGGED,
         FIRST_BREACH, LAST_BREACH)
    SELECT
        ACCOUNT_ID,
        'AUDIT_FLAGGED'         AS BREACH_TYPE,
        COUNT(TXN_ID)           AS BREACH_COUNT,
        ROUND(SUM(AMOUNT), 2)   AS TOTAL_AMOUNT_FLAGGED,
        MIN(TIMESTAMP)          AS FIRST_BREACH,
        MAX(TIMESTAMP)          AS LAST_BREACH
    FROM COMPLIANCE_DB.MONITORING.TXN_AUDIT_LOG
    WHERE IS_FLAGGED = TRUE
    GROUP BY ACCOUNT_ID;

    RETURN 'Exception report refreshed: ' || CURRENT_TIMESTAMP();
END;
$$;
