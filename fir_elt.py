"""
=============================================================
  Police FIR Tracking System — ETL Pipeline
  Beginner-friendly, step-by-step script
=============================================================

REQUIREMENTS
  pip install pandas psycopg2-binary sqlalchemy python-dotenv

HOW TO RUN
  1. Start PostgreSQL and create a database called 'fir_db'
  2. Copy .env.example to .env and fill in your credentials
  3. Run:  python fir_etl.py
=============================================================
"""

import pandas as pd
from sqlalchemy import create_engine, text
import os
from datetime import datetime

# ─────────────────────────────────────────────────────────────
# STEP 0 — Configuration
# ─────────────────────────────────────────────────────────────

# Database connection settings
# Change these to match your PostgreSQL setup
DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "database": "fir_db",
    "user": "postgres",          # your PostgreSQL username
    "password": "1234", # your PostgreSQL password
}

CSV_FILE = "fir_data.csv"       # path to the input CSV


def get_db_engine(config: dict):
    """Create a SQLAlchemy engine to connect to PostgreSQL."""
    url = (
        f"postgresql+psycopg2://{config['user']}:{config['password']}"
        f"@{config['host']}:{config['port']}/{config['database']}"
    )
    engine = create_engine(url)
    print("✅ Database connection created.")
    return engine


# ─────────────────────────────────────────────────────────────
# STEP 1 — Extract: Load CSV into a DataFrame
# ─────────────────────────────────────────────────────────────

def extract(filepath: str) -> pd.DataFrame:
    """
    Read the CSV file into a Pandas DataFrame.
    This is the EXTRACT phase of ETL.
    """
    print(f"\n📂 [EXTRACT] Loading CSV: {filepath}")
    df = pd.read_csv(filepath)

    print(f"   Rows loaded   : {len(df)}")
    print(f"   Columns found : {list(df.columns)}")
    print("\n   First 3 rows preview:")
    print(df.head(3).to_string(index=False))

    return df


# ─────────────────────────────────────────────────────────────
# STEP 2 — Transform: Clean & Standardise Data
# ─────────────────────────────────────────────────────────────

def transform(df: pd.DataFrame) -> pd.DataFrame:
    """
    Clean and standardise the raw data.
    This is the TRANSFORM phase of ETL.

    Steps performed:
      2a. Strip leading/trailing whitespace from all string columns
      2b. Standardise text case (Title Case for names, UPPER for status)
      2c. Parse date_filed to proper datetime
      2d. Fill missing accused names with 'Unknown'
      2e. Validate status values
      2f. Remove duplicate FIR numbers
      2g. Add an etl_loaded_at timestamp column
    """
    print("\n🔧 [TRANSFORM] Cleaning data...")

    # 2a — Strip whitespace from all string columns
    str_cols = df.select_dtypes(include="object").columns
    df[str_cols] = df[str_cols].apply(lambda col: col.str.strip())
    print("   ✔ Stripped whitespace from all text columns")

    # 2b — Standardise case
    df["complainant_name"]  = df["complainant_name"].str.title()
    df["accused_name"]      = df["accused_name"].str.title()
    df["crime_type"]        = df["crime_type"].str.title()
    df["location"]          = df["location"].str.title()
    df["district"]          = df["district"].str.title()
    df["status"]            = df["status"].str.upper()
    df["fir_number"]        = df["fir_number"].str.upper()
    print("   ✔ Standardised text case")

    # 2c — Parse date_filed to datetime
    df["date_filed"] = pd.to_datetime(df["date_filed"], errors="coerce")
    bad_dates = df["date_filed"].isna().sum()
    if bad_dates:
        print(f"   ⚠  {bad_dates} rows had unparseable dates — set to NaT")
    else:
        print("   ✔ Parsed all dates successfully")

    # 2d — Fill missing accused names
    missing_accused = df["accused_name"].isna().sum()
    df["accused_name"] = df["accused_name"].fillna("Unknown")
    print(f"   ✔ Filled {missing_accused} missing accused names with 'Unknown'")

    # 2e — Validate status values
    valid_statuses = {"OPEN", "CLOSED", "UNDER INVESTIGATION"}
    # Map common variants
    status_map = {
        "UNDER_INVESTIGATION": "UNDER INVESTIGATION",
        "IN PROGRESS": "UNDER INVESTIGATION",
    }
    df["status"] = df["status"].replace(status_map)
    invalid_mask = ~df["status"].isin(valid_statuses)
    invalid_count = invalid_mask.sum()
    if invalid_count:
        print(f"   ⚠  {invalid_count} rows had invalid status — setting to 'OPEN'")
        df.loc[invalid_mask, "status"] = "OPEN"
    else:
        print("   ✔ All status values are valid")

    # 2f — Remove duplicate FIR numbers (keep first occurrence)
    dupes = df.duplicated(subset=["fir_number"]).sum()
    df = df.drop_duplicates(subset=["fir_number"], keep="first")
    if dupes:
        print(f"   ✔ Removed {dupes} duplicate FIR records")
    else:
        print("   ✔ No duplicate FIR numbers found")

    # 2g — Add ETL load timestamp
    df["etl_loaded_at"] = datetime.utcnow()
    print("   ✔ Added etl_loaded_at timestamp")

    print(f"\n   Rows after cleaning: {len(df)}")
    return df


