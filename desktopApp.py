import customtkinter as ctk
import tkinter as tk
from PIL import Image
import os
from db_manager import DBManager
from mainWindow import MainView

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))

ctk.set_appearance_mode("Light") 
ctk.set_default_color_theme("blue")

class App(ctk.CTk):
    def __init__(self, db_manager):
        super().__init__()
        
        self.db = db_manager
        self.db.connect()

        self.title("Kocaeli Üniversitesi - Personel Girişi")
        
        screen_width = self.winfo_screenwidth()
        screen_height = self.winfo_screenheight()
        self.geometry(f"{screen_width}x{screen_height}+0+0")
        self.resizable(True, True)

        self._current_width = 0
        self._current_height = 0

        try:
            self.original_bg_image = Image.open(os.path.join(_BASE_DIR, "kouDarker.png"))
            self.bg_label = ctk.CTkLabel(self, text="")
            self.bg_label.place(x=0, y=0, relwidth=1, relheight=1)
            self.bind('<Configure>', self._resize_background)
        except FileNotFoundError:
            print("Uyarı: 'kouDarker.png' dosyası bulunamadı. Arka plan ayarlanmadı.")
            self.configure(fg_color="#B0B0B0")

        
        self.card_frame = ctk.CTkFrame(self, corner_radius=30, fg_color=("#DDDDDD", "#2c2c2c"), width=450, height=350)
        self.card_frame.place(relx=0.5, rely=0.5, anchor="center")

        self.card_frame.grid_columnconfigure(0, weight=1)

        try:
            logo_image_data = Image.open(os.path.join(_BASE_DIR, "kouLogo.png")).resize((100, 100), Image.Resampling.LANCZOS)
            logo_image = ctk.CTkImage(light_image=logo_image_data, size=(100, 100))
            self.logo_label = ctk.CTkLabel(self.card_frame, image=logo_image, text="")
            self.logo_label.grid(row=0, column=0, pady=(30, 15))
        except FileNotFoundError:
            print("Uyarı: 'kou_logo.png' dosyası bulunamadı. Logo yerine metin gösteriliyor.")
            self.logo_label = ctk.CTkLabel(self.card_frame, text="KOU", font=ctk.CTkFont(size=40, weight="bold"))
            self.logo_label.grid(row=0, column=0, pady=(30, 15))
        
        self.header_label = ctk.CTkLabel(self.card_frame, text="SINAV DÜZENİ OLUŞTURUCU", font=ctk.CTkFont(size=24, weight="bold"), text_color="#333333")
        self.header_label.grid(row=1, column=0, padx=20, pady=(10, 20))

        self.username_entry = ctk.CTkEntry(
            self.card_frame, 
            placeholder_text="Kullanıcı Adı",
            font=ctk.CTkFont(size=18),
            height=50,
            width=300,
            border_width=1,
            corner_radius=15
        )
        self.username_entry.grid(row=2, column=0, padx=50, pady=10, sticky="ew")
        self.username_entry.insert(0, "bilgisayar_coord@kocaeli.edu.tr")

        self.password_entry = ctk.CTkEntry(
            self.card_frame, 
            placeholder_text="Şifre",
            show="*",
            font=ctk.CTkFont(size=18),
            height=50,
            width=300,
            border_width=1,
            corner_radius=15
        )
        self.password_entry.grid(row=3, column=0, padx=50, pady=10, sticky="ew")
        self.password_entry.insert(0, "12345")

        self.login_button = ctk.CTkButton(
            self.card_frame, 
            text="Giriş Yap",
            command=self.login_event,
            fg_color="#28A745",
            hover_color="#218838",
            text_color="white",
            font=ctk.CTkFont(size=20, weight="bold"),
            height=50,
            width=300,
            corner_radius=15
        )
        self.login_button.grid(row=4, column=0, padx=50, pady=(20, 10), sticky="ew")

        self.status_label = ctk.CTkLabel(self.card_frame, text="", text_color="red", font=ctk.CTkFont(size=14))
        self.status_label.grid(row=5, column=0, padx=50, pady=(0, 15))
        
        self.protocol("WM_DELETE_WINDOW", self.on_closing)

    def _resize_background(self, event):
        new_width = self.winfo_width()
        new_height = self.winfo_height()

        if new_width == self._current_width and new_height == self._current_height:
            return

        self._current_width = new_width
        self._current_height = new_height

        if new_width == 0 or new_height == 0:
            return

        resized_image_data = self.original_bg_image.resize((new_width, new_height), Image.Resampling.LANCZOS)
        bg_image = ctk.CTkImage(light_image=resized_image_data, size=(new_width, new_height))
        
        self.bg_label.configure(image=bg_image)
        self.bg_label.image = bg_image 

    def login_event(self):
        username = self.username_entry.get()
        password = self.password_entry.get()
        user_data = self.db.verify_user(username, password)
        
        if user_data:
            print(f"Giriş başarılı: {user_data}")
            self.withdraw()
            main_window = MainView(master=self, user_data=user_data, db_manager=self.db)
            main_window.protocol("WM_DELETE_WINDOW", self.on_closing)
        else:
            print("Giriş başarısız: Geçersiz kimlik bilgileri.")
            self.status_label.configure(text="Geçersiz kullanıcı adı veya şifre!")

    def on_closing(self):
        self.db.disconnect()
        self.destroy()

if __name__ == "__main__":
    db_manager = DBManager()
    app = App(db_manager)
    app.mainloop()