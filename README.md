# Police FIR Tracking System — Setup Guide

A beginner-friendly ETL pipeline using Python, Pandas, and PostgreSQL.

---

## Project Structure

```
fir_data.csv        ← Sample input data (20 FIR records)
fir_etl.py          ← Main ETL script (Extract → Transform → Load → Analyse)
fir_queries.sql     ← Standalone SQL queries for pgAdmin / DBeaver
README.md           ← This file
```

---

## Prerequisites

### 1. Install Python packages

```bash
pip install pandas psycopg2-binary sqlalchemy
```

### 2. Install & start PostgreSQL

If you don't have PostgreSQL yet:

- **Windows**: Download from https://www.postgresql.org/download/windows/
- **macOS**:  `brew install postgresql && brew services start postgresql`
- **Linux**:  `sudo apt install postgresql && sudo service postgresql start`

### 3. Create the database

Open a terminal and run:

```bash
psql -U postgres
```

Then inside psql:

```sql
CREATE DATABASE fir_db;
\q
```

---

## Configuration

Open `fir_etl.py` and edit the `DB_CONFIG` dictionary at the top:

```python
DB_CONFIG = {
    "host":     "localhost",
    "port":     5432,
    "database": "fir_db",
    "user":     "postgres",          # your PostgreSQL username
    "password": "your_password",     # ← change this
}
```

---

## Running the Pipeline

```bash
python fir_etl.py
```

**What happens:**

| Step | Phase     | What it does                                         |
|------|-----------|------------------------------------------------------|
| 1    | Extract   | Reads `fir_data.csv` into a Pandas DataFrame         |
| 2    | Transform | Strips whitespace, fixes case, fills missing values  |
| 3    | Load      | Creates `fir_records` table and inserts cleaned data |
| 4    | Analyse   | Runs 6 SQL queries and prints results                |

---

## Expected Output (summary)

```
=======================================================
  Police FIR Tracking System — ETL Pipeline
=======================================================
✅ Database connection created.

📂 [EXTRACT] Loading CSV: fir_data.csv
   Rows loaded   : 20
   Columns found : ['fir_number', 'date_filed', ...]

🔧 [TRANSFORM] Cleaning data...
   ✔ Stripped whitespace from all text columns
   ✔ Standardised text case
   ✔ Parsed all dates successfully
   ✔ Filled 5 missing accused names with 'Unknown'
   ✔ All status values are valid
   ✔ No duplicate FIR numbers found
   ✔ Added etl_loaded_at timestamp
   Rows after cleaning: 20

💾 [LOAD] Writing data to PostgreSQL...
   ✔ Table 'fir_records' is ready
   ✔ Inserted 20 rows into 'fir_records'

📊 [ANALYSIS] Running SQL queries...
...
```

---

## Running Queries Manually

You can also run `fir_queries.sql` in any SQL client:

- **pgAdmin** — paste queries into the Query Tool
- **DBeaver** — open the SQL editor
- **psql** terminal:
  ```bash
  psql -U postgres -d fir_db -f fir_queries.sql
  ```

---

## Understanding the Table Schema

```sql
CREATE TABLE fir_records (
    id               SERIAL PRIMARY KEY,      -- auto-increment ID
    fir_number       VARCHAR(50) UNIQUE,      -- e.g. FIR-2024-001
    date_filed       DATE,                    -- when the FIR was filed
    complainant_name VARCHAR(100),            -- person who filed
    accused_name     VARCHAR(100),            -- accused person (or 'Unknown')
    crime_type       VARCHAR(50),             -- Theft, Assault, Fraud, etc.
    location         VARCHAR(100),            -- area/street
    district         VARCHAR(100),            -- administrative district
    status           VARCHAR(30),             -- OPEN / CLOSED / UNDER INVESTIGATION
    officer_assigned VARCHAR(100),            -- handling officer
    description      TEXT,                    -- free-text notes
    etl_loaded_at    TIMESTAMP                -- when ETL ran
);
```

---

## Common Errors & Fixes

| Error                                   | Fix                                                        |
|-----------------------------------------|------------------------------------------------------------|
| `connection refused`                    | PostgreSQL not running — start the service                 |
| `password authentication failed`        | Wrong password in `DB_CONFIG`                              |
| `database "fir_db" does not exist`      | Run `CREATE DATABASE fir_db;` in psql                      |
| `UniqueViolation on fir_number`         | Data already loaded — safe to ignore, run a second time    |
| `ModuleNotFoundError: psycopg2`         | Run `pip install psycopg2-binary`                          |

---

## Extending the Project (next steps)

- Add a `locations` dimension table and use a foreign key
- Build a Flask/FastAPI REST endpoint to query FIRs
- Create a Streamlit dashboard to visualise the charts
- Schedule the ETL with `cron` or Apache Airflow
- Add full-text search using PostgreSQL's `tsvector`