# ─────────────────────────────────────────────────────────────
# STEP 3 — Load: Store Data in PostgreSQL
# ─────────────────────────────────────────────────────────────

def create_table(engine):
    """Create the fir_records table if it does not already exist."""
    create_sql = """
    CREATE TABLE IF NOT EXISTS fir_records (
        id               SERIAL PRIMARY KEY,
        fir_number       VARCHAR(50) UNIQUE NOT NULL,
        date_filed       DATE,
        complainant_name VARCHAR(100),
        accused_name     VARCHAR(100),
        crime_type       VARCHAR(50),
        location         VARCHAR(100),
        district         VARCHAR(100),
        status           VARCHAR(30),
        officer_assigned VARCHAR(100),
        description      TEXT,
        etl_loaded_at    TIMESTAMP
    );
    """
    with engine.connect() as conn:
        conn.execute(text(create_sql))
        conn.commit()
    print("   ✔ Table 'fir_records' is ready")


def load(df: pd.DataFrame, engine) -> int:
    """
    Write the cleaned DataFrame to PostgreSQL.
    This is the LOAD phase of ETL.

    Uses if_exists='append' so we don't wipe existing data.
    Duplicate fir_numbers are caught by the UNIQUE constraint.
    """
    print("\n💾 [LOAD] Writing data to PostgreSQL...")

    create_table(engine)

    # Select only the columns our table expects
    cols_to_load = [
        "fir_number", "date_filed", "complainant_name", "accused_name",
        "crime_type", "location", "district", "status",
        "officer_assigned", "description", "etl_loaded_at",
    ]
    df_to_load = df[cols_to_load]

    try:
        rows_written = df_to_load.to_sql(
            name="fir_records",
            con=engine,
            if_exists="append",   # append to existing data
            index=False,          # don't write the DataFrame index
            method="multi",       # batch insert for speed
        )
        print(f"   ✔ Inserted {rows_written} rows into 'fir_records'")
        return rows_written
    except Exception as e:
        # Common error: duplicate fir_number violating UNIQUE constraint
        print(f"   ⚠  Load error (data may already exist): {e}")
        return 0


# ─────────────────────────────────────────────────────────────
# STEP 4 — Analyse: Run SQL Queries
# ─────────────────────────────────────────────────────────────

def run_analysis(engine):
    """
    Run a set of simple analytical SQL queries and print results.
    """
    print("\n📊 [ANALYSIS] Running SQL queries...\n")

    queries = {

        # Q1 — How many FIRs are in each status category?
        "FIRs by Status": """
            SELECT
                status,
                COUNT(*) AS total_firs
            FROM fir_records
            GROUP BY status
            ORDER BY total_firs DESC;
        """,

        # Q2 — Which crime types appear most often?
        "Top Crime Types": """
            SELECT
                crime_type,
                COUNT(*) AS total_firs
            FROM fir_records
            GROUP BY crime_type
            ORDER BY total_firs DESC
            LIMIT 5;
        """,

        # Q3 — Which district has the most FIRs?
        "FIRs per District": """
            SELECT
                district,
                COUNT(*) AS total_firs
            FROM fir_records
            GROUP BY district
            ORDER BY total_firs DESC;
        """,

        # Q4 — Which officer handles the most cases?
        "Workload per Officer": """
            SELECT
                officer_assigned,
                COUNT(*) AS case_count,
                COUNT(*) FILTER (WHERE status = 'OPEN') AS open_cases
            FROM fir_records
            GROUP BY officer_assigned
            ORDER BY case_count DESC;
        """,

        # Q5 — Monthly filing trend
        "Monthly Filing Trend": """
            SELECT
                TO_CHAR(date_filed, 'YYYY-MM') AS month,
                COUNT(*) AS firs_filed
            FROM fir_records
            WHERE date_filed IS NOT NULL
            GROUP BY month
            ORDER BY month;
        """,

        # Q6 — Open FIRs older than 60 days (need attention)
        "Open FIRs > 60 Days Old": """
            SELECT
                fir_number,
                date_filed,
                crime_type,
                location,
                officer_assigned
            FROM fir_records
            WHERE status = 'OPEN'
              AND date_filed < CURRENT_DATE - INTERVAL '60 days'
            ORDER BY date_filed ASC;
        """,
    }

    with engine.connect() as conn:
        for title, sql in queries.items():
            print(f"{'─'*55}")
            print(f"  {title}")
            print(f"{'─'*55}")
            result_df = pd.read_sql(text(sql), conn)
            if result_df.empty:
                print("  (no results)\n")
            else:
                print(result_df.to_string(index=False))
                print()


# ─────────────────────────────────────────────────────────────
# MAIN — Orchestrate the Pipeline
# ─────────────────────────────────────────────────────────────

def main():
    print("=" * 55)
    print("  Police FIR Tracking System — ETL Pipeline")
    print("=" * 55)

    # Connect to PostgreSQL
    engine = get_db_engine(DB_CONFIG)

    # ETL pipeline
    raw_df       = extract(CSV_FILE)          # Step 1: Load CSV
    cleaned_df   = transform(raw_df)          # Step 2: Clean data
    load(cleaned_df, engine)                  # Step 3: Store in DB

    # Analysis
    run_analysis(engine)                      # Step 4: Run queries

    print("=" * 55)
    print("  Pipeline complete!")
    print("=" * 55)


if __name__ == "__main__":
    main()