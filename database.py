"""Create and manage the SQLite tables used by the student records app."""

import sqlite3
from pathlib import Path


DATABASE_FILE = Path(__file__).with_name("students.db")
VALID_GRADES = ("A+", "A", "B", "C", "D", "E", "F", "U")


class StudentDataError(ValueError):
    """Raised when a student record contains invalid information."""


class StudentNameMismatchError(ValueError):
    """Raised when an existing ID is used with a different name."""


def connect():
    """Open the database and enable its foreign key checks."""
    connection = sqlite3.connect(DATABASE_FILE)
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def create_table():
    """Create the tables and migrate records from the original layout."""
    connection = connect()
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        migrate_legacy_records = False
        if "students" in tables:
            columns = connection.execute("PRAGMA table_info(students)").fetchall()
            column_names = {column[1] for column in columns}
            # Keep the old table as a backup until the new records are saved.
            if {"student_id", "name", "subject", "grade"}.issubset(column_names):
                connection.execute("ALTER TABLE students RENAME TO students_legacy")
                migrate_legacy_records = True

        connection.execute(
            """CREATE TABLE IF NOT EXISTS students (
                   student_id TEXT PRIMARY KEY,
                   name TEXT NOT NULL
               )"""
        )
        connection.execute(
            """CREATE TABLE IF NOT EXISTS subject_records (
                   student_id TEXT NOT NULL,
                   subject TEXT NOT NULL,
                   grade TEXT NOT NULL,
                   PRIMARY KEY (student_id, subject),
                   FOREIGN KEY (student_id) REFERENCES students(student_id)
                       ON UPDATE CASCADE ON DELETE CASCADE
               )"""
        )

        if migrate_legacy_records:
            old_columns = {
                column[1]
                for column in connection.execute("PRAGMA table_info(students_legacy)")
            }
            if {"student_id", "name", "subject", "grade"}.issubset(old_columns):
                old_records = connection.execute(
                    "SELECT student_id, name, subject, grade FROM students_legacy"
                ).fetchall()
                for student_id, name, subject, grade in old_records:
                    saved_student = connection.execute(
                        "SELECT name FROM students WHERE student_id = ?",
                        (student_id,),
                    ).fetchone()
                    if saved_student is None:
                        connection.execute(
                            "INSERT INTO students (student_id, name) VALUES (?, ?)",
                            (student_id, name),
                        )
                    elif saved_student[0] != name:
                        raise ValueError(
                            f"Student ID {student_id} has conflicting names in the database."
                        )

                    saved_subject = connection.execute(
                        "SELECT grade FROM subject_records WHERE student_id = ? AND subject = ?",
                        (student_id, subject),
                    ).fetchone()
                    if saved_subject is None:
                        connection.execute(
                            "INSERT INTO subject_records (student_id, subject, grade) VALUES (?, ?, ?)",
                            (student_id, subject, grade),
                        )
                    elif saved_subject[0] != grade:
                        raise ValueError(
                            f"Student ID {student_id} has conflicting grades for {subject}."
                        )
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def add_student(student_id, name, subject, grade):
    """Add a subject record after validating the student details."""
    student_id, name, subject, grade = validate_record(
        student_id, name, subject, grade
    )
    connection = connect()
    try:
        existing_student = connection.execute(
            "SELECT name FROM students WHERE student_id = ?", (student_id,)
        ).fetchone()
        if existing_student is None:
            connection.execute(
                "INSERT INTO students (student_id, name) VALUES (?, ?)",
                (student_id, name),
            )
        elif existing_student[0] != name:
            raise StudentNameMismatchError(
                "This student ID is already assigned to a different name."
            )
        connection.execute(
            "INSERT INTO subject_records (student_id, subject, grade) VALUES (?, ?, ?)",
            (student_id, subject, grade),
        )
        connection.commit()
    finally:
        connection.close()


def get_students():
    """Return all subject records in student and subject order."""
    connection = connect()
    try:
        return connection.execute(
            """SELECT students.student_id, students.name, subject_records.subject,
                      subject_records.grade
               FROM students JOIN subject_records USING (student_id)
               ORDER BY students.student_id COLLATE NOCASE, subject_records.subject COLLATE NOCASE"""
        ).fetchall()
    finally:
        connection.close()


def search_students(search_text):
    """Return records whose student ID or name matches the search."""
    search_value = f"%{search_text}%"
    connection = connect()
    try:
        return connection.execute(
            """SELECT students.student_id, students.name, subject_records.subject,
                      subject_records.grade
               FROM students JOIN subject_records USING (student_id)
               WHERE students.student_id LIKE ? OR students.name LIKE ?
               ORDER BY students.student_id COLLATE NOCASE, subject_records.subject COLLATE NOCASE""",
            (search_value, search_value),
        ).fetchall()
    finally:
        connection.close()


def update_student(original_id, original_subject, student_id, name, subject, grade):
    """Update the selected student and subject record."""
    student_id, name, subject, grade = validate_record(
        student_id, name, subject, grade
    )
    connection = connect()
    try:
        connection.execute(
            "UPDATE students SET student_id = ?, name = ? WHERE student_id = ?",
            (student_id, name, original_id),
        )
        # The original subject identifies the selected row before its values change.
        cursor = connection.execute(
            """UPDATE subject_records SET subject = ?, grade = ?
               WHERE student_id = ? AND subject = ?""",
            (subject, grade, student_id, original_subject),
        )
        connection.commit()
        return cursor.rowcount
    finally:
        connection.close()


def delete_student(student_id, subject):
    """Delete one subject record and remove an unused student row."""
    connection = connect()
    try:
        cursor = connection.execute(
            "DELETE FROM subject_records WHERE student_id = ? AND subject = ?",
            (student_id, subject),
        )
        # Keep the student row while any of its other subjects still exist.
        connection.execute(
            """DELETE FROM students WHERE student_id = ?
               AND NOT EXISTS (SELECT 1 FROM subject_records WHERE student_id = ?)""",
            (student_id, student_id),
        )
        connection.commit()
        return cursor.rowcount
    finally:
        connection.close()


def validate_record(student_id, name, subject, grade):
    """Trim values and check the rules shared by Add and Update."""
    student_id = "" if student_id is None else str(student_id).strip()
    name = "" if name is None else " ".join(str(name).split())
    subject = "" if subject is None else " ".join(str(subject).split())
    grade = "" if grade is None else str(grade).strip().upper()

    if not student_id:
        raise StudentDataError("Student ID is required.")
    if not student_id.isascii() or not student_id.isalnum():
        raise StudentDataError("Student ID must contain letters and numbers only.")
    if not name:
        raise StudentDataError("Student name is required.")
    if not subject:
        raise StudentDataError("Subject is required.")
    if grade not in VALID_GRADES:
        raise StudentDataError("Grade must be A, B, C, D, E, F or U.")

    return student_id, name, subject, grade
