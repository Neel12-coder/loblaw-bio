"""
load_data.py
------------
Initializes the SQLite database schema and loads cell-count.csv.
Run with: python load_data.py
"""

import sqlite3
import csv
import os

DB_PATH = "cell_counts.db"
CSV_PATH = "cell-count.csv"

def init_db(conn):
    cursor = conn.cursor()

    # --- subjects: one row per unique subject ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            subject         TEXT PRIMARY KEY,
            condition       TEXT NOT NULL,
            age             INTEGER,
            sex             TEXT,
            treatment       TEXT,
            response        TEXT          -- 'yes', 'no', or NULL
        )
    """)

    # --- projects: one row per project ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS projects (
            project TEXT PRIMARY KEY
        )
    """)

    # --- project_subjects: many-to-many between projects and subjects ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS project_subjects (
            project TEXT NOT NULL,
            subject TEXT NOT NULL,
            PRIMARY KEY (project, subject),
            FOREIGN KEY (project) REFERENCES projects(project),
            FOREIGN KEY (subject) REFERENCES subjects(subject)
        )
    """)

    # --- samples: one row per sample ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS samples (
            sample                      TEXT PRIMARY KEY,
            subject                     TEXT NOT NULL,
            sample_type                 TEXT NOT NULL,     -- 'PBMC' or 'WB'
            time_from_treatment_start   INTEGER NOT NULL,
            FOREIGN KEY (subject) REFERENCES subjects(subject)
        )
    """)

    # --- cell_counts: one row per sample × population ---
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS cell_counts (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            sample      TEXT NOT NULL,
            population  TEXT NOT NULL,     -- 'b_cell', 'cd8_t_cell', etc.
            count       INTEGER NOT NULL,
            FOREIGN KEY (sample) REFERENCES samples(sample)
        )
    """)

    # Indexes for common query patterns
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_cell_counts_sample ON cell_counts(sample)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_samples_subject ON samples(subject)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_samples_type_time ON samples(sample_type, time_from_treatment_start)")

    conn.commit()
    print("Schema initialized.")


def load_csv(conn, csv_path):
    cursor = conn.cursor()
    populations = ["b_cell", "cd8_t_cell", "cd4_t_cell", "nk_cell", "monocyte"]

    subjects_seen = set()
    projects_seen = set()
    project_subject_seen = set()

    with open(csv_path, newline="") as f:
        reader = csv.DictReader(f)
        rows_loaded = 0

        for row in reader:
            project = row["project"]
            subject = row["subject"]
            sample  = row["sample"]

            # projects
            if project not in projects_seen:
                cursor.execute("INSERT OR IGNORE INTO projects VALUES (?)", (project,))
                projects_seen.add(project)

            # subjects
            if subject not in subjects_seen:
                response = row["response"] if row["response"] else None
                cursor.execute("""
                    INSERT OR IGNORE INTO subjects
                        (subject, condition, age, sex, treatment, response)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (subject, row["condition"], int(row["age"]),
                      row["sex"], row["treatment"], response))
                subjects_seen.add(subject)

            # project_subjects
            ps_key = (project, subject)
            if ps_key not in project_subject_seen:
                cursor.execute("INSERT OR IGNORE INTO project_subjects VALUES (?, ?)", ps_key)
                project_subject_seen.add(ps_key)

            # samples
            cursor.execute("""
                INSERT OR IGNORE INTO samples
                    (sample, subject, sample_type, time_from_treatment_start)
                VALUES (?, ?, ?, ?)
            """, (sample, subject, row["sample_type"],
                  int(row["time_from_treatment_start"])))

            # cell_counts (one row per population)
            for pop in populations:
                cursor.execute("""
                    INSERT INTO cell_counts (sample, population, count)
                    VALUES (?, ?, ?)
                """, (sample, pop, int(row[pop])))

            rows_loaded += 1

    conn.commit()
    print(f"Loaded {rows_loaded} rows → {len(subjects_seen)} subjects, "
          f"{len(projects_seen)} projects, {rows_loaded} samples.")


def main():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)
        print(f"Removed existing {DB_PATH}")

    conn = sqlite3.connect(DB_PATH)
    try:
        init_db(conn)
        load_csv(conn, CSV_PATH)
        print(f"Database ready: {DB_PATH}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()