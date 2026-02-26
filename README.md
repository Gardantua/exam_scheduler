# Exam Scheduler

A desktop application for managing university exam scheduling, seating plans, and student/course management. Built for Kocaeli University (KOU) with a role-based access system for Admins and Department Coordinators.

## Features

- **Exam Scheduling** — Automatically generates conflict-free exam timetables using a greedy algorithm with constraints:
  - Maximum 2 exams per class level per day
  - Student overlap prevention (no student sits two exams at the same time)
  - Configurable exam duration, break times, and date ranges
  - Exception durations per course
  - "No overlap" mode (one exam per time slot)
- **Classroom Management** — Add and manage classrooms with row/column grid layouts and seat types
- **Course & Student Upload** — Import course lists and student rosters via Excel (`.xlsx`)
- **Seating Plan** — Auto-generates and persists seating arrangements per exam; visualized as an interactive grid
- **PDF Export** — Download the exam schedule or seating layout as a PDF file
- **Role-Based Access**
  - **Admin**: manages all departments, users, and data
  - **Coordinator**: manages their own department only
- **Student & Course Search** — Browse and filter enrolled students and courses

## Tech Stack

| Layer | Technology |
|-------|-----------|
| UI | Python, [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) |
| Database | SQLite3 |
| Data Import | pandas + openpyxl |
| PDF Export | fpdf2 |
| Scheduling | Custom greedy algorithm |

## Project Structure

```
exam_scheduler/
├── desktopApp.py        # Entry point — login screen
├── mainWindow.py        # Main application window (all tabs)
├── planner.py           # Exam scheduling algorithm
├── db_manager.py        # Database access layer
├── dbMaker.py           # Database initializer
├── databaseMaker.sql    # SQL schema
├── DejaVuSansCondensed.ttf  # Font for PDF export (Turkish character support)
├── kouDarker.png        # Background image
└── kouLogo.png          # University logo
```

## Setup

### Requirements

- Python 3.9+
- pip packages:

```bash
pip install customtkinter pandas openpyxl fpdf2 pillow
```

### Running

```bash
python desktopApp.py
```

On first run, the database (`sto.db`) is created automatically.

### Default Login

| Field    | Value                              |
|----------|------------------------------------|
| Email    | `bilgisayar_coord@kocaeli.edu.tr`  |
| Password | `12345`                            |

> To set up the database with sample data, run `python dbMaker.py` first.

## Database Schema

```
Departments → Users, Classrooms, Courses, Students
Courses     → Enrollments (Students ↔ Courses)
Courses     → Exams → ExamVenues (Classrooms)
Exams       → SeatingArrangements (Students, Classrooms, SeatRow, SeatCol)
```

## Scheduling Algorithm

The planner uses a greedy approach:

1. Courses are sorted so that the **class level with the most courses is scheduled first** — ensuring heavily constrained levels claim time slots before they run out.
2. Within each level, courses are ordered by student count (descending) to fill large-capacity rooms efficiently.
3. For each course, the algorithm iterates over available time slots and checks:
   - Daily per-level exam limit (max 2)
   - Classroom availability (no overlapping bookings)
   - Student conflict (no student has two exams in overlapping windows including break time)
4. On success, the result is committed to the database. On any failure, changes are rolled back.

## License

Private — All rights reserved.
