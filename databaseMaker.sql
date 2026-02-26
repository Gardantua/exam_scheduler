DROP TABLE IF EXISTS Enrollments;
DROP TABLE IF EXISTS Students;
DROP TABLE IF EXISTS Courses;
DROP TABLE IF EXISTS Classrooms;
DROP TABLE IF EXISTS Users;
DROP TABLE IF EXISTS Departments;

CREATE TABLE Departments (
    DepartmentID INTEGER PRIMARY KEY AUTOINCREMENT,
    DepartmentName TEXT NOT NULL UNIQUE
);

CREATE TABLE Users (
    UserID INTEGER PRIMARY KEY AUTOINCREMENT,
    Email TEXT NOT NULL UNIQUE,
    Password TEXT NOT NULL,
    Role TEXT NOT NULL, 
    DepartmentID INTEGER,
    FOREIGN KEY (DepartmentID) REFERENCES Departments (DepartmentID)
);

CREATE TABLE Classrooms (
    ClassroomID INTEGER PRIMARY KEY AUTOINCREMENT,
    ClassroomCode TEXT NOT NULL,
    ClassroomName TEXT NOT NULL,
    Capacity INTEGER NOT NULL,
    Rows INTEGER NOT NULL,       
    Cols INTEGER NOT NULL,       
    SeatType TEXT NOT NULL,      
    DepartmentID INTEGER NOT NULL,
    FOREIGN KEY (DepartmentID) REFERENCES Departments (DepartmentID)
);

CREATE TABLE Courses (
    CourseID INTEGER PRIMARY KEY AUTOINCREMENT,
    CourseCode TEXT NOT NULL,
    CourseName TEXT NOT NULL,
    Instructor TEXT NOT NULL,
    ClassLevel INTEGER NOT NULL, -- e.g., 1, 2, 3, 4
    CourseType TEXT NOT NULL,    -- "Zorunlu" or "Seçmeli"
    DepartmentID INTEGER NOT NULL,
    FOREIGN KEY (DepartmentID) REFERENCES Departments (DepartmentID)
);

CREATE TABLE Students (
    StudentID INTEGER PRIMARY KEY AUTOINCREMENT,
    StudentNo TEXT NOT NULL UNIQUE,
    StudentName TEXT NOT NULL,
    ClassLevel INTEGER NOT NULL,
    DepartmentID INTEGER NOT NULL,
    FOREIGN KEY (DepartmentID) REFERENCES Departments (DepartmentID)
);

CREATE TABLE Enrollments (
    EnrollmentID INTEGER PRIMARY KEY AUTOINCREMENT,
    StudentID INTEGER NOT NULL,
    CourseID INTEGER NOT NULL,
    FOREIGN KEY (StudentID) REFERENCES Students (StudentID),
    FOREIGN KEY (CourseID) REFERENCES Courses (CourseID)
);


CREATE TABLE Exams (
    ExamID INTEGER PRIMARY KEY AUTOINCREMENT,
    CourseID INTEGER NOT NULL,
    ExamType TEXT NOT NULL,         
    ExamDate TEXT NOT NULL,
    StartTime TEXT NOT NULL,
    Duration INTEGER NOT NULL,      
    FOREIGN KEY (CourseID) REFERENCES Courses (CourseID)
);


CREATE TABLE ExamVenues (
    ExamVenueID INTEGER PRIMARY KEY AUTOINCREMENT,
    ExamID INTEGER NOT NULL,
    ClassroomID INTEGER NOT NULL,
    FOREIGN KEY (ExamID) REFERENCES Exams (ExamID),
    FOREIGN KEY (ClassroomID) REFERENCES Classrooms (ClassroomID)
);

CREATE TABLE SeatingArrangements (
    ArrangementID INTEGER PRIMARY KEY AUTOINCREMENT,
    ExamID INTEGER NOT NULL,
    StudentID INTEGER NOT NULL,
    ClassroomID INTEGER NOT NULL,
    SeatRow INTEGER NOT NULL,
    SeatCol INTEGER NOT NULL,
    FOREIGN KEY (ExamID) REFERENCES Exams (ExamID),
    FOREIGN KEY (StudentID) REFERENCES Students (StudentID),
    FOREIGN KEY (ClassroomID) REFERENCES Classrooms (ClassroomID)
);