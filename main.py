"""Provides the Tkinter interface and application actions for student records."""

import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk

import database


class StudentRecordsApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Student Records Management System")
        self.root.geometry("920x640")
        self.root.minsize(760, 540)
        self.root.configure(bg="#f3f6fb")
        self.selected_student_id = None
        self.selected_subject = None

        self.student_id_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.subject_var = tk.StringVar()
        self.grade_var = tk.StringVar()
        self.search_var = tk.StringVar()

        self.setup_style()
        self.build_interface()
        self.load_students()

    def setup_style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("TFrame", background="#f3f6fb")
        style.configure("Card.TFrame", background="white")
        style.configure("TLabel", background="#f3f6fb", foreground="#263449", font=("Segoe UI", 10))
        style.configure("Title.TLabel", background="#f3f6fb", foreground="#172b4d", font=("Segoe UI", 20, "bold"))
        style.configure("Hint.TLabel", background="#f3f6fb", foreground="#64748b", font=("Segoe UI", 10))
        style.configure("CardTitle.TLabel", background="white", foreground="#263449", font=("Segoe UI", 11, "bold"))
        style.configure("TEntry", padding=8, font=("Segoe UI", 10))
        style.configure("TButton", padding=(12, 8), font=("Segoe UI", 9, "bold"))
        style.configure("Treeview", rowheight=30, font=("Segoe UI", 10), background="white", fieldbackground="white")
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"), background="#e8eef7", foreground="#263449", padding=8)
        style.map("Treeview", background=[("selected", "#dbeafe")], foreground=[("selected", "#172b4d")])

    def build_interface(self):
        container = ttk.Frame(self.root, padding=24)
        container.pack(fill="both", expand=True)

        ttk.Label(container, text="Student Records Management System", style="Title.TLabel").pack(anchor="w")
        ttk.Label(container, text="Add, find and maintain student information in one place.", style="Hint.TLabel").pack(anchor="w", pady=(4, 18))

        form = ttk.Frame(container, style="Card.TFrame", padding=16)
        form.pack(fill="x", pady=(0, 16))
        ttk.Label(form, text="Student information", style="CardTitle.TLabel").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 12))

        fields = [
            ("Student ID", self.student_id_var),
            ("Name", self.name_var),
            ("Subject", self.subject_var),
            ("Grade", self.grade_var),
        ]
        for column, (label, variable) in enumerate(fields):
            ttk.Label(form, text=label, background="white").grid(row=1, column=column, sticky="w", padx=(0, 12), pady=(0, 5))
            if variable is self.grade_var:
                entry = ttk.Combobox(
                    form,
                    textvariable=variable,
                    values=database.VALID_GRADES,
                    state="readonly",
                )
            else:
                entry = ttk.Entry(form, textvariable=variable)
            entry.grid(row=2, column=column, sticky="ew", padx=(0, 12))
            form.columnconfigure(column, weight=1)

        buttons = ttk.Frame(form, style="Card.TFrame")
        buttons.grid(row=3, column=0, columnspan=4, sticky="w", pady=(14, 0))
        ttk.Button(buttons, text="Add", command=self.add_student).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Update", command=self.update_student).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Delete", command=self.delete_student).pack(side="left", padx=(0, 8))
        ttk.Button(buttons, text="Clear", command=self.clear_form).pack(side="left")

        records = ttk.Frame(container, style="Card.TFrame", padding=16)
        records.pack(fill="both", expand=True)
        ttk.Label(records, text="Student records", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 12))

        search_row = ttk.Frame(records, style="Card.TFrame")
        search_row.pack(fill="x", pady=(0, 12))
        search_entry = ttk.Entry(search_row, textvariable=self.search_var)
        search_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))
        search_entry.bind("<Return>", self.search_students)
        ttk.Button(search_row, text="Search", command=self.search_students).pack(side="left", padx=(0, 8))
        ttk.Button(search_row, text="Show All", command=self.show_all_students).pack(side="left")

        table_frame = ttk.Frame(records, style="Card.TFrame")
        table_frame.pack(fill="both", expand=True)
        columns = ("student_id", "name", "subject", "grade")
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")
        headings = {"student_id": "Student ID", "name": "Name", "subject": "Subject", "grade": "Grade"}
        widths = {"student_id": 130, "name": 240, "subject": 220, "grade": 100}
        for column in columns:
            self.table.heading(column, text=headings[column])
            self.table.column(column, width=widths[column], anchor="w")
        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        self.table.configure(yscrollcommand=scrollbar.set)
        self.table.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.table.bind("<<TreeviewSelect>>", self.select_student)

    def read_form(self):
        values = [
            self.student_id_var.get().strip(),
            self.name_var.get().strip(),
            self.subject_var.get().strip(),
            self.grade_var.get().strip(),
        ]
        for value in values:
            if not value:
                messagebox.showwarning("Missing information", "Please fill in all four fields.")
                return None
        values[3] = values[3].upper()
        if not values[0].isascii() or not values[0].isalnum():
            messagebox.showwarning(
                "Invalid Student ID",
                "Use letters and numbers only, with no spaces or symbols.",
            )
            return None
        if values[3] not in database.VALID_GRADES:
            messagebox.showwarning("Invalid grade", "Choose a grade from A, B, C, D, E, F or U.")
            return None
        return values

    def add_student(self):
        values = self.read_form()
        if values is None:
            return
        try:
            database.add_student(*values)
            self.load_students()
            self.clear_form()
            messagebox.showinfo("Student added", "The student record was added successfully.")
        except database.StudentDataError as error:
            messagebox.showerror("Invalid student information", str(error))
        except database.StudentNameMismatchError:
            messagebox.showerror(
                "Student ID already in use",
                "That Student ID belongs to a different student name. Use the existing name for this ID.",
            )
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Duplicate subject",
                "This student already has a record for that subject. Use Update to change its grade.",
            )
        except sqlite3.Error as error:
            messagebox.showerror("Database error", f"The student could not be added.\n\n{error}")

    def update_student(self):
        if self.selected_student_id is None:
            messagebox.showwarning("No student selected", "Select a student from the table before updating.")
            return
        values = self.read_form()
        if values is None:
            return
        try:
            changed = database.update_student(
                self.selected_student_id, self.selected_subject, *values
            )
            if changed:
                self.load_students()
                self.clear_form()
                messagebox.showinfo("Student updated", "The student record was updated successfully.")
            else:
                messagebox.showwarning("Record not found", "That student record no longer exists.")
                self.load_students()
        except database.StudentDataError as error:
            messagebox.showerror("Invalid student information", str(error))
        except sqlite3.IntegrityError:
            messagebox.showerror(
                "Duplicate record",
                "That student ID or subject would duplicate an existing record.",
            )
        except sqlite3.Error as error:
            messagebox.showerror("Database error", f"The student could not be updated.\n\n{error}")

    def delete_student(self):
        if self.selected_student_id is None:
            messagebox.showwarning("No student selected", "Select a student from the table before deleting.")
            return
        confirmation = (
            f"Delete only the {self.selected_subject} record for Student ID "
            f"{self.selected_student_id}? Other subject records will be kept."
        )
        if not messagebox.askyesno("Confirm deletion", confirmation):
            return
        try:
            database.delete_student(self.selected_student_id, self.selected_subject)
            self.load_students()
            self.clear_form()
            messagebox.showinfo("Student deleted", "The student record was deleted.")
        except sqlite3.Error as error:
            messagebox.showerror("Database error", f"The student could not be deleted.\n\n{error}")

    def load_students(self, rows=None):
        if rows is None:
            rows = database.get_students()
        for item in self.table.get_children():
            self.table.delete(item)
        for row in rows:
            self.table.insert("", "end", values=row)

    def search_students(self, event=None):
        search_text = self.search_var.get().strip()
        if not search_text:
            messagebox.showwarning("Search needed", "Enter a student ID or name to search.")
            return
        try:
            results = database.search_students(search_text)
            self.load_students(results)
            self.clear_form()
            if not results:
                messagebox.showinfo("No matches", "No students matched your search.")
        except sqlite3.Error as error:
            messagebox.showerror("Database error", f"The search could not be completed.\n\n{error}")

    def show_all_students(self):
        self.search_var.set("")
        self.load_students()
        self.clear_form()

    def select_student(self, event=None):
        selected = self.table.selection()
        if not selected:
            return
        values = self.table.item(selected[0], "values")
        self.selected_student_id = values[0]
        self.selected_subject = values[2]
        self.student_id_var.set(values[0])
        self.name_var.set(values[1])
        self.subject_var.set(values[2])
        self.grade_var.set(values[3])

    def clear_form(self):
        self.student_id_var.set("")
        self.name_var.set("")
        self.subject_var.set("")
        self.grade_var.set("")
        self.selected_student_id = None
        self.selected_subject = None
        for selected in self.table.selection():
            self.table.selection_remove(selected)


def main():
    database.create_table()
    root = tk.Tk()
    StudentRecordsApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
