
import customtkinter as ctk
import tkinter.messagebox as messagebox
from tkinter import filedialog
import pandas as pd
import os
import tkinter.ttk as ttk
import datetime
from planner import Planner 
from fpdf import FPDF
import math
import traceback 

class LayoutVisualizer(ctk.CTkToplevel):
    def __init__(self, master, classroom_name, rows, cols, seat_type, assignments):
        super().__init__(master)

        self._cname = classroom_name
        self._seat_type = seat_type
        self._assignments = assignments
        self._rows = 0
        self._cols = 0

        self.title(f"{classroom_name} - Oturma Düzeni")
        self.geometry("800x650")
        self.transient(master)
        self.grab_set()

        layout_frame = ctk.CTkFrame(self)
        layout_frame.pack(expand=True, fill="both", padx=20, pady=20)
        layout_frame.grid_rowconfigure(1, weight=1)
        layout_frame.grid_rowconfigure(2, weight=0)
        layout_frame.grid_columnconfigure(0, weight=1)

        label = ctk.CTkLabel(layout_frame,
                             text=f"{classroom_name} | Düzen: {rows} Satır x {cols} Sütun | Oturma: {seat_type}",
                             font=ctk.CTkFont(size=14))
        label.grid(row=0, column=0, padx=10, pady=(10, 5), sticky="w")

        canvas_frame = ctk.CTkFrame(layout_frame, fg_color="gray20")
        canvas_frame.grid(row=1, column=0, padx=10, pady=(5, 5), sticky="nsew")

        try:
            rows, cols = int(rows), int(cols)
            if rows <= 0 or cols <= 0: raise ValueError("Sıra/Sütun pozitif olmalı")

            self._rows = rows
            self._cols = cols

            for r in range(rows): canvas_frame.grid_rowconfigure(r, weight=1)
            for c in range(cols): canvas_frame.grid_columnconfigure(c, weight=1)

            for r in range(1, rows + 1):
                for c in range(1, cols + 1):

                    seat_key = (classroom_name, r, c)
                    student_info = assignments.get(seat_key)

                    if student_info:
                        student_no = student_info.get('StudentNo', '???')
                        seat_text = f"S:{r} K:{c}\n{student_no}"
                        seat_fg_color = self._apply_appearance_mode(ctk.ThemeManager.theme["CTkButton"]["fg_color"])
                        seat_text_color = self._apply_appearance_mode(ctk.ThemeManager.theme["CTkButton"]["text_color"])
                        seat_hover = True
                        font_size = 9
                    else:
                        seat_text = f"S:{r}\nK:{c}"
                        seat_fg_color = "gray30"
                        seat_text_color = "gray60"
                        seat_hover = False
                        font_size = 10

                    desk = ctk.CTkButton(canvas_frame, text=seat_text,
                                         width=70, height=45,
                                         font=ctk.CTkFont(size=font_size),
                                         corner_radius=3,
                                         fg_color=seat_fg_color, border_width=1, border_color="gray50",
                                         state="disabled", text_color_disabled=seat_text_color,
                                         hover=seat_hover
                                         )
                    desk.grid(row=r-1, column=c-1, padx=2, pady=2, sticky="nsew")

        except ValueError as e:
            error_label = ctk.CTkLabel(canvas_frame, text=f"Hatalı sıra/sütun bilgisi: {e}", text_color="red")
            error_label.pack(expand=True)
        except Exception as e:
             error_label = ctk.CTkLabel(canvas_frame, text=f"Düzen çizilirken hata: {e}", text_color="red")
             error_label.pack(expand=True)

        pdf_button = ctk.CTkButton(
            layout_frame,
            text="Derslik Düzenini PDF Olarak İndir",
            command=self.save_layout_pdf
        )
        pdf_button.grid(row=2, column=0, padx=10, pady=(5, 10), sticky="ew")

    def save_layout_pdf(self):
        if self._rows <= 0 or self._cols <= 0:
            messagebox.showerror("Hata", "Geçerli bir derslik düzeni bulunamadı. PDF oluşturulamıyor.", parent=self)
            return

        import os
        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF dosyası", "*.pdf")],
            title="Derslik Düzenini PDF Olarak Kaydet",
            initialfile=f"{self._cname}_Oturma_Duzeni.pdf",
            parent=self
        )
        if not file_path:
            return

        try:
            pdf = FPDF(orientation='L', unit='mm', format='A4')
            pdf.add_page()

            font_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'DejaVuSansCondensed.ttf')
            pdf.add_font('DejaVu', '', font_path, uni=True)

            pdf.set_font('DejaVu', '', 13)
            pdf.cell(0, 10, f"{self._cname} - Oturma Düzeni", ln=True, align='C')
            pdf.set_font('DejaVu', '', 10)
            pdf.cell(0, 8, f"Düzen: {self._rows} Satır x {self._cols} Sütun  |  Oturma Tipi: {self._seat_type}", ln=True, align='C')
            pdf.ln(5)

            usable_width = pdf.w - 20
            cell_w = max(15.0, min(40.0, usable_width / self._cols))
            cell_h = 12.0

            pdf.set_font('DejaVu', '', 7)
            for r in range(1, self._rows + 1):
                row_x = (pdf.w - cell_w * self._cols) / 2
                pdf.set_x(row_x)
                for c in range(1, self._cols + 1):
                    seat_key = (self._cname, r, c)
                    student_info = self._assignments.get(seat_key)
                    if student_info:
                        text = str(student_info.get('StudentNo', '???'))
                        pdf.set_fill_color(173, 216, 230)
                    else:
                        text = ""
                        pdf.set_fill_color(230, 230, 230)
                    pdf.cell(cell_w, cell_h, text, border=1, fill=True, align='C')
                pdf.ln()

            pdf.output(file_path)
            messagebox.showinfo("Başarılı", f"Derslik düzeni PDF olarak kaydedildi:\n{file_path}", parent=self)

        except Exception as e:
            messagebox.showerror("PDF Hatası", f"PDF oluşturulurken hata oluştu:\n{e}\n\n'DejaVuSansCondensed.ttf' dosyasının proje klasöründe olduğundan emin olun.", parent=self)


