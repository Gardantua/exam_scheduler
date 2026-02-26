import datetime
import traceback

class Planner:
    def __init__(self, db, constraints, log_callback):
        self.db = db
        self.constraints = constraints
        self.log = log_callback
        
        self.courses_to_schedule = []
        self.available_classrooms = []
        self.student_schedules = {}
        self.available_timeslots = []
        self.classroom_busy_times = {}
        self.exception_durations = constraints.get('exception_durations', {})
        self.daily_class_counts = {}

        self.schedule = {}
        self.final_schedule = []

    def run(self):
        self.log("Algoritma çalıştırıldı.")

        if not self.db.clear_old_schedule(self.constraints['department_id'], self.constraints['exam_type']):
            self.log("HATA: Eski program veritabanından silinemedi. İşlem durduruldu.", "error")
            return False

        if not self._fetch_data():
            return False

        self.log("Geçerli sınav zaman dilimleri (timeslot) oluşturuluyor...")
        self.available_timeslots = self._generate_timeslots()
        if not self.available_timeslots:
            self.log(f"HATA: Seçilen tarih aralığı ve kısıtlara göre hiç uygun sınav zamanı bulunamadı.", "error")
            return False
        self.log(f"Planlama için {len(self.available_timeslots)} adet zaman dilimi oluşturuldu.")

        self.log("Planlama başlıyor (En çok dersi olan sınıf seviyesi önce)...")

        for course in self.courses_to_schedule:
            self.log(f"Ders yerleştiriliyor: {course['code']} ({course['student_count']} öğrenci)")

            is_placed = False
            for timeslot in self.available_timeslots:

                course_id = course['id']
                exam_duration = self.exception_durations.get(course_id, self.constraints['default_duration'])
                self.log(f"  -> Süre belirlendi: {exam_duration} dk" + (" (İstisna)" if course_id in self.exception_durations else " (Varsayılan)"))

                current_date = timeslot.date()
                course_level = course.get('level', 0)
                MAX_EXAMS_PER_LEVEL_PER_DAY = 2

                current_day_counts = self.daily_class_counts.get(current_date, {})
                current_level_count = current_day_counts.get(course_level, 0)
                
                self.log(f"    DEBUG: Kontrol -> Gün: {current_date.strftime('%d.%m')}, Seviye: {course_level}, Mevcut Sayı: {current_level_count}, Limit: {MAX_EXAMS_PER_LEVEL_PER_DAY}")

                if course_level != 0 and current_level_count >= MAX_EXAMS_PER_LEVEL_PER_DAY:
                    self.log(f"  -> {timeslot.strftime('%d.%m %H:%M')} atlanıyor (Sınıf {course_level} için günlük limit [{MAX_EXAMS_PER_LEVEL_PER_DAY}] aşıldı).")
                    continue

                if self.constraints['no_overlap']:
                    if self.schedule[timeslot]['exam'] is not None:
                        self.log(f"  -> {timeslot.strftime('%d.%m %H:%M')} atlanıyor ('Sınavlar çakışmasın' kuralı aktif ve slot dolu).")
                        continue
                
                needed_capacity = course['student_count']
                available_rooms = self._find_available_classrooms(timeslot, needed_capacity, exam_duration)

                if available_rooms:
                    
                    conflicting_students = self._get_conflicting_students(timeslot, course_id, exam_duration)

                    if not conflicting_students:
                        self._place_exam(timeslot, course, available_rooms, exam_duration)
                        is_placed = True
                        self.log(f"  -> {course['code']} atandı: {timeslot.strftime('%d.%m.%Y %H:%M')}", "success")
                        break
                    else:
                        self.log(f"  -> {timeslot.strftime('%d.%m %H:%M')} atlanıyor (Öğrenci çakışması: {len(conflicting_students)} kişi)")
                else:
                    
                    self.log(f"  -> {timeslot.strftime('%d.%m %H:%M')} atlanıyor (Yetersiz derslik kapasitesi veya derslikler dolu)")
                
            if not is_placed:
                self.log(f"HATA: {course['code']} ({course['name']}) dersi için uygun bir zaman/derslik bulunamadı!", "error")
                self.log("       Kapasite yetersiz veya tüm program dolu. Planlama durduruldu.", "error")
                self.db.rollback_changes()
                return False

        self.log("\nPlanlama tamamlandı. Sonuçlar veritabanına kaydediliyor...")
        try:
            for exam in self.final_schedule:
                self.db.save_exam_to_db(exam['course_id'], exam['type'], exam['date'], exam['time'], exam['duration'], exam['classroom_ids'])
            
            self.db.commit_changes()
            self.log("Tüm sınav programı veritabanına başarıyla kaydedildi!", "success")
        except Exception as e:
            self.log(f"HATA: Program veritabanına kaydedilemedi: {e}", "error")
            self.db.rollback_changes()
            return False

        return True

    def _interleave_courses_by_level(self, courses):
        """
        En çok dersi olan sınıf seviyesi önce planlanır (günlük limiti aşmadan yeterli gün bulabilmesi için).
        Seviyeler ders sayısına göre büyükten küçüğe sıralanır; her seviye kendi içinde öğrenci sayısına
        göre büyükten küçüğe sıralanır. Sonuç: tüm 4.sınıf dersleri, sonra tüm 3.sınıf, vb.
        """
        from collections import defaultdict
        groups = defaultdict(list)
        for c in courses:
            groups[c['level']].append(c)

        for lvl in groups:
            groups[lvl].sort(key=lambda x: x['student_count'], reverse=True)

        # Ders sayısı en fazla olan seviye önce gelir
        sorted_levels = sorted(groups.keys(), key=lambda lvl: len(groups[lvl]), reverse=True)

        result = []
        for lvl in sorted_levels:
            result.extend(groups[lvl])
        return result

    def _fetch_data(self):
        self.log("Veritabanından gerekli veriler çekiliyor...")
        try:
            department_id = self.constraints['department_id']
            selected_course_ids = self.constraints['selected_course_ids']

            all_courses_with_level = self.db.get_all_courses_by_department_with_level(department_id)
            
            if not all_courses_with_level:
                 self.log("UYARI: Bölüme ait ders detayları (sınıf seviyesi dahil) veritabanından alınamadı.", "warning")
                 course_details_map = {}
            else:
                 course_details_map = {c['CourseID']: c for c in all_courses_with_level if c['CourseID'] in selected_course_ids}

            if not any(cid in course_details_map for cid in selected_course_ids):
                 self.log("HATA: Seçilen derslerin hiçbirinin detayı bulunamadı. Ders listesi doğru yüklendi mi?", "error")
                 return False

            self.courses_to_schedule = []
            for course_id in selected_course_ids:
                if course_id in course_details_map:
                    details = course_details_map[course_id]
                    student_count = self.db.get_course_student_count(course_id)
                    class_level = details.get('ClassLevel')
                    if class_level is None:
                        class_level = 0
                        self.log(f"UYARI: Ders {details.get('CourseCode', course_id)} için sınıf seviyesi (ClassLevel) bulunamadı, 0 olarak ayarlandı.", "warning")

                    self.courses_to_schedule.append({
                        'id': course_id,
                        'code': details.get('CourseCode', 'KODSUZ'),
                        'name': details.get('CourseName', 'İSİMSİZ'),
                        'student_count': student_count,
                        'level': int(class_level)
                    })
                else:
                     self.log(f"UYARI: Ders ID {course_id} için detay bulunamadı (all_courses listesinde yok?), planlamaya dahil edilmeyecek.", "warning")

            if not self.courses_to_schedule:
                 self.log("HATA: Planlanacak geçerli ders bulunamadı.", "error")
                 return False

            self.courses_to_schedule = self._interleave_courses_by_level(self.courses_to_schedule)
            level_summary = {}
            for c in self.courses_to_schedule:
                level_summary[c['level']] = level_summary.get(c['level'], 0) + 1
            level_order = sorted(level_summary.keys(), key=lambda lvl: level_summary[lvl], reverse=True)
            self.log(f"Planlanacak {len(self.courses_to_schedule)} ders (seviye dağılımı: {level_summary}). Sıralama: en çok dersi olan seviye önce {level_order}.")

            self.available_classrooms = self.db.get_all_classrooms_by_department(department_id)
            if not self.available_classrooms:
                self.log("HATA: Bu bölüme ait hiç derslik bulunamadı. Planlama yapılamaz.", "error")
                return False
            self.log(f"Bölümde {len(self.available_classrooms)} derslik bulundu.")

            self.student_schedules = self.db.get_student_schedules_for_courses(selected_course_ids)
            self.log(f"Çakışma kontrolü için {len(self.student_schedules)} öğrencinin ders programı yüklendi.")

            return True
            
        except Exception as e:
            self.log(f"Veri çekme sırasında kritik hata: {e}", "error")
            traceback.print_exc()
            return False

    def _generate_timeslots(self):
        
        start_date = self.constraints['start_date']
        end_date = self.constraints['end_date']
        excluded_days = self.constraints['excluded_days']
        
        try:
            
            break_time_minutes = self.constraints.get('break_time', 15)
            if break_time_minutes <= 0:
                break_time_minutes = 15
                self.log("UYARI: Bekleme süresi 0'dan büyük olmalı. Adım aralığı 15dk olarak ayarlandı.", "warning")
                
            slot_interval = datetime.timedelta(minutes=break_time_minutes)
            
        except TypeError:
            self.log("HATA: Bekleme süresi geçerli bir sayı değil. 15dk varsayıldı.", "error")
            slot_interval = datetime.timedelta(minutes=15)

        day_start_time = datetime.time(9, 0)
        day_end_time = datetime.time(17, 30)

        timeslots = []
        current_date = start_date
        
        self.log(f"Zaman dilimleri {slot_interval.total_seconds() / 60} dakikalık aralıklarla oluşturuluyor...")
        
        while current_date <= end_date:
            if current_date.weekday() not in excluded_days:
                current_time = datetime.datetime.combine(current_date, day_start_time)
                end_of_day = datetime.datetime.combine(current_date, day_end_time)

                while current_time <= end_of_day:
                    if current_time not in self.schedule:
                         self.schedule[current_time] = {'exam': None, 'classrooms': [], 'students': set()}
                    timeslots.append(current_time)
                    
                    current_time += slot_interval
            
            current_date += datetime.timedelta(days=1)
            
        if not timeslots:
             self.log(f"Belirtilen tarih aralığında ve saatlerde hiç uygun zaman dilimi üretilemedi.", "warning")
             
        return sorted(timeslots)

    def _find_available_classrooms(self, timeslot, needed_capacity, duration_minutes):
        assigned_classrooms = []
        current_capacity = 0
        
        exam_start_time = timeslot
        exam_end_time = timeslot + datetime.timedelta(minutes=duration_minutes)
        self.log(f"    -> {timeslot.strftime('%d.%m %H:%M')} için derslik aranıyor (İhtiyaç: {needed_capacity}, Süre: {duration_minutes}dk)")

        for room in self.available_classrooms:
            room_id = room['ClassroomID']
            is_room_available = True

            if room_id in self.classroom_busy_times:
                for busy_start, busy_end in self.classroom_busy_times[room_id]:
                    busy_interval_str = f"{busy_start.strftime('%H:%M')}-{busy_end.strftime('%H:%M')}"
                    exam_interval_str = f"{exam_start_time.strftime('%H:%M')}-{exam_end_time.strftime('%H:%M')}"

                    if busy_start < exam_end_time and busy_end > exam_start_time:
                        is_room_available = False
                        self.log(f"      -> Oda '{room['ClassroomName']}' [{room_id}] uygun değil. İstenen aralık [{exam_interval_str}] ile dolu olan [{busy_interval_str}] çakışıyor.")
                        break
            
            if is_room_available:
                assigned_classrooms.append(room)
                current_capacity += room['Capacity']
                
                if current_capacity >= needed_capacity:
                    self.log(f"      -> Kapasite ({current_capacity}/{needed_capacity}) tamamlandı. Seçilenler: {[r['ClassroomName'] for r in assigned_classrooms]}")
                    return assigned_classrooms
                    
        self.log(f"      -> Yetersiz kapasite veya uygun boş derslik bulunamadı: İhtiyaç={needed_capacity}, Uygun bulunan={current_capacity}")
        return None

    def _get_conflicting_students(self, timeslot, course_id, exam_duration_minutes):
        conflicting_students = set()
        
        try:
            new_exam_duration = datetime.timedelta(minutes=exam_duration_minutes)
            break_time = datetime.timedelta(minutes=self.constraints['break_time'])
        except TypeError:
             self.log("HATA: _get_conflicting_students içinde süreler okunamadı.", "error")
             return set()

        new_exam_start = timeslot
        new_exam_end = timeslot + new_exam_duration

        students_taking_this_course = {student_no for student_no, courses in self.student_schedules.items() if course_id in courses}
        if not students_taking_this_course: return set()

        for student_no in students_taking_this_course:
            student_already_scheduled_exams = []
            for slot_time, slot_info in self.schedule.items():
                 if slot_info['exam'] and student_no in slot_info['students']:
                      existing_exam_course_id = slot_info['exam']['id']
                      existing_exam_duration_minutes = self.exception_durations.get(existing_exam_course_id, self.constraints['default_duration'])
                      existing_exam_duration = datetime.timedelta(minutes=existing_exam_duration_minutes)
                      existing_exam_start = slot_time
                      existing_exam_end = existing_exam_start + existing_exam_duration
                      student_already_scheduled_exams.append((existing_exam_start, existing_exam_end))

            for existing_start, existing_end in student_already_scheduled_exams:
                
                condition1_violated = new_exam_start < (existing_end + break_time)
                condition2_violated = new_exam_end > (existing_start - break_time)
                              
                if condition1_violated and condition2_violated:
                    conflicting_students.add(student_no)
                    busy_interval_str = f"{existing_start.strftime('%d.%m %H:%M')}-{existing_end.strftime('%H:%M')}"
                    new_interval_str = f"{new_exam_start.strftime('%d.%m %H:%M')}-{new_exam_end.strftime('%d.%m %H:%M')}"
                    self.log(f"      -> Öğrenci Çakışması ({student_no}): Yeni [{new_interval_str}] ile Mevcut [{busy_interval_str}] + {self.constraints['break_time']}dk bekleme aralığı çakışıyor.")
                    break
            
        return conflicting_students

    def _place_exam(self, timeslot, course, classrooms, exam_duration):
        
        exam_start_time = timeslot
        exam_end_time = timeslot + datetime.timedelta(minutes=exam_duration)

        for room in classrooms:
            room_id = room['ClassroomID']
            if room_id not in self.classroom_busy_times:
                self.classroom_busy_times[room_id] = []
            self.classroom_busy_times[room_id].append((exam_start_time, exam_end_time))
            self.log(f"    -> Oda '{room['ClassroomName']}' [{room_id}] meşgul olarak işaretlendi: {exam_start_time.strftime('%H:%M')}-{exam_end_time.strftime('%H:%M')}")

        students_taking_this_course = set()
        for student_no, courses in self.student_schedules.items():
            if course['id'] in courses:
                students_taking_this_course.add(student_no)
        
        self.schedule[timeslot] = {
            'datetime': timeslot,
            'exam': course,
            'classrooms': classrooms,
            'students': students_taking_this_course,
            'duration': exam_duration
        }
        
        self.final_schedule.append({
            'course_id': course['id'],
            'type': self.constraints['exam_type'],
            'date': timeslot.strftime('%d.%m.%Y'),
            'time': timeslot.strftime('%H:%M'),
            'duration': exam_duration,
            'classroom_ids': [r['ClassroomID'] for r in classrooms]
        })

        exam_date = timeslot.date()
        exam_level = course.get('level', 0)

        if exam_level != 0:
             if exam_date not in self.daily_class_counts:
                  self.daily_class_counts[exam_date] = {}

             current_count = self.daily_class_counts[exam_date].get(exam_level, 0)
             self.daily_class_counts[exam_date][exam_level] = current_count + 1
             self.log(f"    -> Günlük Sayaç Güncellendi: {exam_date.strftime('%d.%m')} Sınıf {exam_level} -> {self.daily_class_counts[exam_date][exam_level]}")