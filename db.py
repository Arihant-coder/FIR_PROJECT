import pandas as pd
from faker import Faker
import random
from sqlalchemy import create_engine, text

# 🔴 UPDATE YOUR DB CREDENTIALS HERE
engine = create_engine("postgresql://postgres:1234@localhost:5432/fir_db")

fake = Faker("en_IN")  # Indian data

crime_types = ['Theft', 'Fraud', 'Assault', 'Robbery', 'Cyber Crime']
statuses = ['OPEN', 'CLOSED']
districts = ['Kolkata', 'Delhi', 'Mumbai', 'Chennai', 'Bangalore']
officers = ['Officer A', 'Officer B', 'Officer C', 'Officer D']

# ✅ Step 1: Create table explicitly (better than relying on pandas)
create_table_query = """
CREATE TABLE IF NOT EXISTS fir_records (
    fir_number SERIAL PRIMARY KEY,
    complainant_name TEXT,
    accused_name TEXT,
    crime_type TEXT,
    status TEXT,
    district TEXT,
    location TEXT,
    officer_assigned TEXT,
    date_filed DATE
);
"""

with engine.connect() as conn:
    conn.execute(text(create_table_query))
    conn.commit()

# ✅ Step 2: Generate fake data
data = []

for _ in range(1000):
    data.append({
        "complainant_name": fake.name(),
        "accused_name": fake.name(),
        "crime_type": random.choice(crime_types),
        "status": random.choice(statuses),
        "district": random.choice(districts),
        "location": fake.address().replace("\n", ", "),
        "officer_assigned": random.choice(officers),
        "date_filed": fake.date_between(start_date='-1y', end_date='today')
    })

df = pd.DataFrame(data)

# ✅ Step 3: Insert WITHOUT dropping table
df.to_sql("fir_records", engine, if_exists="append", index=False)

print("✅ 1000 FIR records inserted successfully!")