class MainView(ctk.CTkToplevel):
    def __init__(self, master, user_data, db_manager): 
        super().__init__(master) 

        self.user_data = user_data
        self.db = db_manager

        self.admin_dept_id = None
        self.admin_dept_map = {}

        self._check_initial_states()

        self.course_checkbox_vars = {}
        self.selected_course_file = None
        self.selected_student_file = None
        self.editing_classroom_id = None
        self.exception_durations = {}
        self.current_seating_plan = [] 
        self.current_exam_info = None 

        self.title("Sınav Takvimi Sistemi - Ana Ekran")
        self.geometry("1100x700")
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1) 

        self.create_header()

        self.tab_view = ctk.CTkTabview(self, anchor="w")
        self.tab_view.grid(row=1, column=0, padx=20, pady=10, sticky="nsew")

        self.classrooms_tab = self.tab_view.add("Derslik Yönetimi")
        self.courses_tab = self.tab_view.add("Ders Listesi Yükle")
        self.students_tab = self.tab_view.add("Öğrenci Listesi Yükle")
        self.student_list_tab = self.tab_view.add("Öğrenci Listesi")
        self.course_list_tab = self.tab_view.add("Ders Listesi")
        self.scheduler_tab = self.tab_view.add("Sınav Programı Oluştur")
        self.schedule_view_tab = self.tab_view.add("Programı Görüntüle")
        self.seating_plan_tab = self.tab_view.add("Oturma Planı")
        if self.user_data['Role'] == 'Admin':
            self.user_management_tab = self.tab_view.add("Kullanıcı Yönetimi")

        self.setup_classrooms_tab()
        self.setup_courses_tab()
        self.setup_students_tab()
        self.setup_student_list_tab()
        self.setup_course_list_tab()
        self.setup_scheduler_tab()
        self.setup_schedule_view_tab()
        self.setup_seating_plan_tab()
        if self.user_data['Role'] == 'Admin':
            self.setup_user_management_tab()

        self._update_tab_states()

    def _get_dept_id(self):
        if self.user_data.get('Role') == 'Admin':
            return self.admin_dept_id
        return self.user_data.get('DepartmentID')

    def _on_admin_dept_change(self, selected_name):
        self.admin_dept_id = self.admin_dept_map.get(selected_name)
        self._update_tab_states()
        self.refresh_classroom_list()

    def on_closing(self):
        if hasattr(self.master, 'on_closing'):
             self.master.on_closing()
        else:
             self.destroy()

    def create_header(self):
        role = self.user_data['Role']
        welcome_text = "Hoş Geldiniz!"
        dept_name = ""
        if role == 'Admin':
            welcome_text = "Hoş Geldiniz, Admin!"
        elif role == 'Coordinator':
            welcome_text = "Hoş Geldiniz, Koordinatör!"
            dept_id = self.user_data.get('DepartmentID')
            dept_name = self.db.get_department_name(dept_id) if dept_id else "Bölüm Atanmamış"

        header_frame = ctk.CTkFrame(self, corner_radius=0, height=50)
        header_frame.grid(row=0, column=0, sticky="ew")
        header_frame.grid_columnconfigure(1, weight=1)

        welcome_label = ctk.CTkLabel(header_frame, text=welcome_text, font=ctk.CTkFont(size=18, weight="bold"))
        welcome_label.grid(row=0, column=0, padx=20, pady=10, sticky="w")

        if role == 'Admin':
            all_depts = self.db.get_all_departments()
            self.admin_dept_map = all_depts
            dept_names = list(all_depts.keys())
            if dept_names:
                self.admin_dept_id = all_depts[dept_names[0]]
                self.admin_dept_var = ctk.StringVar(value=dept_names[0])
            else:
                self.admin_dept_var = ctk.StringVar(value="Bölüm yok")

            admin_dept_label = ctk.CTkLabel(header_frame, text="Aktif Bölüm:", font=ctk.CTkFont(size=13))
            admin_dept_label.grid(row=0, column=1, padx=(20, 5), pady=10, sticky="e")

            admin_dept_menu = ctk.CTkOptionMenu(
                header_frame,
                variable=self.admin_dept_var,
                values=dept_names if dept_names else ["Bölüm yok"],
                command=self._on_admin_dept_change,
                width=220
            )
            admin_dept_menu.grid(row=0, column=2, padx=(0, 20), pady=10, sticky="e")
            header_frame.grid_columnconfigure(2, weight=0)

        elif dept_name:
            dept_label = ctk.CTkLabel(header_frame, text=f"Bölüm: {dept_name}", font=ctk.CTkFont(size=14))
            dept_label.grid(row=0, column=1, padx=20, pady=10, sticky="e")


    def setup_classrooms_tab(self):
        tab = self.classrooms_tab
        tab.grid_columnconfigure(1, weight=3)
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        
        content_frame = ctk.CTkFrame(tab, fg_color="transparent")
        content_frame.grid(row=0, column=0, columnspan=2, sticky="nsew") 
        content_frame.grid_columnconfigure(1, weight=3) 
        content_frame.grid_columnconfigure(0, weight=1) 
        content_frame.grid_rowconfigure(0, weight=1) 

        form_frame = ctk.CTkFrame(content_frame)
        form_frame.grid(row=0, column=0, padx=(20, 10), pady=20, sticky="nsew") 
        form_frame.grid_columnconfigure(0, weight=1) 

        form_label = ctk.CTkLabel(form_frame, text="Yeni Derslik Ekle / Düzenle", font=ctk.CTkFont(size=16, weight="bold"))
        form_label.grid(row=0, column=0, padx=20, pady=(10, 15), sticky="w")

        code_label = ctk.CTkLabel(form_frame, text="Derslik Kodu:")
        code_label.grid(row=1, column=0, padx=20, pady=(5, 0), sticky="w")
        self.classroom_code_entry = ctk.CTkEntry(form_frame, placeholder_text="örn: 3001")
        self.classroom_code_entry.grid(row=2, column=0, padx=20, pady=(0, 10), sticky="ew")

        name_label = ctk.CTkLabel(form_frame, text="Derslik Adı:")
        name_label.grid(row=3, column=0, padx=20, pady=(5, 0), sticky="w")
        self.classroom_name_entry = ctk.CTkEntry(form_frame, placeholder_text="örn: 301 veya Büyük Amfi")
        self.classroom_name_entry.grid(row=4, column=0, padx=20, pady=(0, 10), sticky="ew")

        capacity_label = ctk.CTkLabel(form_frame, text="Kapasite (Sınav Öğrenci Sayısı):")
        capacity_label.grid(row=5, column=0, padx=20, pady=(5, 0), sticky="w")
        self.capacity_entry = ctk.CTkEntry(form_frame, placeholder_text="örn: 42")
        self.capacity_entry.grid(row=6, column=0, padx=20, pady=(0, 10), sticky="ew")

        rows_label = ctk.CTkLabel(form_frame, text="Satır Sayısı (Boyuna Sıra):")
        rows_label.grid(row=7, column=0, padx=20, pady=(5, 0), sticky="w")
        self.rows_entry = ctk.CTkEntry(form_frame, placeholder_text="örn: 9")
        self.rows_entry.grid(row=8, column=0, padx=20, pady=(0, 10), sticky="ew")

        cols_label = ctk.CTkLabel(form_frame, text="Sütun Sayısı (Enine Sıra):")
        cols_label.grid(row=9, column=0, padx=20, pady=(5, 0), sticky="w")
        self.cols_entry = ctk.CTkEntry(form_frame, placeholder_text="örn: 7")
        self.cols_entry.grid(row=10, column=0, padx=20, pady=(0, 10), sticky="ew")

        seat_type_label = ctk.CTkLabel(form_frame, text="Sıra Yapısı:")
        seat_type_label.grid(row=11, column=0, padx=20, pady=(5, 0), sticky="w")
        self.seat_type_entry = ctk.CTkEntry(form_frame, placeholder_text="örn: 2'li veya 3")
        self.seat_type_entry.grid(row=12, column=0, padx=20, pady=(0, 10), sticky="ew")

        self.add_button = ctk.CTkButton(form_frame, text="Dersliği Ekle", command=self.add_new_classroom)
        self.add_button.grid(row=13, column=0, padx=20, pady=(15, 5), sticky="ew")

        self.cancel_edit_button = ctk.CTkButton(form_frame, text="İptal", command=self.reset_classroom_form, fg_color="gray50", hover_color="gray40")

        self.status_label = ctk.CTkLabel(form_frame, text="", font=ctk.CTkFont(size=12))
        self.status_label.grid(row=15, column=0, padx=20, pady=(5, 10), sticky="ew") 

        list_container = ctk.CTkFrame(content_frame)
        list_container.grid(row=0, column=1, padx=(10, 20), pady=20, sticky="nsew")
        list_container.grid_rowconfigure(2, weight=1) 
        list_container.grid_columnconfigure(0, weight=1) 

        list_label = ctk.CTkLabel(list_container, text="Bölüme Ait Derslikler", font=ctk.CTkFont(size=16, weight="bold"))
        list_label.grid(row=0, column=0, pady=10, padx=20, sticky="w")

        search_frame = ctk.CTkFrame(list_container, fg_color="transparent")
        search_frame.grid(row=1, column=0, padx=20, pady=(0, 10), sticky="ew")
        search_frame.grid_columnconfigure(0, weight=1) 
        self.search_entry = ctk.CTkEntry(search_frame, placeholder_text="Derslik Koduna Göre Ara...")
        self.search_entry.grid(row=0, column=0, sticky="ew")
        self.search_button = ctk.CTkButton(search_frame, text="Ara", width=60, command=self.search_event)
        self.search_button.grid(row=0, column=1, padx=(10, 0))
        self.clear_search_button = ctk.CTkButton(search_frame, text="Temizle", width=60, command=lambda: [self.search_entry.delete(0, 'end'), self.search_event()])
        self.clear_search_button.grid(row=0, column=2, padx=(5, 0))

        self.classroom_list_frame = ctk.CTkScrollableFrame(list_container, label_text="")
        self.classroom_list_frame.grid(row=2, column=0, padx=10, pady=10, sticky="nsew")

        self.reset_classroom_form()
        self.refresh_classroom_list()

    def setup_courses_tab(self):
        tab = self.courses_tab
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        self.courses_warning_frame = ctk.CTkFrame(tab, fg_color="transparent")
        msg_label = ctk.CTkLabel(self.courses_warning_frame, text="Bu bölümü kullanabilmek için önce 'Derslik Yönetimi' sekmesinden\nen az bir derslik eklemelisiniz.",
                                 wraplength=400, justify="center", text_color="orange", font=ctk.CTkFont(size=14))
        msg_label.pack(expand=True, padx=20, pady=20)

        self.courses_content_frame = ctk.CTkFrame(tab, fg_color="transparent")
        container = ctk.CTkFrame(self.courses_content_frame)
        container.pack(padx=20, pady=20, fill="x", anchor="n") # Üste yasla
        title = ctk.CTkLabel(container, text="Ders Listesini Excel'den Yükle", font=ctk.CTkFont(size=16, weight="bold"))
        title.pack(anchor="w", padx=10, pady=10)
        file_frame = ctk.CTkFrame(container, fg_color="transparent")
        file_frame.pack(fill="x", padx=10, pady=5)
        file_frame.grid_columnconfigure(0, weight=1)
        self.course_file_label = ctk.CTkLabel(file_frame, text="Henüz dosya seçilmedi.", font=ctk.CTkFont(slant="italic"))
        self.course_file_label.grid(row=0, column=0, padx=(0, 10), sticky="ew")
        self.select_course_file_button = ctk.CTkButton(file_frame, text="Dosya Seç", width=100, command=self.select_course_file)
        self.select_course_file_button.grid(row=0, column=1)
        self.upload_course_file_button = ctk.CTkButton(container, text="Dersleri Veritabanına Yükle", height=40, command=self.upload_courses)
        self.upload_course_file_button.pack(fill="x", padx=10, pady=10)
        self.course_status_label = ctk.CTkLabel(container, text="", font=ctk.CTkFont(size=12))
        self.course_status_label.pack(fill="x", padx=10, pady=5)

    def setup_students_tab(self):
        tab = self.students_tab
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        self.students_warning_frame = ctk.CTkFrame(tab, fg_color="transparent")
        msg_label = ctk.CTkLabel(self.students_warning_frame, text="Bu bölümü kullanabilmek için önce 'Derslik Yönetimi' sekmesinden\nen az bir derslik eklemelisiniz.",
                                 wraplength=400, justify="center", text_color="orange", font=ctk.CTkFont(size=14))
        msg_label.pack(expand=True, padx=20, pady=20)

        self.students_content_frame = ctk.CTkFrame(tab, fg_color="transparent")
        container = ctk.CTkFrame(self.students_content_frame)
        container.pack(padx=20, pady=20, fill="x", anchor="n") # Üste yasla
        title = ctk.CTkLabel(container, text="Öğrenci Listesini Excel'den Yükle", font=ctk.CTkFont(size=16, weight="bold"))
        title.pack(anchor="w", padx=10, pady=10)
        file_frame = ctk.CTkFrame(container, fg_color="transparent")
        file_frame.pack(fill="x", padx=10, pady=5)
        file_frame.grid_columnconfigure(0, weight=1)
        self.student_file_label = ctk.CTkLabel(file_frame, text="Henüz dosya seçilmedi.", font=ctk.CTkFont(slant="italic"))
        self.student_file_label.grid(row=0, column=0, padx=(0, 10), sticky="ew")
        self.select_student_file_button = ctk.CTkButton(file_frame, text="Dosya Seç", width=100, command=self.select_student_file)
        self.select_student_file_button.grid(row=0, column=1)
        self.upload_student_file_button = ctk.CTkButton(container, text="Öğrencileri Veritabanına Yükle", height=40, command=self.upload_students)
        self.upload_student_file_button.pack(fill="x", padx=10, pady=10)
        self.student_status_label = ctk.CTkLabel(container, text="", font=ctk.CTkFont(size=12))
        self.student_status_label.pack(fill="x", padx=10, pady=5)

    def setup_student_list_tab(self):
        tab = self.student_list_tab
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        self.student_list_warning_frame = ctk.CTkFrame(tab, fg_color="transparent")
        msg_label = ctk.CTkLabel(self.student_list_warning_frame, text="Bu bölümü kullanabilmek için önce 'Ders Listesi Yükle' ve 'Öğrenci Listesi Yükle' sekmelerinden\nExcel dosyalarını yüklemelisiniz.",
                                 wraplength=500, justify="center", text_color="orange", font=ctk.CTkFont(size=14))
        msg_label.pack(expand=True, padx=20, pady=20)

        self.student_list_content_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.student_list_content_frame.grid_columnconfigure(0, weight=1)
        self.student_list_content_frame.grid_rowconfigure(1, weight=1) 

        search_frame = ctk.CTkFrame(self.student_list_content_frame)
        search_frame.pack(padx=20, pady=20, fill="x")
        search_frame.grid_columnconfigure(1, weight=1)
        search_label = ctk.CTkLabel(search_frame, text="Öğrenci Numarası ile Ara:", font=ctk.CTkFont(size=14, weight="bold"))
        search_label.grid(row=0, column=0, padx=10, pady=10, sticky="w")
        self.student_search_entry = ctk.CTkEntry(search_frame, placeholder_text="Öğrenci No")
        self.student_search_entry.grid(row=0, column=1, padx=10, pady=10, sticky="ew")
        self.student_search_button = ctk.CTkButton(search_frame, text="Ara", width=100, command=self.search_student_event)
        self.student_search_button.grid(row=0, column=2, padx=10, pady=10)
        self.student_result_frame = ctk.CTkFrame(self.student_list_content_frame, fg_color="gray20")
        self.student_result_frame.pack(padx=20, pady=(0, 20), fill="both", expand=True)

    def setup_course_list_tab(self):
        tab = self.course_list_tab
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        self.course_list_warning_frame = ctk.CTkFrame(tab, fg_color="transparent")
        msg_label = ctk.CTkLabel(self.course_list_warning_frame, text="Bu bölümü kullanabilmek için önce 'Ders Listesi Yükle' ve 'Öğrenci Listesi Yükle' sekmelerinden\nExcel dosyalarını yüklemelisiniz.",
                                 wraplength=500, justify="center", text_color="orange", font=ctk.CTkFont(size=14))
        msg_label.pack(expand=True, padx=20, pady=20)

        self.course_list_content_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.course_list_content_frame.grid_columnconfigure(0, weight=1)
        self.course_list_content_frame.grid_columnconfigure(1, weight=1)
        self.course_list_content_frame.grid_rowconfigure(0, weight=1)

        style = ttk.Style()
        style.theme_use("default")
        bg_color = self._apply_appearance_mode(ctk.ThemeManager.theme["CTkFrame"]["fg_color"])
        text_color = self._apply_appearance_mode(ctk.ThemeManager.theme["CTkLabel"]["text_color"])
        selected_color = self._apply_appearance_mode(ctk.ThemeManager.theme["CTkButton"]["fg_color"])
        style.configure("Treeview", background=bg_color, foreground=text_color, fieldbackground=bg_color, borderwidth=0, rowheight=25)
        style.map('Treeview', background=[('selected', selected_color)], foreground=[('selected', text_color)])
        style.configure("Treeview.Heading", background=bg_color, foreground=text_color, borderwidth=1, font=ctk.CTkFont(size=12, weight="bold")) 

        left_frame = ctk.CTkFrame(self.course_list_content_frame)
        left_frame.grid(row=0, column=0, padx=(20, 10), pady=20, sticky="nsew")
        left_frame.grid_rowconfigure(1, weight=1)
        left_frame.grid_columnconfigure(0, weight=1)
        left_label = ctk.CTkLabel(left_frame, text="Bölüm Dersleri", font=ctk.CTkFont(size=16, weight="bold"))
        left_label.grid(row=0, column=0, padx=10, pady=10)
        self.course_tree = ttk.Treeview(left_frame, columns=("code", "name"), show="headings", style="Treeview") 
        self.course_tree.heading("code", text="Ders Kodu"); self.course_tree.heading("name", text="Ders Adı")
        self.course_tree.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        right_frame = ctk.CTkFrame(self.course_list_content_frame)
        right_frame.grid(row=0, column=1, padx=(10, 20), pady=20, sticky="nsew")
        right_frame.grid_rowconfigure(1, weight=1)
        right_frame.grid_columnconfigure(0, weight=1)
        self.right_label = ctk.CTkLabel(right_frame, text="Dersi Alan Öğrenciler", font=ctk.CTkFont(size=16, weight="bold"))
        self.right_label.grid(row=0, column=0, padx=10, pady=10)
        self.student_tree = ttk.Treeview(right_frame, columns=("no", "name"), show="headings", style="Treeview") 
        self.student_tree.heading("no", text="Öğrenci No"); self.student_tree.heading("name", text="Adı Soyadı")
        self.student_tree.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        self.course_tree.bind("<<TreeviewSelect>>", self.on_course_selected)

    def setup_scheduler_tab(self):
        tab = self.scheduler_tab
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        self.scheduler_warning_frame = ctk.CTkFrame(tab, fg_color="transparent")
        msg_label = ctk.CTkLabel(self.scheduler_warning_frame, text="Bu bölümü kullanabilmek için önce 'Ders Listesi Yükle' ve 'Öğrenci Listesi Yükle' sekmelerinden\nExcel dosyalarını yüklemelisiniz.",
                                 wraplength=500, justify="center", text_color="orange", font=ctk.CTkFont(size=14))
        msg_label.pack(expand=True, padx=20, pady=20) 

        self.scheduler_content_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.scheduler_content_frame.grid_columnconfigure(0, weight=2) 
        self.scheduler_content_frame.grid_columnconfigure(1, weight=3) 
        self.scheduler_content_frame.grid_columnconfigure(2, weight=2) 
        self.scheduler_content_frame.grid_rowconfigure(0, weight=1) 
        self.scheduler_content_frame.grid_rowconfigure(1, weight=0) 
        self.scheduler_content_frame.grid_rowconfigure(2, weight=0) 

        
        constraints_frame = ctk.CTkFrame(self.scheduler_content_frame)
        constraints_frame.grid(row=0, column=0, padx=(20, 10), pady=20, sticky="nsew")
        constraints_frame.grid_columnconfigure(0, weight=1) 
        title1 = ctk.CTkLabel(constraints_frame, text="1. Kısıtları Belirleyin", font=ctk.CTkFont(size=16, weight="bold")); title1.grid(row=0, column=0, padx=20, pady=(15, 10), sticky="w")
        date_label = ctk.CTkLabel(constraints_frame, text="Sınav Tarih Aralığı (GG.AA.YYYY):"); date_label.grid(row=1, column=0, padx=20, pady=(10, 0), sticky="w")
        date_frame = ctk.CTkFrame(constraints_frame, fg_color="transparent"); date_frame.grid(row=2, column=0, padx=20, pady=5, sticky="ew"); date_frame.grid_columnconfigure(0, weight=1); date_frame.grid_columnconfigure(2, weight=1)
        self.start_date_entry = ctk.CTkEntry(date_frame, placeholder_text="Başlangıç"); self.start_date_entry.grid(row=0, column=0, padx=(0, 5), sticky="ew")
        date_sep_label = ctk.CTkLabel(date_frame, text="-", width=10); date_sep_label.grid(row=0, column=1, padx=0)
        self.end_date_entry = ctk.CTkEntry(date_frame, placeholder_text="Bitiş"); self.end_date_entry.grid(row=0, column=2, padx=(5, 0), sticky="ew")
        days_label = ctk.CTkLabel(constraints_frame, text="Hariç Günler:"); days_label.grid(row=3, column=0, padx=20, pady=(10, 0), sticky="w")
        days_frame = ctk.CTkFrame(constraints_frame, fg_color="transparent"); days_frame.grid(row=4, column=0, padx=20, pady=5, sticky="w")
        self.saturday_var = ctk.StringVar(value="on"); self.saturday_check = ctk.CTkCheckBox(days_frame, text="Cmt", variable=self.saturday_var, onvalue="on", offvalue="off", width=10); self.saturday_check.pack(side="left", padx=5) 
        self.sunday_var = ctk.StringVar(value="on"); self.sunday_check = ctk.CTkCheckBox(days_frame, text="Paz", variable=self.sunday_var, onvalue="on", offvalue="off", width=10); self.sunday_check.pack(side="left", padx=5)
        type_label = ctk.CTkLabel(constraints_frame, text="Sınav Türü:"); type_label.grid(row=5, column=0, padx=20, pady=(10, 0), sticky="w")
        self.exam_type_var = ctk.StringVar(value="Vize"); self.exam_type_menu = ctk.CTkOptionMenu(constraints_frame, variable=self.exam_type_var, values=["Vize", "Final", "Bütünleme"]); self.exam_type_menu.grid(row=6, column=0, padx=20, pady=5, sticky="ew")
        duration_frame = ctk.CTkFrame(constraints_frame, fg_color="transparent"); duration_frame.grid(row=7, column=0, padx=20, pady=10, sticky="ew"); duration_frame.grid_columnconfigure(0, weight=1); duration_frame.grid_columnconfigure(1, weight=1)
        duration_label = ctk.CTkLabel(duration_frame, text="Vars. Süre(dk):"); duration_label.grid(row=0, column=0, padx=(0, 5), pady=5, sticky="w")
        self.duration_entry = ctk.CTkEntry(duration_frame, placeholder_text="75"); self.duration_entry.insert(0, "75"); self.duration_entry.grid(row=1, column=0, padx=(0, 5), pady=5, sticky="ew")
        break_label = ctk.CTkLabel(duration_frame, text="Bekleme(dk):"); break_label.grid(row=0, column=1, padx=(5, 0), pady=5, sticky="w")
        self.break_entry = ctk.CTkEntry(duration_frame, placeholder_text="15"); self.break_entry.insert(0, "15"); self.break_entry.grid(row=1, column=1, padx=(5, 0), pady=5, sticky="ew")
        self.no_overlap_var = ctk.StringVar(value="off"); self.no_overlap_check = ctk.CTkCheckBox(constraints_frame, text="Sınavlar Çakışmasın", variable=self.no_overlap_var, onvalue="on", offvalue="off"); self.no_overlap_check.grid(row=8, column=0, padx=20, pady=10, sticky="w")


        course_selection_frame = ctk.CTkFrame(self.scheduler_content_frame)
        course_selection_frame.grid(row=0, column=1, padx=(10, 10), pady=20, sticky="nsew")
        course_selection_frame.grid_columnconfigure(0, weight=1)
        course_selection_frame.grid_rowconfigure(1, weight=1) # Liste genişlesin

        title2 = ctk.CTkLabel(course_selection_frame, text="2. Sınav Derslerini Seçin", font=ctk.CTkFont(size=16, weight="bold"))
        title2.grid(row=0, column=0, padx=20, pady=(15, 10), sticky="w")

        self.course_scroll_frame = ctk.CTkScrollableFrame(course_selection_frame, label_text="") 
        self.course_scroll_frame.grid(row=1, column=0, padx=15, pady=5, sticky="nsew")
        
        
        exception_frame = ctk.CTkFrame(self.scheduler_content_frame)
        exception_frame.grid(row=0, column=2, padx=(10, 20), pady=20, sticky="nsew")
        exception_frame.grid_columnconfigure(0, weight=1) 
        exception_frame.grid_rowconfigure(3, weight=1) 

        exception_title = ctk.CTkLabel(exception_frame, text="3. İstisna Süreleri", font=ctk.CTkFont(size=16, weight="bold"))
        exception_title.grid(row=0, column=0, padx=15, pady=(15, 10), sticky="w")

        exception_input_frame = ctk.CTkFrame(exception_frame, fg_color="transparent")
        exception_input_frame.grid(row=1, column=0, padx=15, pady=5, sticky="ew")
        exception_input_frame.grid_columnconfigure(0, weight=1) 
        exception_input_frame.grid_columnconfigure(1, weight=0) 
        exception_input_frame.grid_columnconfigure(2, weight=0) 

        self.exception_course_var = ctk.StringVar(value="Ders Seçin...")
        self.exception_course_menu = ctk.CTkOptionMenu(exception_input_frame, variable=self.exception_course_var, values=["Ders Seçin..."], dynamic_resizing=False) 
        self.exception_course_menu.grid(row=0, column=0, padx=(0, 5), pady=5, sticky="ew")

        self.exception_duration_entry = ctk.CTkEntry(exception_input_frame, placeholder_text="Süre", width=60) 
        self.exception_duration_entry.grid(row=0, column=1, padx=0, pady=5) 

        self.add_exception_button = ctk.CTkButton(exception_input_frame, text="Ata", width=40, command=self.add_exception_duration_event) 
        self.add_exception_button.grid(row=0, column=2, padx=(5, 0), pady=5)

        self.exceptions_display_scroll = ctk.CTkScrollableFrame(exception_frame, label_text="Atanmış İstisnalar")
        self.exceptions_display_scroll.grid(row=2, column=0, padx=15, pady=(10, 10), sticky="nsew")
        self.exceptions_display_label = ctk.CTkLabel(self.exceptions_display_scroll, text=" Yok", justify="left", anchor="nw",
                                                      font=ctk.CTkFont(size=12))
        self.exceptions_display_label.pack(anchor="nw", padx=5, pady=2) 


        
        self.generate_button = ctk.CTkButton(self.scheduler_content_frame, text="Sınav Programını Oluştur", height=45, font=ctk.CTkFont(size=16, weight="bold"), command=self.generate_schedule_event)
        self.generate_button.grid(row=1, column=0, columnspan=3, padx=20, pady=(10, 5), sticky="ew") 

        self.schedule_log_textbox = ctk.CTkTextbox(self.scheduler_content_frame, height=120, font=ctk.CTkFont(family="Consolas", size=11)) 
        self.schedule_log_textbox.grid(row=2, column=0, columnspan=3, padx=20, pady=(0, 20), sticky="nsew") 
        self.schedule_log_textbox.insert("end", "Program oluşturmaya hazır...\n")

        
        self._refresh_scheduler_course_list()

    def setup_schedule_view_tab(self):
        """'Programı Görüntüle' sekmesini (Uyarı/İçerik) oluşturur."""
        tab = self.schedule_view_tab
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        self.schedule_view_warning_frame = ctk.CTkFrame(tab, fg_color="transparent")
        msg_label = ctk.CTkLabel(self.schedule_view_warning_frame, text="Bu bölümü kullanabilmek için önce 'Sınav Programı Oluştur' sekmesinden\nbir program oluşturmalısınız.",
                                 wraplength=500, justify="center", text_color="orange", font=ctk.CTkFont(size=14))
        msg_label.pack(expand=True, padx=20, pady=20)

        self.schedule_view_content_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.schedule_view_content_frame.grid_columnconfigure(0, weight=1)
        self.schedule_view_content_frame.grid_rowconfigure(1, weight=1)

        top_frame = ctk.CTkFrame(self.schedule_view_content_frame)
        top_frame.grid(row=0, column=0, padx=20, pady=20, sticky="ew")
        top_frame.grid_columnconfigure(1, weight=1) # Butonları ayır
        refresh_button = ctk.CTkButton(top_frame, text="Programı Yenile", width=150, command=self.refresh_schedule_view)
        refresh_button.grid(row=0, column=0, padx=10, pady=10, sticky="w")
        export_button = ctk.CTkButton(top_frame, text="Excel Olarak Dışa Aktar", width=180, command=self.export_schedule_to_excel)
        export_button.grid(row=0, column=2, padx=10, pady=10, sticky="e")

        style = ttk.Style() 
        
        style.theme_use("default"); bg_color=self._apply_appearance_mode(ctk.ThemeManager.theme["CTkFrame"]["fg_color"]); text_color=self._apply_appearance_mode(ctk.ThemeManager.theme["CTkLabel"]["text_color"]); selected_color=self._apply_appearance_mode(ctk.ThemeManager.theme["CTkButton"]["fg_color"]); style.configure("Schedule.Treeview", background=bg_color, foreground=text_color, fieldbackground=bg_color, borderwidth=0, rowheight=25); style.map('Schedule.Treeview', background=[('selected', selected_color)], foreground=[('selected', text_color)]); style.configure("Schedule.Treeview.Heading", background=bg_color, foreground=text_color, borderwidth=1, font=ctk.CTkFont(size=12, weight="bold")) # Font ayarı

        self.schedule_tree = ttk.Treeview(self.schedule_view_content_frame, style="Schedule.Treeview", columns=("Tarih", "Saat", "Ders Adı", "Öğretim Elemanı", "Derslikler"))
        self.schedule_tree.column("#0", width=0, stretch=ctk.NO); self.schedule_tree.column("Tarih", anchor="w", width=100); self.schedule_tree.column("Saat", anchor="center", width=80); self.schedule_tree.column("Ders Adı", anchor="w", width=250); self.schedule_tree.column("Öğretim Elemanı", anchor="w", width=200); self.schedule_tree.column("Derslikler", anchor="w", width=200)
        self.schedule_tree.heading("Tarih", text="Tarih"); self.schedule_tree.heading("Saat", text="Saat"); self.schedule_tree.heading("Ders Adı", text="Ders Adı"); self.schedule_tree.heading("Öğretim Elemanı", text="Öğr. Elemanı"); self.schedule_tree.heading("Derslikler", text="Derslikler")
        self.schedule_tree.grid(row=1, column=0, padx=20, pady=(0, 20), sticky="nsew")

    def setup_seating_plan_tab(self):
        tab = self.seating_plan_tab
        tab.grid_columnconfigure(0, weight=1)
        tab.grid_rowconfigure(0, weight=1)

        self.seating_plan_warning_frame = ctk.CTkFrame(tab, fg_color="transparent")
        msg_label = ctk.CTkLabel(self.seating_plan_warning_frame, text="Bu bölümü kullanabilmek için önce 'Sınav Programı Oluştur' sekmesinden\nbir program oluşturmalısınız.",
                                 wraplength=500, justify="center", text_color="orange", font=ctk.CTkFont(size=14))
        msg_label.pack(expand=True, padx=20, pady=20)

        self.seating_plan_content_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.seating_plan_content_frame.grid_columnconfigure(0, weight=1)
        self.seating_plan_content_frame.grid_columnconfigure(1, weight=2) 
        self.seating_plan_content_frame.grid_rowconfigure(0, weight=1)

        left_frame = ctk.CTkFrame(self.seating_plan_content_frame)
        left_frame.grid(row=0, column=0, padx=(20, 10), pady=20, sticky="nsew")
        left_frame.grid_rowconfigure(1, weight=1)
        left_frame.grid_columnconfigure(0, weight=1)
        left_title = ctk.CTkLabel(left_frame, text="Planlanmış Sınavlar", font=ctk.CTkFont(size=16, weight="bold"))
        left_title.grid(row=0, column=0, padx=10, pady=10, sticky="w")
        style = ttk.Style()
        
        style.theme_use("default"); bg_color=self._apply_appearance_mode(ctk.ThemeManager.theme["CTkFrame"]["fg_color"]); text_color=self._apply_appearance_mode(ctk.ThemeManager.theme["CTkLabel"]["text_color"]); selected_color=self._apply_appearance_mode(ctk.ThemeManager.theme["CTkButton"]["fg_color"]); style.configure("Schedule.Treeview", background=bg_color, foreground=text_color, fieldbackground=bg_color, borderwidth=0, rowheight=25); style.map('Schedule.Treeview', background=[('selected', selected_color)], foreground=[('selected', text_color)]); style.configure("Schedule.Treeview.Heading", background=bg_color, foreground=text_color, borderwidth=1, font=ctk.CTkFont(size=12, weight="bold"))

        self.exam_list_tree = ttk.Treeview(left_frame, style="Schedule.Treeview", columns=("Kod", "Ad", "Tarih", "Saat", "Kişi", "Derslikler"))
        self.exam_list_tree.column("#0", width=0, stretch=ctk.NO); self.exam_list_tree.column("Kod", anchor="w", width=80); self.exam_list_tree.column("Ad", anchor="w", width=150); self.exam_list_tree.column("Tarih", anchor="center", width=90); self.exam_list_tree.column("Saat", anchor="center", width=60); self.exam_list_tree.column("Kişi", anchor="center", width=40); self.exam_list_tree.column("Derslikler", anchor="w", width=120)
        self.exam_list_tree.heading("Kod", text="Kod"); self.exam_list_tree.heading("Ad", text="Ders Adı"); self.exam_list_tree.heading("Tarih", text="Tarih"); self.exam_list_tree.heading("Saat", text="Saat"); self.exam_list_tree.heading("Kişi", text="Kişi"); self.exam_list_tree.heading("Derslikler", text="Derslikler")
        self.exam_list_tree.grid(row=1, column=0, padx=10, pady=10, sticky="nsew")
        self.exam_list_tree.bind("<<TreeviewSelect>>", self.on_exam_selected_for_seating)
        refresh_exams_button = ctk.CTkButton(left_frame, text="Sınav Listesini Yenile", command=self.refresh_exam_list_for_seating)
        refresh_exams_button.grid(row=2, column=0, padx=10, pady=10, sticky="ew")

        self.right_seating_frame = ctk.CTkFrame(self.seating_plan_content_frame)
        self.right_seating_frame.grid(row=0, column=1, padx=(10, 20), pady=20, sticky="nsew")
        right_title = ctk.CTkLabel(self.right_seating_frame, text="Oturma Planı Detayları", font=ctk.CTkFont(size=16, weight="bold"))
        right_title.pack(padx=10, pady=10)

    def setup_user_management_tab(self):
        tab = self.user_management_tab
        tab.grid_columnconfigure(0, weight=1)
        container = ctk.CTkFrame(tab)
        container.pack(padx=20, pady=20, fill="x", anchor="n")
        title = ctk.CTkLabel(container, text="Yeni Koordinatör Ekle", font=ctk.CTkFont(size=16, weight="bold"))
        title.pack(anchor="w", padx=10, pady=10)
        self.new_user_email_entry = ctk.CTkEntry(container, placeholder_text="Yeni Kullanıcı E-posta")
        self.new_user_email_entry.pack(fill="x", padx=10, pady=5)
        self.new_user_password_entry = ctk.CTkEntry(container, placeholder_text="Yeni Kullanıcı Şifre", show="*")
        self.new_user_password_entry.pack(fill="x", padx=10, pady=5)
        departments_dict = self.db.get_all_departments()
        self.department_names = list(departments_dict.keys())
        self.department_map = departments_dict
        add_button_state = "disabled" if not self.department_names else "normal"
        if not self.department_names:
            dept_error_label = ctk.CTkLabel(container, text="HATA: Veritabanında bölüm bulunamadı!", text_color="red")
            dept_error_label.pack(fill="x", padx=10, pady=5)
        self.selected_department_var = ctk.StringVar(value=self.department_names[0] if self.department_names else "")
        self.department_optionmenu = ctk.CTkOptionMenu(container, variable=self.selected_department_var, values=self.department_names, state=add_button_state) # Butonla aynı state
        self.department_optionmenu.pack(fill="x", padx=10, pady=5)
        add_user_button = ctk.CTkButton(container, text="Koordinatörü Ekle", command=self.add_new_user_event, state=add_button_state)
        add_user_button.pack(fill="x", padx=10, pady=10)
        self.user_add_status_label = ctk.CTkLabel(container, text="", font=ctk.CTkFont(size=12))
        self.user_add_status_label.pack(fill="x", padx=10, pady=5)



    def _check_initial_states(self):
        department_id = self._get_dept_id()

        if department_id:
            self.has_classrooms = self.db.has_classrooms(department_id)
            self.has_data = self.db.has_courses_and_students(department_id)
            self.has_schedule = self.db.has_any_schedule(department_id)
        else:
            self.has_classrooms = False
            self.has_data = False
            self.has_schedule = False

    def _update_tab_states(self):
        
        self._check_initial_states() 
        
        if hasattr(self, 'courses_content_frame') and hasattr(self, 'courses_warning_frame'):
            if self.has_classrooms:
                self.courses_content_frame.grid(row=0, column=0, sticky="nsew")
                self.courses_warning_frame.grid_remove()
            else:
                self.courses_warning_frame.grid(row=0, column=0, sticky="nsew")
                self.courses_content_frame.grid_remove()

        if hasattr(self, 'students_content_frame') and hasattr(self, 'students_warning_frame'):
            if self.has_classrooms:
                self.students_content_frame.grid(row=0, column=0, sticky="nsew")
                self.students_warning_frame.grid_remove()
            else:
                self.students_warning_frame.grid(row=0, column=0, sticky="nsew")
                self.students_content_frame.grid_remove()

        if hasattr(self, 'student_list_content_frame') and hasattr(self, 'student_list_warning_frame'):
            if self.has_data:
                self.student_list_content_frame.grid(row=0, column=0, sticky="nsew")
                self.student_list_warning_frame.grid_remove()
            else:
                self.student_list_warning_frame.grid(row=0, column=0, sticky="nsew")
                self.student_list_content_frame.grid_remove()

        if hasattr(self, 'course_list_content_frame') and hasattr(self, 'course_list_warning_frame'):
            if self.has_data:
                self.course_list_content_frame.grid(row=0, column=0, sticky="nsew")
                self.course_list_warning_frame.grid_remove()
                if hasattr(self, 'course_tree'):
                    for item in self.course_tree.get_children(): self.course_tree.delete(item)
                    department_id = self._get_dept_id()
                    if department_id:
                       courses = self.db.get_all_courses_by_department(department_id)
                       for course in courses: self.course_tree.insert("", "end", iid=course['CourseID'], values=(course['CourseCode'], course['CourseName']))
            else:
                self.course_list_warning_frame.grid(row=0, column=0, sticky="nsew")
                self.course_list_content_frame.grid_remove()

        if hasattr(self, 'scheduler_content_frame') and hasattr(self, 'scheduler_warning_frame'):
             if self.has_data: 
                 self.scheduler_content_frame.grid(row=0, column=0, sticky="nsew")
                 self.scheduler_warning_frame.grid_remove()
                 self._refresh_scheduler_course_list() 
             else:
                 self.scheduler_warning_frame.grid(row=0, column=0, sticky="nsew")
                 self.scheduler_content_frame.grid_remove()

        if hasattr(self, 'schedule_view_content_frame') and hasattr(self, 'schedule_view_warning_frame'):
            if self.has_schedule:
                self.schedule_view_content_frame.grid(row=0, column=0, sticky="nsew")
                self.schedule_view_warning_frame.grid_remove()
                self.refresh_schedule_view() 
            else:
                self.schedule_view_warning_frame.grid(row=0, column=0, sticky="nsew")
                self.schedule_view_content_frame.grid_remove()

        if hasattr(self, 'seating_plan_content_frame') and hasattr(self, 'seating_plan_warning_frame'):
            if self.has_schedule:
                self.seating_plan_content_frame.grid(row=0, column=0, sticky="nsew")
                self.seating_plan_warning_frame.grid_remove()
                self.refresh_exam_list_for_seating() 
            else:
                self.seating_plan_warning_frame.grid(row=0, column=0, sticky="nsew")
                self.seating_plan_content_frame.grid_remove()

    def refresh_classroom_list(self, search_query=None):
        
        for widget in self.classroom_list_frame.winfo_children():
            widget.destroy()

        department_id = self._get_dept_id()
        if not department_id:
            return

        if search_query:
            classrooms = self.db.search_classrooms_by_code(search_query, department_id)
        else:
            classrooms = self.db.get_classrooms_by_department(department_id)
        
        if not classrooms:
            text = "Arama sonucu bulunamadı." if search_query else "Bu bölüme ait derslik bulunmuyor."
            no_class_label = ctk.CTkLabel(self.classroom_list_frame, text=text)
            no_class_label.pack(pady=20)
            return

        for classroom in classrooms:
            card = ctk.CTkFrame(self.classroom_list_frame, border_width=1, border_color="gray25")
            card.pack(fill="x", padx=10, pady=5)
            card.grid_columnconfigure(0, weight=1)
            card.grid_columnconfigure(1, weight=0) 
            
            info_frame = ctk.CTkFrame(card, fg_color="transparent")
            info_frame.grid(row=0, column=0, padx=10, pady=5, sticky="w")
            
            name_label = ctk.CTkLabel(info_frame, text=f"{classroom['ClassroomCode']} - {classroom['ClassroomName']}", font=ctk.CTkFont(weight="bold"))
            name_label.pack(anchor="w")
            
            details_text = f"Kapasite: {classroom['Capacity']} | Düzen: {classroom['Rows']}x{classroom['Cols']} | Oturma: {classroom['SeatType']}"
            details_label = ctk.CTkLabel(info_frame, text=details_text)
            details_label.pack(anchor="w")

            button_frame = ctk.CTkFrame(card, fg_color="transparent")
            button_frame.grid(row=0, column=1, padx=10, pady=5, sticky="e")

            edit_button = ctk.CTkButton(
                button_frame, 
                text="Düzenle", 
                width=70,
                command=lambda c_id=classroom['ClassroomID']: self.edit_classroom_event(c_id)
            )
            edit_button.pack(side="left", padx=(0, 5))

            visualize_button = ctk.CTkButton(
                button_frame, 
                text="Düzeni Gör", 
                width=100,
                command=lambda c=classroom: self.visualize_layout(c)
            )
            visualize_button.pack(side="left", padx=(0, 5))

            delete_button = ctk.CTkButton(
                button_frame, 
                text="Sil", 
                fg_color="#D32F2F", hover_color="#B71C1C", 
                width=50,
                command=lambda c_id=classroom['ClassroomID']: self.delete_classroom_event(c_id)
            )
            delete_button.pack(side="left")

    def add_new_classroom(self):
        
        code = self.classroom_code_entry.get()
        name = self.classroom_name_entry.get()
        capacity = self.capacity_entry.get()
        rows = self.rows_entry.get()
        cols = self.cols_entry.get()
        seat_type = self.seat_type_entry.get()

        if not all([code, name, capacity, rows, cols, seat_type]):
            self.status_label.configure(text="Tüm alanlar doldurulmalıdır.", text_color="red") 
            return

        try:
            int(capacity)
            int(rows)
            int(cols)
        except ValueError:
            self.status_label.configure(text="Kapasite ve sıra sayıları sayı olmalıdır.", text_color="red")
            return

        department_id = self._get_dept_id()
        if not department_id:
            self.status_label.configure(text="Hata: Lütfen önce üst menüden aktif bölümü seçin.", text_color="orange")
            return

        result_id = self.db.add_classroom(code, name, int(capacity), int(rows), int(cols), seat_type, department_id)

        if result_id:
            self.status_label.configure(text=f"Derslik '{name}' başarıyla eklendi.", text_color="green") 

            self.refresh_classroom_list()

            self.reset_classroom_form() 

            self._update_tab_states() 

        else:
            self.status_label.configure(text="Derslik eklenirken bir hata oluştu.", text_color="red")

    def delete_classroom_event(self, classroom_id):
        
        answer = messagebox.askyesno(
            "Silme Onayı", 
            "Bu dersliği kalıcı olarak silmek istediğinizden emin misiniz?"
        )
        
        if answer:
            if self.db.delete_classroom(classroom_id):
                self.status_label.configure(text="Derslik başarıyla silindi.", text_color="green")
                self.refresh_classroom_list() 
            else:
                self.status_label.configure(text="Silme sırasında bir hata oluştu.", text_color="red")

    def visualize_layout(self, classroom):
        try:
            name = classroom.get('ClassroomName', 'Bilinmeyen Derslik')
            rows = classroom.get('Rows')
            cols = classroom.get('Cols')
            seat_type = classroom.get('SeatType', '?')

            if rows is None or cols is None:
                 raise ValueError("Satır veya Sütun bilgisi eksik.")
            
            int(rows)
            int(cols)

            LayoutVisualizer(
                master=self,
                classroom_name=name,
                rows=rows,
                cols=cols,
                seat_type=seat_type,
                assignments={} 
            )
        except (KeyError, ValueError, TypeError) as e:
             messagebox.showerror("Veri Hatası", f"Derslik bilgileri geçersiz veya eksik.\nLütfen dersliği düzenleyerek kontrol edin.\n\nHata Detayı: {e}")
        except Exception as e:
             messagebox.showerror("Hata", f"Görselleştirme penceresi açılırken beklenmedik bir hata oluştu: {e}")

    def search_event(self):
        """Derslik arama butonuna basıldığında listeyi filtreler."""
        search_term = self.search_entry.get()
        self.refresh_classroom_list(search_query=search_term)


    def reset_classroom_form(self):
        """Derslik ekleme/düzenleme formunu başlangıç durumuna getirir (Grid kullanır)."""
        self.classroom_code_entry.delete(0, 'end')
        self.classroom_name_entry.delete(0, 'end')
        self.capacity_entry.delete(0, 'end')
        self.rows_entry.delete(0, 'end')
        self.cols_entry.delete(0, 'end')
        self.seat_type_entry.delete(0, 'end')

        self.add_button.configure(text="Dersliği Ekle", command=self.add_new_classroom)
        self.add_button.grid(row=13, column=0, padx=20, pady=(15, 5), sticky="ew") 

        if hasattr(self, 'cancel_edit_button'):
             self.cancel_edit_button.grid_remove() 
             
        self.editing_classroom_id = None
        self.status_label.configure(text="") 

    def edit_classroom_event(self, classroom_id):
        classroom = self.db.get_classroom_by_id(classroom_id)
        if not classroom:
            messagebox.showerror("Hata", "Düzenlenecek derslik bilgileri bulunamadı.")
            return

        self.classroom_code_entry.delete(0, 'end'); self.classroom_code_entry.insert(0, classroom['ClassroomCode'])
        self.classroom_name_entry.delete(0, 'end'); self.classroom_name_entry.insert(0, classroom['ClassroomName'])
        self.capacity_entry.delete(0, 'end'); self.capacity_entry.insert(0, str(classroom['Capacity']))
        self.rows_entry.delete(0, 'end'); self.rows_entry.insert(0, str(classroom['Rows']))
        self.cols_entry.delete(0, 'end'); self.cols_entry.insert(0, str(classroom['Cols']))
        self.seat_type_entry.delete(0, 'end'); self.seat_type_entry.insert(0, classroom['SeatType'])

        self.add_button.configure(text="Değişiklikleri Kaydet", command=self.save_classroom_changes)

        if not hasattr(self, 'cancel_edit_button'):
             self.cancel_edit_button = ctk.CTkButton(self.add_button.master, text="İptal", command=self.reset_classroom_form, fg_color="gray50", hover_color="gray40")

        self.cancel_edit_button.grid(row=14, column=0, padx=20, pady=(0, 5), sticky="ew") 

        self.editing_classroom_id = classroom_id

        self.status_label.configure(text="Derslik bilgileri düzenleniyor...", text_color=self._apply_appearance_mode(ctk.ThemeManager.theme["CTkLabel"]["text_color"]))

        self.status_label.grid(row=15, column=0, padx=20, pady=(5, 10), sticky="ew") 
        
    def save_classroom_changes(self):
        if self.editing_classroom_id is None: return
        code = self.classroom_code_entry.get(); name = self.classroom_name_entry.get(); capacity = self.capacity_entry.get(); rows = self.rows_entry.get(); cols = self.cols_entry.get(); seat_type = self.seat_type_entry.get()
        if not all([code, name, capacity, rows, cols, seat_type]): self.status_label.configure(text="Tüm alanlar doldurulmalıdır.", text_color="red"); return
        try: int(capacity); int(rows); int(cols)
        except ValueError: self.status_label.configure(text="Kapasite/Sıra/Sütun sayı olmalıdır.", text_color="red"); return
        if self.db.update_classroom(self.editing_classroom_id, code, name, int(capacity), int(rows), int(cols), seat_type):
            self.status_label.configure(text=f"Derslik '{name}' güncellendi.", text_color="green")
            self.refresh_classroom_list()
            self.reset_classroom_form() 
            
        else: self.status_label.configure(text="Derslik güncellenirken hata.", text_color="red")

    def select_course_file(self):
        """Excel dosyası seçmek için bir dosya diyaloğu açar."""
        file_path = filedialog.askopenfilename(title="Ders Listesi Excel Dosyasını Seçin", filetypes=[("Excel dosyaları", "*.xlsx"), ("Tüm dosyalar", "*.*")])
        if file_path: self.selected_course_file = file_path; self.course_file_label.configure(text=os.path.basename(file_path), font=ctk.CTkFont(slant="roman")); self.course_status_label.configure(text="")

    def upload_courses(self):
        """Seçilen Excel dosyasını işler ve veritabanına kaydeder."""
        if not self.selected_course_file:
            self.course_status_label.configure(text="Lütfen önce bir Excel dosyası seçin.", text_color="red")
            return
            
        department_id = self._get_dept_id()
        if not department_id:
            self.course_status_label.configure(text="Hata: Lütfen önce üst menüden aktif bölümü seçin.", text_color="orange")
            return

        try:
            df = pd.read_excel(self.selected_course_file)
            
            required_columns = ['DERS_KODU', 'DERS_ADI', 'DERSİ_VEREN_HOCA', 'SINIF', 'DERS_TURU']
            if not all(col in df.columns for col in required_columns):
                missing_cols = [col for col in required_columns if col not in df.columns]
                self.course_status_label.configure(text=f"Hata: Excel'de eksik sütun(lar): {', '.join(missing_cols)}", text_color="red")
                return
                
            courses_to_add = []
            parsing_errors = []
            for index, row in df.iterrows():
                try:
                    course_data = (
                        str(row['DERS_KODU']).strip(), 
                        str(row['DERS_ADI']).strip(),
                        str(row['DERSİ_VEREN_HOCA']).strip(),
                        int(row['SINIF']), 
                        str(row['DERS_TURU']).strip(), 
                        department_id  
                    )
                    courses_to_add.append(course_data)
                except ValueError:
                    parsing_errors.append(f"Satır {index + 2}: 'SINIF' sütunu sayı olmalıdır ('{row['SINIF']}' bulundu).")
                except KeyError as e:
                     parsing_errors.append(f"Satır {index + 2}: Beklenmedik sütun hatası ({e}).")
            
            if parsing_errors:
                 error_msg = "\n".join(parsing_errors[:5]) 
                 self.course_status_label.configure(text=f"Excel okuma hataları:\n{error_msg}", text_color="red")
                 return 

            if self.db.add_courses_from_excel(courses_to_add):
                self.course_status_label.configure(text=f"Başarılı: {len(courses_to_add)} ders veritabanına eklendi.", text_color="green")
                self.selected_course_file = None 
                self.course_file_label.configure(text="Henüz dosya seçilmedi.", font=ctk.CTkFont(slant="italic"))
                
                self._update_tab_states() 

            else:
                self.course_status_label.configure(text="Hata: Veritabanına ekleme sırasında bir sorun oluştu (Konsolu kontrol edin).", text_color="red")

        except FileNotFoundError:
            self.course_status_label.configure(text="Hata: Dosya bulunamadı.", text_color="red")
        except pd.errors.ParserError:
            self.course_status_label.configure(text="Hata: Excel dosyası okunamadı. Formatı veya dosya türünü kontrol edin.", text_color="red")
        except Exception as e:
            self.course_status_label.configure(text=f"Beklenmedik bir hata oluştu: {e}", text_color="red")


    def select_student_file(self):
        file_path = filedialog.askopenfilename(title="Öğrenci Listesi Excel Dosyasını Seçin", filetypes=[("Excel dosyaları", "*.xlsx"), ("Tüm dosyalar", "*.*")])
        if file_path: self.selected_student_file = file_path; self.student_file_label.configure(text=os.path.basename(file_path), font=ctk.CTkFont(slant="roman")); self.student_status_label.configure(text="")

    def upload_students(self):
        if not self.selected_student_file:
            self.student_status_label.configure(text="Lütfen önce bir Excel dosyası seçin.", text_color="red")
            return
            
        department_id = self._get_dept_id()
        if not department_id:
            self.student_status_label.configure(text="Hata: Lütfen önce üst menüden aktif bölümü seçin.", text_color="orange")
            return

        try:
            df = pd.read_excel(self.selected_student_file)
            
            
            required_columns = ['Öğrenci No', 'Ad Soyad', 'Sınıf', 'Ders'] 
            if not all(col in df.columns for col in required_columns):
                missing_cols = [col for col in required_columns if col not in df.columns]
                self.student_status_label.configure(text=f"Hata: Excel'de eksik sütun(lar): {', '.join(missing_cols)}", text_color="red")
                return

            success_count = 0
            failed_rows = []
            
            for index, row in df.iterrows():
                try:
                    class_level_cleaned_str = str(row['Sınıf']).split('.')[0].split(' ')[0].strip()
                    class_level_int = int(class_level_cleaned_str)
                    
                    student_no_str = str(row['Öğrenci No']).strip()
                    student_name_str = str(row['Ad Soyad']).strip()
                    course_code_str = str(row['Ders']).strip()

                    if not student_no_str or not student_name_str or not course_code_str:
                         failed_rows.append((index + 2, "Boş Öğrenci No, Ad Soyad veya Ders Kodu."))
                         continue 

                    success, message = self.db.process_student_enrollment(
                        student_no=student_no_str,
                        student_name=student_name_str,
                        class_level=class_level_int,
                        course_code=course_code_str,
                        department_id=department_id
                    )
                    
                    if success:
                        success_count += 1
                    else:
                        failed_rows.append((index + 2, message)) 
                
                except ValueError:
                     failed_rows.append((index + 2, f"Geçersiz Sınıf formatı: '{row['Sınıf']}' sayıya çevrilemedi."))
                except KeyError as e:
                     failed_rows.append((index + 2, f"Beklenmedik sütun hatası: {e}"))
                except Exception as row_e: 
                     failed_rows.append((index + 2, f"İşlenemeyen satır: {row_e}"))

            if success_count > 0 and not failed_rows: 
                 self.db.commit_changes()
                 self.student_status_label.configure(text=f"Başarılı: {success_count} öğrenci kaydı işlendi.", text_color="green")
                 self._update_tab_states() 
            elif success_count > 0 and failed_rows: 
                 
                 self.db.commit_changes() 
                 error_msgs = "; ".join([f"Satır {r}: {msg}" for r, msg in failed_rows[:3]]) 
                 self.student_status_label.configure(text=f"Kısmi Başarı: {success_count} kayıt işlendi. {len(failed_rows)} hata. Örn: {error_msgs}", text_color="orange")
                 self._update_tab_states() 
            elif not success_count and failed_rows:
                 self.db.rollback_changes() 
                 error_msgs = "; ".join([f"Satır {r}: {msg}" for r, msg in failed_rows[:3]])
                 self.student_status_label.configure(text=f"Başarısız: Hiçbir kayıt işlenemedi. {len(failed_rows)} hata. Örn: {error_msgs}", text_color="red")
            else: 
                 self.student_status_label.configure(text="Excel dosyasında işlenecek veri bulunamadı.", text_color="orange")

            self.selected_student_file = None
            self.student_file_label.configure(text="Henüz dosya seçilmedi.", font=ctk.CTkFont(slant="italic"))

        except FileNotFoundError:
             self.student_status_label.configure(text="Hata: Dosya bulunamadı.", text_color="red")
        except pd.errors.ParserError:
             self.student_status_label.configure(text="Hata: Excel dosyası okunamadı. Formatı veya dosya türünü kontrol edin.", text_color="red")
        except Exception as e:
            
            self.db.rollback_changes() 
            self.student_status_label.configure(text=f"Kritik bir hata oluştu: {e}", text_color="red")

    def search_student_event(self):
        student_no = self.student_search_entry.get().strip() 
        if not student_no:
            messagebox.showwarning("Eksik Bilgi", "Lütfen bir öğrenci numarası girin.")
            return

        department_id = self._get_dept_id()
        if not department_id:
            messagebox.showerror("Hata", "Arama yapmak için önce üst menüden aktif bölümü seçin.")
            return

        for widget in self.student_result_frame.winfo_children():
            widget.destroy()

        student_data = self.db.get_student_details_by_no(student_no, department_id)

        if student_data:
            name_label = ctk.CTkLabel(self.student_result_frame,
                                      text=f"{student_data['StudentName']} ({student_no}) - Sınıf: {student_data['ClassLevel']}",
                                      font=ctk.CTkFont(size=16, weight="bold"))
            name_label.pack(anchor="w", padx=20, pady=(20, 10))

            courses_label = ctk.CTkLabel(self.student_result_frame, text="Aldığı Dersler:",
                                         font=ctk.CTkFont(size=14, weight="bold"))
            courses_label.pack(anchor="w", padx=20, pady=5)

            if not student_data['courses']:
                no_course_label = ctk.CTkLabel(self.student_result_frame, text=" - Bu öğrenciye kayıtlı ders bulunamadı.")
                no_course_label.pack(anchor="w", padx=40, pady=5)
            else:
                course_list_scroll_frame = ctk.CTkScrollableFrame(self.student_result_frame, fg_color="transparent")
                course_list_scroll_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

                for course in student_data['courses']:
                    course_text = f"- {course['CourseCode']} {course['CourseName']}"
                    course_label = ctk.CTkLabel(course_list_scroll_frame,
                                                text=course_text,
                                                anchor="w")
                    course_label.pack(anchor="w", padx=20, pady=2) 
        else:
            not_found_label = ctk.CTkLabel(self.student_result_frame, text=f"'{student_no}' numaralı öğrenci bu bölümde bulunamadı.",
                                           font=ctk.CTkFont(size=14))
            not_found_label.pack(expand=True, padx=20, pady=20)

    def on_course_selected(self, event):
        
        for item in self.student_tree.get_children():
            self.student_tree.delete(item)
            
        selected_item_iid = self.course_tree.focus()
        if not selected_item_iid:
            self.right_label.configure(text="Dersi Alan Öğrenciler (Bir ders seçin)")
            return
            
        course_id = int(selected_item_iid)
        course_name = self.course_tree.item(selected_item_iid, "values")[1]

        self.right_label.configure(text=f"'{course_name}' Dersi Öğrencileri")
        
        students = self.db.get_students_by_course_id(course_id)
        if students:
            for student in students:
                self.student_tree.insert("", "end", values=(student['StudentNo'], student['StudentName']))
        else:
            self.student_tree.insert("", "end", values=("---", "Bu derse kayıtlı öğrenci yok ---"))


    def generate_schedule_event(self):
        
        self.schedule_log_textbox.delete("1.0", "end") 
        self.schedule_log_textbox.tag_config("error", foreground="red")
        self.schedule_log_textbox.tag_config("success", foreground="green")
        self.schedule_log_textbox.tag_config("warning", foreground="orange") 

        try:
            constraints = {} 
            
            constraints['selected_course_ids'] = []
            for course_id, var in self.course_checkbox_vars.items():
                if var.get() == "on":
                    constraints['selected_course_ids'].append(course_id)
            
            if not constraints['selected_course_ids']:
                self.log_message("HATA: En az bir ders seçmelisiniz!", "error")
                return

            start_date_str = self.start_date_entry.get()
            end_date_str = self.end_date_entry.get()
            constraints['start_date'] = datetime.datetime.strptime(start_date_str, "%d.%m.%Y").date()
            constraints['end_date'] = datetime.datetime.strptime(end_date_str, "%d.%m.%Y").date()
            
            if constraints['start_date'] > constraints['end_date']:
                self.log_message("HATA: Başlangıç tarihi, bitiş tarihinden sonra olamaz!", "error")
                return

            constraints['excluded_days'] = []
            if self.saturday_var.get() == "on": constraints['excluded_days'].append(5)
            if self.sunday_var.get() == "on": constraints['excluded_days'].append(6)

            constraints['exam_type'] = self.exam_type_var.get()
            
            constraints['default_duration'] = int(self.duration_entry.get())
            constraints['break_time'] = int(self.break_entry.get())
            if constraints['default_duration'] <= 0 or constraints['break_time'] < 0:
                 raise ValueError("Süreler pozitif olmalıdır.")
            
            constraints['no_overlap'] = self.no_overlap_var.get() == "on"

            constraints['exception_durations'] = self.exception_durations 
            
            constraints['department_id'] = self._get_dept_id()
            if not constraints['department_id']:
                self.log_message("HATA: Bölüm seçili değil. Lütfen üst menüden aktif bölümü seçin.", "error")
                return

        except ValueError as e:
            self.log_message(f"HATA: Kısıt girişlerini kontrol edin! Süreler pozitif sayı, tarih 'GG.AA.YYYY' formatında olmalı. ({e})", "error")
            return
        except Exception as e:
            self.log_message(f"HATA: Kısıtlar okunurken beklenmedik bir hata oluştu: {e}", "error")
            return
            
        try:
            self.log_message("Tüm kısıtlar başarıyla okundu. Planlama algoritması başlatılıyor...")
            

            planner_instance = Planner(
                db=self.db, 
                constraints=constraints, 
                log_callback=self.log_message 
            )
            
            success = planner_instance.run()
            
            if success:
                self.log_message("\nPlanlama başarıyla tamamlandı ve veritabanına kaydedildi.", "success")

                self._update_tab_states() 
            else:
                self.log_message("\nPlanlama başarısız oldu veya tamamlanamadı. Logları kontrol edin.", "error")
                
        except Exception as e:
            import traceback
            traceback.print_exc() 
            self.log_message(f"\nKRİTİK ALGORİTMA HATASI: {e}", "error")

    def log_message(self, message, tag=None):
        if tag:
            self.schedule_log_textbox.insert("end", message + "\n", tag)
        else:
            self.schedule_log_textbox.insert("end", message + "\n")
        self.schedule_log_textbox.see("end")

    def refresh_schedule_view(self):
        for item in self.schedule_tree.get_children():
            self.schedule_tree.delete(item)
            
        department_id = self._get_dept_id()
        if not department_id:
            self.schedule_tree.insert("", "end", values=("---", "Önce üst menüden aktif bölümü seçin.", "", "", ""))
            return
             
        exam_type = self.exam_type_var.get() if hasattr(self, 'exam_type_var') else "Vize" 
        
        schedule_data = self.db.get_full_schedule(department_id, exam_type)
        
        if not schedule_data:
            self.schedule_tree.insert("", "end", values=("---", f"{exam_type} için oluşturulmuş program bulunamadı.", "", "", ""))
            return
            
        current_date = ""
        for row in schedule_data:
            display_date = ""
            row_tags = () 
            if row['ExamDate'] != current_date:
                display_date = row['ExamDate']
                current_date = row['ExamDate']
                row_tags = ('date_group',) 

            self.schedule_tree.insert("", "end", values=(
                display_date, 
                row['StartTime'],
                row['CourseName'],
                row['Instructor'],
                row['Classrooms'] if row['Classrooms'] else "Derslik Atanmadı" 
            ), tags=row_tags)
        
        self.schedule_tree.tag_configure('date_group', font=('Arial', 10, 'bold'), background='gray20')

    def export_schedule_to_excel(self):
        department_id = self._get_dept_id()
        if not department_id:
            messagebox.showerror("Hata", "Önce üst menüden aktif bölümü seçin.")
            return
            
        exam_type = self.exam_type_var.get() if hasattr(self, 'exam_type_var') else "Vize"
        
        schedule_data = self.db.get_full_schedule(department_id, exam_type)
        
        if not schedule_data:
            messagebox.showwarning("Dışa Aktarma Hatası", "Dışa aktarılacak program verisi bulunamadı.")
            return

        df = pd.DataFrame(schedule_data)
        
        df = df.rename(columns={
            'ExamDate': 'Tarih',
            'StartTime': 'Sınav Saati',
            'CourseName': 'Ders Adı',
            'Instructor': 'Öğretim Elemanı',
            'Classrooms': 'Derslikler'
        })

        file_path = filedialog.asksaveasfilename(
            defaultextension=".xlsx",
            filetypes=[("Excel dosyası", "*.xlsx")],
            title="Sınav Programını Kaydet",
            initialfile=f"{exam_type}_Sınav_Programı.xlsx" 
        )
        
        if not file_path:
            return 

        try:
            df.to_excel(file_path, index=False)
            messagebox.showinfo("Başarılı", f"Program başarıyla '{file_path}' dosyasına kaydedildi.")
        except Exception as e:
            messagebox.showerror("Dışa Aktarma Hatası", f"Dosya kaydedilirken bir hata oluştu:\n{e}")


    def refresh_exam_list_for_seating(self):
        for item in self.exam_list_tree.get_children():
            self.exam_list_tree.delete(item)
            
        department_id = self._get_dept_id()
        exam_type = self.exam_type_var.get() if hasattr(self, 'exam_type_var') else "Vize"

        if not department_id:
            self.exam_list_tree.insert("", "end", values=("---", "Önce üst menüden aktif bölümü seçin.", "", "", "", ""))
            return
             
        scheduled_exams = self.db.get_scheduled_exams(department_id, exam_type)
        
        if not scheduled_exams:
            self.exam_list_tree.insert("", "end", values=("---", "Planlanmış sınav bulunamadı", "", "", "", ""))
        else:
            for exam in scheduled_exams:
                self.exam_list_tree.insert("", "end", iid=exam['ExamID'], values=(
                    exam['CourseCode'],
                    exam['CourseName'],
                    exam['ExamDate'],
                    exam['StartTime'],
                    exam['StudentCount'],
                    exam['AssignedClassrooms'] if exam['AssignedClassrooms'] else "Yok"
                ))

    def on_exam_selected_for_seating(self, event):

        
        if not hasattr(self, 'right_seating_frame') or not self.right_seating_frame.winfo_exists():
            print("HATA: right_seating_frame bulunamadı veya yok edildi.")
            return
        for widget in self.right_seating_frame.winfo_children():
            widget.destroy() 

        right_title = ctk.CTkLabel(self.right_seating_frame, text="Oturma Planı Detayları", font=ctk.CTkFont(size=16, weight="bold"))
        right_title.pack(padx=10, pady=10)

        try:
             if not hasattr(self, 'exam_list_tree') or not self.exam_list_tree.winfo_exists():
                  print("HATA: exam_list_tree bulunamadı.")
                  return
             selected_items = self.exam_list_tree.selection() 
             if not selected_items: 
                  if hasattr(self, 'seating_details_label'): 
                       self.seating_details_label.pack(expand=True, padx=20, pady=20) 
                  else: 
                       self.seating_details_label = ctk.CTkLabel(self.right_seating_frame, text="Oturma planını görmek için soldaki listeden bir sınav seçin.", justify="center")
                       self.seating_details_label.pack(expand=True, padx=20, pady=20)
                  return
             selected_item_iid = selected_items[0] 
             exam_id = int(selected_item_iid)
             exam_info = self.exam_list_tree.item(selected_item_iid, "values")
             if not exam_info or len(exam_info) < 4: 
                  print(f"HATA: Seçili sınav bilgileri alınamadı veya eksik: {exam_info}")
                  error_label = ctk.CTkLabel(self.right_seating_frame, text="HATA: Seçili sınav bilgileri alınamadı.", text_color="red"); error_label.pack(expand=True, padx=20, pady=20)
                  return
             exam_course_code = exam_info[0]; exam_course_name = exam_info[1]; exam_date = exam_info[2]; exam_time = exam_info[3]
        except Exception as e:
            print(f"Sınav seçimi sırasında hata: {e}")
            error_label = ctk.CTkLabel(self.right_seating_frame, text=f"HATA: Sınav seçimi işlenirken sorun oluştu: {e}", text_color="red"); error_label.pack(expand=True, padx=20, pady=20)
            return


        classrooms = self.db.get_classroom_details_by_exam_id(exam_id)
        if not classrooms:
            error_label = ctk.CTkLabel(self.right_seating_frame, text="HATA: Bu sınav için atanmış derslik bulunamadı.", text_color="red")
            error_label.pack(expand=True, padx=20, pady=20)
            return

        # Önce DB'de kayıtlı plan var mı kontrol et
        existing_plan = self.db.get_seating_arrangement(exam_id)
        seating_plan = []
        student_assignments = {}

        if existing_plan:
            self.log_message(f"Kayıtlı oturma planı yükleniyor: {exam_course_code} - {exam_date} {exam_time}")
            for entry in existing_plan:
                room_name = entry['ClassroomName']
                r = entry['SeatRow']
                c = entry['SeatCol']
                student_info = {'StudentID': entry['StudentID'], 'StudentNo': entry['StudentNo'], 'StudentName': entry['StudentName']}
                seating_plan.append({'no': entry['StudentNo'], 'name': entry['StudentName'], 'room': room_name, 'row': r, 'col': c})
                student_assignments[(room_name, r, c)] = student_info
        else:
            self.log_message(f"Oturma planı oluşturuluyor: {exam_course_code} - {exam_date} {exam_time}")
            students = self.db.get_students_for_exam(exam_id)
            total_capacity = sum(room.get('Capacity', 0) for room in classrooms)

            if students and len(students) > total_capacity:
                warning_label = ctk.CTkLabel(self.right_seating_frame,
                                             text=f"UYARI: Öğrenci sayısı ({len(students)}) derslik kapasitesini ({total_capacity}) aşıyor!",
                                             text_color="orange")
                warning_label.pack(padx=10, pady=5)

            db_arrangements = []
            student_index = 0
            for room in classrooms:
                try:
                    room_name = room['ClassroomName']
                    room_id = room['ClassroomID']
                    rows = int(room['Rows'])
                    cols = int(room['Cols'])
                    capacity = int(room['Capacity'])
                    if rows <= 0 or cols <= 0:
                        raise ValueError("Geçersiz boyut")
                except (KeyError, ValueError, TypeError) as e:
                    error_label = ctk.CTkLabel(self.right_seating_frame,
                                               text=f"HATA: '{room.get('ClassroomName', 'Bilinmeyen')}' dersliğinin bilgileri geçersiz.",
                                               text_color="red")
                    error_label.pack(padx=10, pady=5)
                    continue

                placed_in_room = 0
                for r in range(1, rows + 1):
                    for c in range(1, cols + 1):
                        if students and student_index < len(students) and placed_in_room < capacity:
                            student = students[student_index]
                            seating_plan.append({'no': student.get('StudentNo', 'YOK'), 'name': student.get('StudentName', 'YOK'), 'room': room_name, 'row': r, 'col': c})
                            student_assignments[(room_name, r, c)] = student
                            db_arrangements.append({'StudentID': student['StudentID'], 'ClassroomID': room_id, 'SeatRow': r, 'SeatCol': c})
                            student_index += 1
                            placed_in_room += 1
                        else:
                            break
                    if not (students and student_index < len(students) and placed_in_room < capacity):
                        break

            if db_arrangements:
                if self.db.save_seating_arrangement(exam_id, db_arrangements):
                    self.log_message(f"Oturma planı ({len(db_arrangements)} öğrenci) veritabanına kaydedildi.", "success")
                else:
                    self.log_message("UYARI: Oturma planı veritabanına kaydedilemedi.", "warning")

        self.current_seating_plan = seating_plan
        self.current_exam_info = exam_info
        self.current_student_assignments = student_assignments

        
        visual_button_frame = ctk.CTkFrame(self.right_seating_frame, fg_color="transparent")
        visual_button_frame.pack(fill="x", padx=10, pady=5) 

        visualize_button = ctk.CTkButton(
            visual_button_frame,
            text="Seçili Sınavın Derslik Düzenini Görselleştir",
            
            command=lambda exam_id_for_vis=exam_id: self.show_layout_for_exam(exam_id_for_vis) 
        )
        visualize_button.pack(pady=5)
        
        list_frame = ctk.CTkFrame(self.right_seating_frame)
        list_frame.pack(expand=True, fill="both", padx=10, pady=(0, 5))

        list_title = ctk.CTkLabel(list_frame, text="Yerleştirilen Öğrenciler:", font=ctk.CTkFont(size=14, weight="bold"))
        list_title.pack(anchor="w", padx=10, pady=(5, 0))

        
        style = ttk.Style()
        try:
             style.theme_use("default")
             bg_color = self._apply_appearance_mode(ctk.ThemeManager.theme["CTkFrame"]["fg_color"])
             text_color = self._apply_appearance_mode(ctk.ThemeManager.theme["CTkLabel"]["text_color"])
             selected_color = self._apply_appearance_mode(ctk.ThemeManager.theme["CTkButton"]["fg_color"])
             style.configure("Seating.Treeview", background=bg_color, foreground=text_color, fieldbackground=bg_color, borderwidth=0, rowheight=25)
             style.map('Seating.Treeview', background=[('selected', selected_color)], foreground=[('selected', text_color)])
             style.configure("Seating.Treeview.Heading", background=bg_color, foreground=text_color, borderwidth=1, font=ctk.CTkFont(size=11, weight="bold")) # Boyut ayarı
             treeview_style = "Seating.Treeview"
        except Exception as e:
             print(f"Treeview stili ayarlanırken hata (varsayılan kullanılacak): {e}")
             treeview_style = "" 

        plan_tree = ttk.Treeview(list_frame, style=treeview_style, columns=("No", "AdSoyad", "Derslik", "Sıra", "Sütun"))
        plan_tree.column("#0", width=0, stretch=ctk.NO); plan_tree.column("No", anchor="w", width=100); plan_tree.column("AdSoyad", anchor="w", width=180); plan_tree.column("Derslik", anchor="w", width=80); plan_tree.column("Sıra", anchor="center", width=40); plan_tree.column("Sütun", anchor="center", width=40) # Genişlik ayarı
        plan_tree.heading("No", text="Öğrenci No"); plan_tree.heading("AdSoyad", text="Adı Soyadı"); plan_tree.heading("Derslik", text="Derslik"); plan_tree.heading("Sıra", text="Sıra"); plan_tree.heading("Sütun", text="Sütun")

        tree_scrollbar = ctk.CTkScrollbar(list_frame, command=plan_tree.yview)
        tree_scrollbar.pack(side='right', fill='y', padx=(0,10), pady=5) 
        plan_tree.configure(yscrollcommand=tree_scrollbar.set)
        plan_tree.pack(expand=True, fill="both", side='left', padx=(10,0), pady=5) 


        if not seating_plan:
             plan_tree.insert("", "end", values=("---", "Yerleştirilecek öğrenci yok", "", "", ""))
        else:
            for entry in seating_plan:
                plan_tree.insert("", "end", values=(entry['no'], entry['name'], entry['room'], entry['row'], entry['col']))

        pdf_button = ctk.CTkButton(self.right_seating_frame, text="Oturma Planını PDF Olarak İndir",
                                   command=self.generate_seating_pdf)
        pdf_button.pack(padx=10, pady=10, side="bottom", fill="x")

    def generate_seating_pdf(self):
        """Mevcut oturma planını PDF dosyası olarak kaydeder."""
        if not hasattr(self, 'current_seating_plan') or not self.current_seating_plan:
            messagebox.showwarning("PDF Oluşturma Hatası", "Önce bir sınav seçip oturma planını oluşturmalısınız.")
            return

        exam_info = self.current_exam_info
        seating_plan = self.current_seating_plan
        
        file_path = filedialog.asksaveasfilename(
            defaultextension=".pdf",
            filetypes=[("PDF dosyası", "*.pdf")],
            title="Oturma Planı PDF'ini Kaydet",
            initialfile=f"{exam_info[0]}_{exam_info[2].replace('.', '-')}_Oturma_Plani.pdf" 
        )
        
        if not file_path:
            return

        try:
            pdf = FPDF()
            pdf.add_page()
            pdf.add_font('DejaVu', '', 'DejaVuSansCondensed.ttf', uni=True) 
            pdf.set_font('DejaVu', '', 14)
            
            
            pdf.cell(0, 10, f"{exam_info[0]} - {exam_info[1]} Sınavı Oturma Planı", ln=True, align='C')
            pdf.cell(0, 10, f"Tarih: {exam_info[2]} Saat: {exam_info[3]}", ln=True, align='C')
            pdf.ln(10)

            pdf.set_font('DejaVu', '', 10)
            pdf.set_fill_color(200, 220, 255) 
            col_widths = [30, 70, 30, 15, 15] 
            headers = ["Öğrenci No", "Adı Soyadı", "Derslik", "Sıra", "Sütun"]
            for i, header in enumerate(headers):
                 pdf.cell(col_widths[i], 8, header, border=1, fill=True, align='C')
            pdf.ln()

            pdf.set_fill_color(255, 255, 255) 
            fill = False
            for entry in seating_plan:
                pdf.cell(col_widths[0], 6, str(entry['no']), border=1, fill=fill)
                pdf.cell(col_widths[1], 6, entry['name'], border=1, fill=fill)
                pdf.cell(col_widths[2], 6, entry['room'], border=1, fill=fill)
                pdf.cell(col_widths[3], 6, str(entry['row']), border=1, fill=fill, align='C')
                pdf.cell(col_widths[4], 6, str(entry['col']), border=1, fill=fill, align='C')
                pdf.ln()
                fill = not fill

            pdf.output(file_path)
            messagebox.showinfo("Başarılı", f"Oturma planı başarıyla '{file_path}' dosyasına kaydedildi.")

        except Exception as e:
            messagebox.showerror("PDF Oluşturma Hatası", f"PDF dosyası oluşturulurken bir hata oluştu:\n{e}\n\n'DejaVuSansCondensed.ttf' font dosyasının proje klasöründe olduğundan emin olun.") 


    def add_new_user_event(self):
        email = self.new_user_email_entry.get()
        password = self.new_user_password_entry.get()
        selected_dept_name = self.selected_department_var.get()

        if not email or not password:
            self.user_add_status_label.configure(text="E-posta ve şifre alanları boş bırakılamaz.", text_color="red")
            return
        if not selected_dept_name or selected_dept_name not in self.department_map:
             self.user_add_status_label.configure(text="Lütfen geçerli bir bölüm seçin.", text_color="red")
             return

        department_id = self.department_map[selected_dept_name]
        
        success, message = self.db.add_user(email, password, 'Coordinator', department_id)
        
        if success:
            self.user_add_status_label.configure(text=message, text_color="green")
            self.new_user_email_entry.delete(0, 'end')
            self.new_user_password_entry.delete(0, 'end')
        else:
            self.user_add_status_label.configure(text=f"Hata: {message}", text_color="red")        

    def _refresh_scheduler_course_list(self):

         previous_selection_state = {} 
         if hasattr(self, 'course_checkbox_vars'):
              for course_id, var in self.course_checkbox_vars.items():
                   
                   try:
                       previous_selection_state[course_id] = var.get()
                   except Exception:
                       previous_selection_state[course_id] = "on" 
         
         if hasattr(self, 'exception_durations'):
              self.exception_durations.clear()
         
         if hasattr(self, 'course_scroll_frame') and self.course_scroll_frame.winfo_exists():
              for widget in self.course_scroll_frame.winfo_children(): 
                   widget.destroy()
         else: 
              if not hasattr(self, 'course_scroll_frame'):
                   return 
              
         course_names_for_menu = ["Ders Seçin..."]
         self.course_map_for_exceptions = {}
         if hasattr(self, 'exception_course_menu'):
              self.exception_course_menu.configure(values=course_names_for_menu)
              self.exception_course_var.set(course_names_for_menu[0])

         department_id = self._get_dept_id()

         courses = []
         if department_id:
             courses = self.db.get_all_courses_by_department(department_id)
         
         if not courses:
             if hasattr(self, 'course_scroll_frame'): 
                ctk.CTkLabel(self.course_scroll_frame, text="Veritabanında bu bölüme ait ders bulunamadı.").pack(padx=10, pady=20)
             if hasattr(self, 'course_checkbox_vars'):
                self.course_checkbox_vars.clear() 
         else:
             if hasattr(self, 'course_checkbox_vars'):
                self.course_checkbox_vars.clear() 
             
             for course in courses:
                 course_id = course['CourseID']
                 
                 initial_state = previous_selection_state.get(course_id, "on") 
                 
                 var = ctk.StringVar(value=initial_state) 
                 cb = ctk.CTkCheckBox(self.course_scroll_frame, text=f"{course['CourseCode']} - {course['CourseName']}", variable=var, onvalue="on", offvalue="off")
                 cb.pack(anchor="w", padx=10, pady=5)
                 self.course_checkbox_vars[course_id] = var 

                 display_name = f"{course['CourseCode']} - {course['CourseName']}"
                 course_names_for_menu.append(display_name)
                 self.course_map_for_exceptions[display_name] = course_id

             if hasattr(self, 'exception_course_menu'):
                  self.exception_course_menu.configure(values=course_names_for_menu)
                  if len(course_names_for_menu) > 0:
                       self.exception_course_var.set(course_names_for_menu[0])
         
         self._update_exceptions_display()

    def add_exception_duration_event(self):
        selected_course_display_name = self.exception_course_var.get()
        duration_str = self.exception_duration_entry.get().strip()

        if selected_course_display_name == "Ders Seçin..." or not hasattr(self, 'course_map_for_exceptions'):
             messagebox.showwarning("Eksik Bilgi", "Lütfen listeden bir ders seçin.")
             return
             
        if not duration_str:
             messagebox.showwarning("Eksik Bilgi", "Lütfen ders için bir süre (dakika) girin.")
             return
             
        try:
            duration_int = int(duration_str)
            if duration_int <= 0:
                 raise ValueError("Süre pozitif olmalıdır.")
        except ValueError:
             messagebox.showerror("Hatalı Giriş", "Süre geçerli bir pozitif tam sayı olmalıdır.")
             return

        course_id = self.course_map_for_exceptions.get(selected_course_display_name)
        if course_id is None:
             messagebox.showerror("Hata", "Seçilen dersin ID'si bulunamadı.")
             return

        self.exception_durations[course_id] = duration_int
        self.log_message(f"İstisna eklendi/güncellendi: {selected_course_display_name} -> {duration_int} dk")
        
        self.exception_duration_entry.delete(0, 'end')
        self._update_exceptions_display()

    def _update_exceptions_display(self):
         display_text = "Atanmış İstisnalar:\n"
         if not self.exception_durations:
              display_text += " Yok"
         else:
              
              id_to_display_name = {v: k for k, v in self.course_map_for_exceptions.items()}
              
              exception_items = []
              for course_id, duration in self.exception_durations.items():
                   course_name = id_to_display_name.get(course_id, f"ID:{course_id}")
                   exception_items.append(f" - {course_name}: {duration} dk")
              display_text += "\n".join(exception_items)

         if hasattr(self, 'exceptions_display_label'):
              self.exceptions_display_label.configure(text=display_text)
    

    def show_layout_for_exam(self, exam_id):
        classrooms = self.db.get_classroom_details_by_exam_id(exam_id)
        if not classrooms:
            messagebox.showinfo("Bilgi", "Bu sınav için atanmış derslik bulunamadı.")
            return

        for room in classrooms:
            try:
                LayoutVisualizer(
                    master=self,
                    classroom_name=room.get('ClassroomName', 'Bilinmeyen'),
                    rows=room.get('Rows'),
                    cols=room.get('Cols'),
                    seat_type=room.get('SeatType', '?'),
                    assignments=self.current_student_assignments if hasattr(self, 'current_student_assignments') else {}
                )
            except Exception as e:
                messagebox.showerror("Görselleştirme Hatası", f"'{room.get('ClassroomName', 'Bilinmeyen')}' dersliği için düzen gösterilirken hata oluştu:\n{e}")