# Healthcare Data Management System

A simple command-line application built with Python 3 and SQLite (no external dependencies).

## Features
- Patients: add, list, search, update, delete
- Doctors: add, list
- Appointments: schedule (with double-booking check), list, change status
- Medical records: add visit records, view a patient's history

## Run
```
python healthcare_system.py
```
The database file `healthcare.db` is created automatically on first run.

## Database tables
| Table | Purpose |
|---|---|
| patients | Personal details |
| doctors | Doctor name and specialization |
| appointments | Links a patient and doctor to a date/time |
| medical_records | Diagnosis, treatment and prescription per visit |

## Ideas for extending
- Add user login and roles (admin, doctor, receptionist)
- Export reports to CSV or PDF
- Build a web interface with Flask or a GUI with Tkinter
- Encrypt sensitive fields; real patient data requires HIPAA/GDPR compliance
