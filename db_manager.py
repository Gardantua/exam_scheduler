import sqlite3

class DBManager:

    def __init__(self, db_file='sto.db'):
        
        self.db_file = db_file
        self.conn = None
        self.cursor = None

    def connect(self):
        try:
            self.conn = sqlite3.connect(self.db_file)
            self.conn.row_factory = sqlite3.Row
            self.cursor = self.conn.cursor()
            self.cursor.executescript("""
                CREATE TABLE IF NOT EXISTS SeatingArrangements (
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
            """)
            self.conn.commit()
            print("Successfully connected to the database.")
        except sqlite3.Error as e:
            print(f"Error connecting to database: {e}")

    def disconnect(self):
        if self.conn:
            self.conn.close()
            print("Database connection closed.")

    def verify_user(self, email, password):
       
        if not self.cursor:
            print("No database connection.")
            return None

        query = "SELECT UserID, Role, DepartmentID FROM Users WHERE Email = ? AND Password = ?"
        self.cursor.execute(query, (email, password))
        user_row = self.cursor.fetchone()

        if user_row:
            return dict(user_row)
        return None
    
    def get_department_name(self, department_id):
        if not self.cursor:
            print("No database connection.")
            return "Bilinmeyen Bölüm"
            
        query = "SELECT DepartmentName FROM Departments WHERE DepartmentID = ?"
        self.cursor.execute(query, (department_id,))
        result = self.cursor.fetchone()
        
        return result['DepartmentName'] if result else "Bilinmeyen Bölüm"
    
    def add_classroom(self, code, name, capacity, rows, cols, seat_type, department_id):
        
        query = """
        INSERT INTO Classrooms (ClassroomCode, ClassroomName, Capacity, Rows, Cols, SeatType, DepartmentID)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """
        try:
            self.cursor.execute(query, (code, name, capacity, rows, cols, seat_type, department_id))
            self.conn.commit()
            return self.cursor.lastrowid
        except sqlite3.Error as e:
            print(f"Failed to add classroom: {e}")
            return None
            
    def delete_classroom(self, classroom_id):
        query = "DELETE FROM Classrooms WHERE ClassroomID = ?"
        try:
            self.cursor.execute(query, (classroom_id,))
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Failed to delete classroom: {e}")
            return False
            
    def get_classrooms_by_department(self, department_id):
        
        query = "SELECT * FROM Classrooms WHERE DepartmentID = ?"
        self.cursor.execute(query, (department_id,))
        rows = self.cursor.fetchall()
        return [dict(row) for row in rows]
    
    def add_courses_from_excel(self, courses_list):
        
        query = """
        INSERT INTO Courses (CourseCode, CourseName, Instructor, ClassLevel, CourseType, DepartmentID)
        VALUES (?, ?, ?, ?, ?, ?)
        """
        try:
            self.cursor.executemany(query, courses_list)
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Failed to bulk insert courses: {e}")
            self.conn.rollback() 
            return False
            
    def process_student_enrollment(self, student_no, student_name, class_level, course_code, department_id):
        """
        öğrenciyi bul ya da oluştur dersi bul sonra enrolment tablosunda ikisini eşleştir.
        """
        try:
            student_query = "INSERT OR IGNORE INTO Students (StudentNo, StudentName, ClassLevel, DepartmentID) VALUES (?, ?, ?, ?)"
            self.cursor.execute(student_query, (student_no, student_name, class_level, department_id))
            
            self.cursor.execute("SELECT StudentID FROM Students WHERE StudentNo = ?", (student_no,))
            student_result = self.cursor.fetchone()
            if not student_result:
                return False, f"Öğrenci oluşturulamadı: {student_no}"
            student_id = student_result['StudentID']

            course_query = "SELECT CourseID FROM Courses WHERE CourseCode = ? AND DepartmentID = ?"
            self.cursor.execute(course_query, (course_code, department_id))
            course_result = self.cursor.fetchone()
            
            if not course_result:
                return False, f"Ders bulunamadı: {course_code}"
            course_id = course_result['CourseID']
            
            enrollment_query = "INSERT OR IGNORE INTO Enrollments (StudentID, CourseID) VALUES (?, ?)"
            self.cursor.execute(enrollment_query, (student_id, course_id))
            
            return True, "Başarılı"
            
        except sqlite3.Error as e:
            print(f"Öğrenci kaydı işlenirken hata: {e}")
            return False, str(e)

    def commit_changes(self):
        if self.conn:
            self.conn.commit()
            
    def rollback_changes(self):
        if self.conn:
            self.conn.rollback()
            
    def get_student_details_by_no(self, student_no, department_id):
        
        student_query = "SELECT StudentID, StudentName, ClassLevel FROM Students WHERE StudentNo = ? AND DepartmentID = ?"
        self.cursor.execute(student_query, (student_no, department_id))
        student_result = self.cursor.fetchone()
        
        if not student_result:
            return None 
        
        student_details = dict(student_result)
        student_id = student_details['StudentID']
        
        courses_query = """
        SELECT T2.CourseCode, T2.CourseName 
        FROM Enrollments AS T1
        JOIN Courses AS T2 ON T1.CourseID = T2.CourseID
        WHERE T1.StudentID = ?
        """
        self.cursor.execute(courses_query, (student_id,))
        courses_results = self.cursor.fetchall()
        
        student_details['courses'] = [dict(row) for row in courses_results]
        return student_details

    def get_all_courses_by_department(self, department_id):
        query = "SELECT CourseID, CourseCode, CourseName, Instructor FROM Courses WHERE DepartmentID = ?"
        try:
            self.cursor.execute(query, (department_id,))
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"Dersler alınırken hata: {e}")
            return []

    def get_students_by_course_id(self, course_id):
        query = """
        SELECT T2.StudentID, T2.StudentNo, T2.StudentName
        FROM Enrollments AS T1
        JOIN Students AS T2 ON T1.StudentID = T2.StudentID
        WHERE T1.CourseID = ?
        """
        try:
            self.cursor.execute(query, (course_id,))
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"Öğrenciler alınırken hata: {e}")
            return []
            
    def search_classrooms_by_code(self, code, department_id):
        query = "SELECT * FROM Classrooms WHERE ClassroomCode LIKE ? AND DepartmentID = ?"
        try:
            self.cursor.execute(query, (f'%{code}%', department_id))
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"Derslik ararken hata: {e}")
            return []
            
    def get_course_student_count(self, course_id):
        query = "SELECT COUNT(StudentID) as count FROM Enrollments WHERE CourseID = ?"
        try:
            self.cursor.execute(query, (course_id,))
            result = self.cursor.fetchone()
            return result['count'] if result else 0
        except sqlite3.Error as e:
            print(f"Öğrenci sayısı alınırken hata: {e}")
            return 0

    def get_all_classrooms_by_department(self, department_id):
        query = "SELECT ClassroomID, Capacity, ClassroomName FROM Classrooms WHERE DepartmentID = ? ORDER BY Capacity DESC"
        try:
            self.cursor.execute(query, (department_id,))
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"Derslikler alınırken hata: {e}")
            return []

    def get_student_schedules_for_courses(self, course_ids):
        
        student_schedules = {}
        query = """
        SELECT T2.StudentNo, T1.CourseID
        FROM Enrollments AS T1
        JOIN Students AS T2 ON T1.StudentID = T2.StudentID
        WHERE T1.CourseID IN ({seq})
        """.format(seq=','.join(['?']*len(course_ids))) # IN (1,2,3) formatı için

        try:
            self.cursor.execute(query, course_ids)
            rows = self.cursor.fetchall()
            
            for row in rows:
                student_no = row['StudentNo']
                course_id = row['CourseID']
                if student_no not in student_schedules:
                    student_schedules[student_no] = set()
                student_schedules[student_no].add(course_id)
                
            return student_schedules
        except sqlite3.Error as e:
            print(f"Öğrenci programları alınırken hata: {e}")
            return {}

    def clear_old_schedule(self, department_id, exam_type):
        try:
            exam_ids_query = """
            SELECT e.ExamID FROM Exams e
            JOIN Courses c ON e.CourseID = c.CourseID
            WHERE c.DepartmentID = ? AND e.ExamType = ?
            """
            self.cursor.execute(exam_ids_query, (department_id, exam_type))
            exam_ids = [row['ExamID'] for row in self.cursor.fetchall()]
            
            if not exam_ids:
                print("Silinecek eski bir program bulunamadı.") # DÜZELTİLDİ
                return True 

            venues_query = "DELETE FROM ExamVenues WHERE ExamID IN ({seq})".format(seq=','.join(['?']*len(exam_ids)))
            self.cursor.execute(venues_query, exam_ids)
            
            exams_query = "DELETE FROM Exams WHERE ExamID IN ({seq})".format(seq=','.join(['?']*len(exam_ids)))
            self.cursor.execute(exams_query, exam_ids)
            
            self.conn.commit()
            print(f"{len(exam_ids)} adet eski sınav kaydı veritabanından silindi.") # DÜZELTİLDİ
            return True
        except sqlite3.Error as e:
            print(f"Eski program silinirken HATA: {e}") # DÜZELTİLDİ
            self.conn.rollback()
            return False

    def save_exam_to_db(self, course_id, exam_type, exam_date, start_time, duration, assigned_classrooms_ids):
        try:
            exam_query = """
            INSERT INTO Exams (CourseID, ExamType, ExamDate, StartTime, Duration)
            VALUES (?, ?, ?, ?, ?)
            """
            self.cursor.execute(exam_query, (course_id, exam_type, exam_date, start_time, duration))
            
            exam_id = self.cursor.lastrowid
            
            venues_data = [(exam_id, classroom_id) for classroom_id in assigned_classrooms_ids]
            venues_query = "INSERT INTO ExamVenues (ExamID, ClassroomID) VALUES (?, ?)"
            self.cursor.executemany(venues_query, venues_data)
            
            return True
        except sqlite3.Error as e:
            print(f"Sınav DB'ye kaydedilirken HATA: {e}") # DÜZELTİLDİ
            return False

    def get_full_schedule(self, department_id, exam_type):
        
        query = """
        SELECT
            e.ExamDate,
            e.StartTime,
            c.CourseName,
            c.Instructor,
            (SELECT GROUP_CONCAT(cl.ClassroomName, '-') 
             FROM ExamVenues ev
             JOIN Classrooms cl ON ev.ClassroomID = cl.ClassroomID
             WHERE ev.ExamID = e.ExamID) AS Classrooms
        FROM Exams e
        JOIN Courses c ON e.CourseID = c.CourseID
        WHERE c.DepartmentID = ? AND e.ExamType = ?
        ORDER BY e.ExamDate, e.StartTime
        """
        try:
            self.cursor.execute(query, (department_id, exam_type))
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"Program çekilirken HATA: {e}") # DÜZELTİLDİ
            return []
    def get_scheduled_exams(self, department_id, exam_type):
        
        query = """
        SELECT
            e.ExamID,
            c.CourseCode,
            c.CourseName,
            e.ExamDate,
            e.StartTime,
            (SELECT COUNT(StudentID) FROM Enrollments WHERE CourseID = e.CourseID) as StudentCount,
            (SELECT GROUP_CONCAT(cl.ClassroomName, ', ') 
             FROM ExamVenues ev
             JOIN Classrooms cl ON ev.ClassroomID = cl.ClassroomID
             WHERE ev.ExamID = e.ExamID) AS AssignedClassrooms
        FROM Exams e
        JOIN Courses c ON e.CourseID = c.CourseID
        WHERE c.DepartmentID = ? AND e.ExamType = ?
        ORDER BY e.ExamDate, e.StartTime, c.CourseCode
        """
        try:
            self.cursor.execute(query, (department_id, exam_type))
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"Planlanmış sınavlar çekilirken HATA: {e}")
            return []

    def get_classroom_details_by_exam_id(self, exam_id):
        
        query = """
        SELECT
            c.ClassroomID,
            c.ClassroomName,
            c.Rows,
            c.Cols,
            c.Capacity
        FROM ExamVenues ev
        JOIN Classrooms c ON ev.ClassroomID = c.ClassroomID
        WHERE ev.ExamID = ?
        ORDER BY c.Capacity DESC -- Büyük dersliği önce doldurmak için
        """
        try:
            self.cursor.execute(query, (exam_id,))
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"Sınav derslik detayları çekilirken HATA: {e}")
            return []
        
    def get_students_for_exam(self, exam_id):
        
        course_id_query = "SELECT CourseID FROM Exams WHERE ExamID = ?"
        try:
            self.cursor.execute(course_id_query, (exam_id,))
            result = self.cursor.fetchone()
            if not result:
                print(f"HATA: ExamID {exam_id} için ders bulunamadı.")
                return []
            course_id = result['CourseID']
            
            return self.get_students_by_course_id(course_id)
            
        except sqlite3.Error as e:
            print(f"Sınav öğrencileri çekilirken HATA: {e}")
            return []
        
    def get_classroom_by_id(self, classroom_id):
        query = "SELECT * FROM Classrooms WHERE ClassroomID = ?"
        try:
            self.cursor.execute(query, (classroom_id,))
            result = self.cursor.fetchone()
            return dict(result) if result else None
        except sqlite3.Error as e:
            print(f"Derslik ID {classroom_id} çekilirken HATA: {e}")
            return None

    def update_classroom(self, classroom_id, code, name, capacity, rows, cols, seat_type):
        query = """
        UPDATE Classrooms 
        SET ClassroomCode = ?, ClassroomName = ?, Capacity = ?, Rows = ?, Cols = ?, SeatType = ?
        WHERE ClassroomID = ?
        """
        try:
            self.cursor.execute(query, (code, name, capacity, rows, cols, seat_type, classroom_id))
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Derslik ID {classroom_id} güncellenirken HATA: {e}")
            self.conn.rollback()
            return False
        
    def get_all_departments(self):
        query = "SELECT DepartmentID, DepartmentName FROM Departments ORDER BY DepartmentName"
        try:
            self.cursor.execute(query)
            rows = self.cursor.fetchall()
            # Sonucu {DepartmentName: DepartmentID} formatında bir sözlük yapalım (OptionMenu için daha kolay)
            return {row['DepartmentName']: row['DepartmentID'] for row in rows}
        except sqlite3.Error as e:
            print(f"Bölümler çekilirken HATA: {e}")
            return {} # Hata durumunda boş sözlük döndür

    def add_user(self, email, password, role, department_id=None):
        
        check_query = "SELECT UserID FROM Users WHERE Email = ?"
        self.cursor.execute(check_query, (email,))
        if self.cursor.fetchone():
            print(f"HATA: Bu e-posta adresi ({email}) zaten kayıtlı.")
            return False, "Bu e-posta adresi zaten kullanılıyor."
            
        query = "INSERT INTO Users (Email, Password, Role, DepartmentID) VALUES (?, ?, ?, ?)"
        try:
            dept_id = department_id if role == 'Coordinator' else None
            self.cursor.execute(query, (email, password, role, dept_id))
            self.conn.commit()
            print(f"Yeni kullanıcı eklendi: {email} (Rol: {role})")
            return True, "Kullanıcı başarıyla eklendi."
        except sqlite3.Error as e:
            print(f"Kullanıcı eklenirken HATA: {e}")
            self.conn.rollback()
            return False, f"Veritabanı hatası: {e}"
        
    def has_classrooms(self, department_id):
        query = "SELECT COUNT(ClassroomID) as count FROM Classrooms WHERE DepartmentID = ?"
        try:
            self.cursor.execute(query, (department_id,))
            result = self.cursor.fetchone()
            return result['count'] > 0 if result else False
        except sqlite3.Error as e:
            print(f"Derslik varlığı kontrol edilirken HATA: {e}")
            return False 

    def has_courses_and_students(self, department_id):
        
        try:
            query_courses = "SELECT COUNT(CourseID) as count FROM Courses WHERE DepartmentID = ?"
            self.cursor.execute(query_courses, (department_id,))
            courses_exist = (self.cursor.fetchone()['count'] > 0)
            
            query_students = "SELECT COUNT(StudentID) as count FROM Students WHERE DepartmentID = ?"
            self.cursor.execute(query_students, (department_id,))
            students_exist = (self.cursor.fetchone()['count'] > 0)
            
            return courses_exist and students_exist
        except sqlite3.Error as e:
            print(f"Ders/Öğrenci varlığı kontrol edilirken HATA: {e}")
            return False

    def has_schedule(self, department_id, exam_type):

        query = """
        SELECT COUNT(e.ExamID) as count 
        FROM Exams e
        JOIN Courses c ON e.CourseID = c.CourseID
        WHERE c.DepartmentID = ? AND e.ExamType = ?
        """
        try:
            self.cursor.execute(query, (department_id, exam_type))
            result = self.cursor.fetchone()
            return result['count'] > 0 if result else False
        except sqlite3.Error as e:
            print(f"Program varlığı kontrol edilirken HATA: {e}")
            return False
        
    def has_any_schedule(self, department_id):
        query = """
        SELECT COUNT(e.ExamID) as count
        FROM Exams e
        JOIN Courses c ON e.CourseID = c.CourseID
        WHERE c.DepartmentID = ?
        """
        try:
            self.cursor.execute(query, (department_id,))
            result = self.cursor.fetchone()
            return result['count'] > 0 if result else False
        except sqlite3.Error as e:
            print(f"Program varlığı kontrol edilirken HATA: {e}")
            return False

    def save_seating_arrangement(self, exam_id, arrangements):
        """
        arrangements: list of {'StudentID': int, 'ClassroomID': int, 'SeatRow': int, 'SeatCol': int}
        """
        try:
            self.cursor.execute("DELETE FROM SeatingArrangements WHERE ExamID = ?", (exam_id,))
            if arrangements:
                query = "INSERT INTO SeatingArrangements (ExamID, StudentID, ClassroomID, SeatRow, SeatCol) VALUES (?, ?, ?, ?, ?)"
                data = [(exam_id, a['StudentID'], a['ClassroomID'], a['SeatRow'], a['SeatCol']) for a in arrangements]
                self.cursor.executemany(query, data)
            self.conn.commit()
            return True
        except sqlite3.Error as e:
            print(f"Oturma planı kaydedilirken HATA: {e}")
            self.conn.rollback()
            return False

    def get_seating_arrangement(self, exam_id):
        query = """
        SELECT sa.SeatRow, sa.SeatCol, s.StudentID, s.StudentNo, s.StudentName,
               c.ClassroomID, c.ClassroomName, c.Rows, c.Cols, c.SeatType
        FROM SeatingArrangements sa
        JOIN Students s ON sa.StudentID = s.StudentID
        JOIN Classrooms c ON sa.ClassroomID = c.ClassroomID
        WHERE sa.ExamID = ?
        ORDER BY c.ClassroomName, sa.SeatRow, sa.SeatCol
        """
        try:
            self.cursor.execute(query, (exam_id,))
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"Oturma planı çekilirken HATA: {e}")
            return []

    def get_all_courses_by_department_with_level(self, department_id):
        query = "SELECT CourseID, CourseCode, CourseName, ClassLevel, Instructor FROM Courses WHERE DepartmentID = ?" 
        try:
            self.cursor.execute(query, (department_id,))
            rows = self.cursor.fetchall()
            return [dict(row) for row in rows]
        except sqlite3.Error as e:
            print(f"Sınıf seviyeli dersler alınırken hata: {e}")
            return []
            
if __name__ == '__main__':
    
    
    db = DBManager()
    db.connect()

    print("\n--- Testing User Verification ---")
    admin_user = db.verify_user('admin@kocaeli.edu.tr', 'admin123')
    if admin_user:
        print(f"Admin login successful: {admin_user}")
    else:
        print("Admin login failed.")
        
    fake_user = db.verify_user('fake@user.com', 'fakepass')
    if not fake_user:
        print("Fake user login correctly failed.")

    db.disconnect()

    

    
