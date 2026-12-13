# Student Records Management System

A desktop app for managing student records with Python, SQLite and Tkinter. It supports adding, viewing, searching, updating and deleting records.

## Requirements

- Python 3.8 or newer
- Tkinter (included in  newer python versions)

## Run the application

1. Open a terminal in this project folder.
2. Run:

   ```bash
   python main.py
   ```

The `students.db` database file and its `students` table are created automatically the first time the app runs. The database is saved beside `main.py`.

## Using the app

- Fill in all four fields and choose **Add** to create a record. Student IDs must be unique.
- Select a row in the table to load it into the form. Edit the fields and choose **Update** to save changes.
- Select a row and choose **Delete**. The app asks you to confirm first.
- Enter part or all of a student ID or name and choose **Search**. Choose **Show All** to return to the full list.
- Choose **Clear** to reset the form and selection.

Grades are stored as text so the app can work with values such as `A`, `B` or `C`.
