"""
Healthcare Data Management System
----------------------------------
A simple command-line application using Python and SQLite.

Features:
  - Manage patients (add, list, search, update, delete)
  - Manage doctors (add, list)
  - Schedule and view appointments
  - Store and view medical records (diagnosis, treatment, prescription)

Run:  python healthcare_system.py
"""

import sqlite3
from datetime import datetime

DB_FILE = "healthcare.db"


# ----------------------------------------------------------------------
# Database setup
# ----------------------------------------------------------------------
def get_connection(db_file=DB_FILE):
    conn = sqlite3.connect(db_file)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db(conn):
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS patients (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            name        TEXT NOT NULL,
            age         INTEGER NOT NULL CHECK (age >= 0),
            gender      TEXT NOT NULL,
            phone       TEXT,
            address     TEXT,
            created_at  TEXT DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS doctors (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            name            TEXT NOT NULL,
            specialization  TEXT NOT NULL,
            phone           TEXT
        );

        CREATE TABLE IF NOT EXISTS appointments (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id  INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
            doctor_id   INTEGER NOT NULL REFERENCES doctors(id) ON DELETE CASCADE,
            date        TEXT NOT NULL,   -- YYYY-MM-DD
            time        TEXT NOT NULL,   -- HH:MM
            reason      TEXT,
            status      TEXT NOT NULL DEFAULT 'Scheduled'
        );

        CREATE TABLE IF NOT EXISTS medical_records (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            patient_id    INTEGER NOT NULL REFERENCES patients(id) ON DELETE CASCADE,
            doctor_id     INTEGER REFERENCES doctors(id) ON DELETE SET NULL,
            visit_date    TEXT NOT NULL,
            diagnosis     TEXT NOT NULL,
            treatment     TEXT,
            prescription  TEXT
        );
        """
    )
    conn.commit()


# ----------------------------------------------------------------------
# Patients
# ----------------------------------------------------------------------
def add_patient(conn, name, age, gender, phone="", address=""):
    cur = conn.execute(
        "INSERT INTO patients (name, age, gender, phone, address) VALUES (?, ?, ?, ?, ?)",
        (name, age, gender, phone, address),
    )
    conn.commit()
    return cur.lastrowid


def list_patients(conn):
    return conn.execute("SELECT * FROM patients ORDER BY id").fetchall()


def search_patients(conn, keyword):
    like = f"%{keyword}%"
    return conn.execute(
        "SELECT * FROM patients WHERE name LIKE ? OR phone LIKE ? ORDER BY id",
        (like, like),
    ).fetchall()


def get_patient(conn, patient_id):
    return conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()


def update_patient(conn, patient_id, **fields):
    allowed = {"name", "age", "gender", "phone", "address"}
    fields = {k: v for k, v in fields.items() if k in allowed and v not in (None, "")}
    if not fields:
        return False
    assignments = ", ".join(f"{k} = ?" for k in fields)
    cur = conn.execute(
        f"UPDATE patients SET {assignments} WHERE id = ?",
        (*fields.values(), patient_id),
    )
    conn.commit()
    return cur.rowcount > 0


def delete_patient(conn, patient_id):
    cur = conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    conn.commit()
    return cur.rowcount > 0


# ----------------------------------------------------------------------
# Doctors
# ----------------------------------------------------------------------
def add_doctor(conn, name, specialization, phone=""):
    cur = conn.execute(
        "INSERT INTO doctors (name, specialization, phone) VALUES (?, ?, ?)",
        (name, specialization, phone),
    )
    conn.commit()
    return cur.lastrowid


def list_doctors(conn):
    return conn.execute("SELECT * FROM doctors ORDER BY id").fetchall()


def get_doctor(conn, doctor_id):
    return conn.execute("SELECT * FROM doctors WHERE id = ?", (doctor_id,)).fetchone()


# ----------------------------------------------------------------------
# Appointments
# ----------------------------------------------------------------------
def schedule_appointment(conn, patient_id, doctor_id, date, time, reason=""):
    if not get_patient(conn, patient_id):
        raise ValueError("Patient not found.")
    if not get_doctor(conn, doctor_id):
        raise ValueError("Doctor not found.")
    datetime.strptime(date, "%Y-%m-%d")  # validates format
    datetime.strptime(time, "%H:%M")

    clash = conn.execute(
        """SELECT 1 FROM appointments
           WHERE doctor_id = ? AND date = ? AND time = ? AND status = 'Scheduled'""",
        (doctor_id, date, time),
    ).fetchone()
    if clash:
        raise ValueError("That doctor already has an appointment at this time.")

    cur = conn.execute(
        "INSERT INTO appointments (patient_id, doctor_id, date, time, reason) VALUES (?, ?, ?, ?, ?)",
        (patient_id, doctor_id, date, time, reason),
    )
    conn.commit()
    return cur.lastrowid


def list_appointments(conn, patient_id=None):
    query = """
        SELECT a.id, p.name AS patient, d.name AS doctor, a.date, a.time,
               a.reason, a.status
        FROM appointments a
        JOIN patients p ON p.id = a.patient_id
        JOIN doctors  d ON d.id = a.doctor_id
    """
    params = ()
    if patient_id:
        query += " WHERE a.patient_id = ?"
        params = (patient_id,)
    query += " ORDER BY a.date, a.time"
    return conn.execute(query, params).fetchall()


def update_appointment_status(conn, appointment_id, status):
    if status not in ("Scheduled", "Completed", "Cancelled"):
        raise ValueError("Status must be Scheduled, Completed or Cancelled.")
    cur = conn.execute(
        "UPDATE appointments SET status = ? WHERE id = ?", (status, appointment_id)
    )
    conn.commit()
    return cur.rowcount > 0


# ----------------------------------------------------------------------
# Medical records
# ----------------------------------------------------------------------
def add_record(conn, patient_id, doctor_id, visit_date, diagnosis, treatment="", prescription=""):
    if not get_patient(conn, patient_id):
        raise ValueError("Patient not found.")
    datetime.strptime(visit_date, "%Y-%m-%d")
    cur = conn.execute(
        """INSERT INTO medical_records
           (patient_id, doctor_id, visit_date, diagnosis, treatment, prescription)
           VALUES (?, ?, ?, ?, ?, ?)""",
        (patient_id, doctor_id, visit_date, diagnosis, treatment, prescription),
    )
    conn.commit()
    return cur.lastrowid


def get_records(conn, patient_id):
    return conn.execute(
        """SELECT r.id, r.visit_date, d.name AS doctor, r.diagnosis,
                  r.treatment, r.prescription
           FROM medical_records r
           LEFT JOIN doctors d ON d.id = r.doctor_id
           WHERE r.patient_id = ?
           ORDER BY r.visit_date DESC""",
        (patient_id,),
    ).fetchall()


# ----------------------------------------------------------------------
# CLI helpers
# ----------------------------------------------------------------------
def ask(prompt, required=True):
    while True:
        value = input(prompt).strip()
        if value or not required:
            return value
        print("  This field is required.")


def ask_int(prompt):
    while True:
        try:
            return int(input(prompt).strip())
        except ValueError:
            print("  Please enter a number.")


def print_rows(rows, title):
    print(f"\n--- {title} ---")
    if not rows:
        print("  (nothing found)")
        return
    for row in rows:
        print("  " + " | ".join(f"{k}: {row[k]}" for k in row.keys()))


MENU = """
==== Healthcare Data Management System ====
 1. Add patient             8. Add doctor
 2. List patients           9. List doctors
 3. Search patients        10. Schedule appointment
 4. Update patient         11. List appointments
 5. Delete patient         12. Update appointment status
 6. Add medical record     13. View patient medical history
 0. Exit
"""


def run_cli():
    conn = get_connection()
    init_db(conn)

    while True:
        print(MENU)
        choice = input("Choose an option: ").strip()
        try:
            if choice == "1":
                pid = add_patient(
                    conn,
                    ask("Name: "),
                    ask_int("Age: "),
                    ask("Gender: "),
                    ask("Phone: ", required=False),
                    ask("Address: ", required=False),
                )
                print(f"Patient added with ID {pid}.")
            elif choice == "2":
                print_rows(list_patients(conn), "Patients")
            elif choice == "3":
                print_rows(search_patients(conn, ask("Search name/phone: ")), "Results")
            elif choice == "4":
                pid = ask_int("Patient ID: ")
                print("Leave a field blank to keep its current value.")
                ok = update_patient(
                    conn,
                    pid,
                    name=ask("New name: ", False),
                    age=ask("New age: ", False) or None,
                    gender=ask("New gender: ", False),
                    phone=ask("New phone: ", False),
                    address=ask("New address: ", False),
                )
                print("Updated." if ok else "Nothing updated (check the ID).")
            elif choice == "5":
                pid = ask_int("Patient ID: ")
                if ask("Type YES to confirm delete: ") == "YES":
                    print("Deleted." if delete_patient(conn, pid) else "Patient not found.")
            elif choice == "6":
                rid = add_record(
                    conn,
                    ask_int("Patient ID: "),
                    ask_int("Doctor ID: "),
                    ask("Visit date (YYYY-MM-DD): "),
                    ask("Diagnosis: "),
                    ask("Treatment: ", False),
                    ask("Prescription: ", False),
                )
                print(f"Record saved with ID {rid}.")
            elif choice == "8":
                did = add_doctor(
                    conn, ask("Name: "), ask("Specialization: "), ask("Phone: ", False)
                )
                print(f"Doctor added with ID {did}.")
            elif choice == "9":
                print_rows(list_doctors(conn), "Doctors")
            elif choice == "10":
                aid = schedule_appointment(
                    conn,
                    ask_int("Patient ID: "),
                    ask_int("Doctor ID: "),
                    ask("Date (YYYY-MM-DD): "),
                    ask("Time (HH:MM): "),
                    ask("Reason: ", False),
                )
                print(f"Appointment scheduled with ID {aid}.")
            elif choice == "11":
                print_rows(list_appointments(conn), "Appointments")
            elif choice == "12":
                ok = update_appointment_status(
                    conn, ask_int("Appointment ID: "),
                    ask("New status (Scheduled/Completed/Cancelled): "),
                )
                print("Updated." if ok else "Appointment not found.")
            elif choice == "13":
                pid = ask_int("Patient ID: ")
                patient = get_patient(conn, pid)
                if patient:
                    print(f"\nPatient: {patient['name']} (age {patient['age']})")
                    print_rows(get_records(conn, pid), "Medical history")
                else:
                    print("Patient not found.")
            elif choice == "0":
                print("Goodbye!")
                break
            else:
                print("Invalid option.")
        except ValueError as err:
            print(f"Error: {err}")
        except sqlite3.Error as err:
            print(f"Database error: {err}")

    conn.close()


if __name__ == "__main__":
    run_cli()
