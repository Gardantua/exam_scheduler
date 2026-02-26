import sqlite3

def create_database(db_file='sto.db', schema_file='databaseMaker.sql'):

    try:
        conn = sqlite3.connect(db_file)
        cursor = conn.cursor()
        print(f"✅ Database '{db_file}' created/connected successfully.")

        with open(schema_file, 'r', encoding='utf-8') as f:
            sql_script = f.read()

        cursor.executescript(sql_script)
        print("✅ Tables created successfully from schema.")
        
        cursor.execute(
            "INSERT OR IGNORE INTO Users (Email, Password, Role) VALUES (?, ?, ?)",
            ('admin@kocaeli.edu.tr', 'admin123', 'Admin')
        )
        print("✅ Default Admin user created.")
        
        departments = [
            ('Bilgisayar Mühendisliği',),
            ('Yazılım Mühendisliği',),
            ('Elektrik Mühendisliği',),
            ('Elektronik Mühendisliği',),
            ('İnşaat Mühendisliği',)
        ]
        cursor.executemany(
            "INSERT OR IGNORE INTO Departments (DepartmentName) VALUES (?)",
            departments
        )
        print("✅ Default departments created.")

        
        cursor.execute(
            "INSERT OR IGNORE INTO Users (Email, Password, Role, DepartmentID) VALUES (?, ?, ?, ?)",
            ('bilgisayar_coord@kocaeli.edu.tr', '12345', 'Coordinator', 1)
        )
        print("✅ Default Computer Eng. Coordinator user created.")
        
        

        conn.commit()
        conn.close()
        print("✅ Database setup complete and connection closed.")

    except Exception as e:
        print(f"❌ An error occurred: {e}")

if __name__ == '__main__':
    create_database()


    