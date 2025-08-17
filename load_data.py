# load_data.py
# Creates SQLite DB (food.db), builds schema, and loads CSVs into tables.
import os
import sqlite3
import pandas as pd

DATA_DIR = os.environ.get("DATA_DIR", "data")
DB_PATH = os.environ.get("DB_PATH", "food.db")
SCHEMA_PATH = os.environ.get("SCHEMA_PATH", "database/schema.sql")

def run_schema(conn, schema_path):
    with open(schema_path, "r", encoding="utf-8") as f:
        sql = f.read()
    conn.executescript(sql)
    conn.commit()

def load_csv(conn, name, path):
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    df.to_sql(name, conn, if_exists="append", index=False)
    print(f"Loaded {len(df)} rows into {name}")

def main():
    conn = sqlite3.connect(DB_PATH)
    # No foreign key enforcement
    run_schema(conn, SCHEMA_PATH)

    files = {
        "Providers": os.path.join(DATA_DIR, "providers_data.csv"),
        "Receivers": os.path.join(DATA_DIR, "receivers_data.csv"),
        "Food_Listings": os.path.join(DATA_DIR, "food_listings_data.csv"),
        "Claims": os.path.join(DATA_DIR, "claims_data.csv"),
    }

    for table, path in files.items():
        if os.path.exists(path):
            load_csv(conn, table, path)
        else:
            print(f"WARNING: {path} not found. Skipping {table}.")

    conn.close()
    print(f"Database created at {DB_PATH}")

if __name__ == "__main__":
    main()
