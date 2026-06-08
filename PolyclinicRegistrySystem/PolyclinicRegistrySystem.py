import sqlite3 
from datetime import datetime 
import sys 
import os 
import pandas as pd 
import shutil 
 
 
class PolyclinicDB: 
    def __init__(self, db_name='polyclinic.db'): 
        try: 
            self.conn = sqlite3.connect(db_name) 
            self.cursor = self.conn.cursor() 
            self.create_tables() 
        except sqlite3.Error as e: 
            print(f"Ошибка подключения к БД: {e}") 
            sys.exit(1) 
 
    def create_tables(self): 
        try: 
            # Таблица врачей 
            self.cursor.execute(''' 
                CREATE TABLE IF NOT EXISTS doctors ( 
                    id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    full_name TEXT NOT NULL, 
                    cabinet_number INTEGER NOT NULL, 
                    district_number INTEGER, 
                    working_days TEXT, 
                    working_hours TEXT, 
                    is_active INTEGER DEFAULT 1 
                ) 
            ''') 
 
            # Таблица болезней 
            self.cursor.execute(''' 
                CREATE TABLE IF NOT EXISTS diseases ( 
                    id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    name TEXT NOT NULL UNIQUE, 
                    symptoms TEXT, 
                    medicine TEXT 
                ) 
            ''') 
 
            # Таблица пациентов 
            self.cursor.execute(''' 
                CREATE TABLE IF NOT EXISTS patients ( 
                    id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    full_name TEXT NOT NULL, 
                    address TEXT, 
                    disease_id INTEGER, 
                    initial_diagnosis TEXT, 
                    current_diagnosis TEXT, 
                    illness_date DATE, 
                    doctor_id INTEGER, 
                    is_active INTEGER DEFAULT 1, 
                    FOREIGN KEY (disease_id) REFERENCES diseases(id), 
                    FOREIGN KEY (doctor_id) REFERENCES doctors(id) 
                ) 
            ''') 
 
            # Таблица пользователей системы 
            self.cursor.execute(''' 
                CREATE TABLE IF NOT EXISTS users ( 
                    id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    username TEXT UNIQUE NOT NULL, 
                    password TEXT NOT NULL, 
                    role TEXT NOT NULL CHECK(role IN ('admin', 'doctor', 'reception')) 
                ) 
            ''') 
 
            # Таблица назначений (для врачей) 
            self.cursor.execute(''' 
                CREATE TABLE IF NOT EXISTS prescriptions ( 
                    id INTEGER PRIMARY KEY AUTOINCREMENT, 
                    patient_id INTEGER NOT NULL, 
                    doctor_id INTEGER NOT NULL, 
                    medicine TEXT NOT NULL, 
                    dosage TEXT, 
                    duration TEXT, 
                    prescription_date DATE DEFAULT CURRENT_DATE, 
                    FOREIGN KEY (patient_id) REFERENCES patients(id), 
                    FOREIGN KEY (doctor_id) REFERENCES doctors(id) 
                ) 
            ''') 
 
            self.conn.commit() 
            self.create_default_users() 
 
        except sqlite3.Error as e: 
            print(f"Ошибка создания таблиц: {e}") 
            sys.exit(1) 
 
    def create_default_users(self): 
        try: 
            self.cursor.execute('SELECT COUNT(*) FROM users') 
            count = self.cursor.fetchone()[0] 
 
            if count == 0: 
                default_users = [ 
                    ('admin', 'admin123', 'admin'), 
                    ('reception', 'reception123', 'reception'), 
                    ('ivanov', 'doctor123', 'doctor'), 
                    ('sidorova', 'doctor456', 'doctor') 
                ] 
 
                for username, password, role in default_users: 
                    try: 
                        self.cursor.execute(''' 
                            INSERT OR IGNORE INTO users (username, password, role) 
                            VALUES (?, ?, ?) 
                        ''', (username, password, role)) 
                    except sqlite3.Error: 
                        pass 
 
                self.conn.commit() 
 
                if self.cursor.execute('SELECT COUNT(*) FROM doctors').fetchone()[0] == 0: 
                    doctors = [ 
                        ("Иванов Петр Сергеевич", 101, 1, "Пн-Пт", "8:00-16:00"), 
                        ("Сидорова Анна Владимировна", 205, 2, "Вт-Сб", "9:00-17:00"), 
                        ("Петров Михаил Иванович", 312, 3, "Пн-СрПт", "10:00-18:00") 
                    ] 
                    for doctor in doctors: 
                        self.cursor.execute( 
                            'INSERT INTO doctors (full_name, cabinet_number, district_number, working_days, working_hours) VALUES (?, ?, ?, ?, ?)', 
                            doctor 
                        ) 
 
                    diseases = [ 
                        ("Грипп", "Температура, кашель, головная боль", "Парацетамол, обильное питье"), 
                        ("Ангина", "Боль в горле, температура, слабость", "Антибиотики, полоскание"), 
                        ("Гастрит", "Боль в желудке, тошнота, изжога", "Альмагель, диета"), 
                        ("ОРВИ", "Насморк, кашель, температура", "Арбидол, витамин C") 
                    ] 
                    for disease in diseases: 
                        self.cursor.execute( 
                            'INSERT OR IGNORE INTO diseases (name, symptoms, medicine) VALUES (?, ?, ?)', 
                            disease 
                        ) 
                    patients = [ 
                        ("Смирнов Алексей Викторович", "ул. Ленина, 15", "Грипп", "2024-01-15", 1), 
                        ("Козлова Мария Петровна", "ул. Мира, 23", "Ангина", "2024-01-20", 2), 
                        ("Новиков Дмитрий Сергеевич", "ул. Садовая, 7", "Гастрит", "2024-01-10", 1), 
                    ] 
                    for patient in patients: 
                        self.add_patient(*patient) 
                    self.conn.commit() 

        except sqlite3.Error as e: 
            print(f"Ошибка при создании пользователей: {e}") 
    def authenticate_user(self, username, password): 
        try: 
            query = 'SELECT id, role FROM users WHERE username = ? AND password = ?' 
            self.cursor.execute(query, (username, password)) 
            result = self.cursor.fetchone() 
            return result if result else None 
        except sqlite3.Error as e: 
            print(f"Ошибка аутентификации: {e}") 
            return None 
    def add_patient(self, full_name, address, initial_diagnosis, illness_date, doctor_id=None):  
        try: 
            query = ''' 
            INSERT INTO patients (full_name, address, initial_diagnosis, current_diagnosis,  illness_date, doctor_id) VALUES (?, ?, ?, ?, ?, ?) 
            ''' 
            self.cursor.execute(query, (full_name, address, initial_diagnosis, initial_diagnosis, illness_date, doctor_id)) 
            self.conn.commit() 
            print(f"Пациент {full_name} успешно добавлен.") 
            return True 
        except sqlite3.Error as e: 
            print(f"Ошибка добавления пациента: {e}") 
            return False 
    def add_doctor(self, full_name, cabinet_number, district_number, working_days, working_hours): 

        try: 
            query = ''' 
                INSERT INTO doctors (full_name, cabinet_number, district_number,  
                                   working_days, working_hours) 
                VALUES (?, ?, ?, ?, ?) 
            ''' 
            self.cursor.execute(query, (full_name, cabinet_number, district_number, 
                                        working_days, working_hours)) 
            self.conn.commit() 
            print(f"Врач {full_name} успешно добавлен.") 
            return True 
        except sqlite3.Error as e: 
            print(f"Ошибка добавления врача: {e}") 
            return False 
 
    def add_disease(self, name, symptoms, medicine): 
        try: 
            query = ''' 
                INSERT OR IGNORE INTO diseases (name, symptoms, medicine) 
                VALUES (?, ?, ?) 
            ''' 
            self.cursor.execute(query, (name, symptoms, medicine)) 
            self.conn.commit() 
            print(f"Болезнь '{name}' успешно добавлена.") 
            return True 
        except sqlite3.Error as e: 
            print(f"Ошибка добавления болезни: {e}") 
            return False 
 
    def dismiss_doctor(self, doctor_id): 
        try: 
            doctor = self.cursor.execute( 
                'SELECT full_name FROM doctors WHERE id = ? AND is_active = 1', 
                (doctor_id,) 
            ).fetchone() 
            if not doctor: 
                print("Врач не найден или уже уволен.") 
                return False 
 
            self.cursor.execute('UPDATE doctors SET is_active = 0 WHERE id = ?', (doctor_id,)) 
            active_doctors = self.cursor.execute( 
                'SELECT id FROM doctors WHERE is_active = 1 AND id != ?', (doctor_id,) 
            ).fetchall() 
 
            if active_doctors: 
                for patient in self.cursor.execute( 
                        'SELECT id FROM patients WHERE doctor_id = ? AND is_active = 1', (doctor_id,) 
                ).fetchall(): 
                    new_doctor = active_doctors[0][0] 
                    self.cursor.execute( 
                        'UPDATE patients SET doctor_id = ? WHERE id = ?', 
                        (new_doctor, patient[0]) 
                    ) 
 
            self.conn.commit() 
            print(f" Врач {doctor[0]} уволен. Пациенты перераспределены.") 
            return True 
 
        except (sqlite3.Error, ValueError) as e: 
            print(f" Ошибка увольнения врача: {e}") 
            return False 
 
    def update_diagnosis(self, patient_id, new_diagnosis): 
        try: 
            patient = self.cursor.execute( 
                'SELECT full_name FROM patients WHERE id = ? AND is_active = 1', 
                (patient_id,) 
            ).fetchone() 
 
            if not patient: 
                print("Пациент не найден.") 
                return False 
 
            query = 'UPDATE patients SET current_diagnosis = ? WHERE id = ?' 
            self.cursor.execute(query, (new_diagnosis, patient_id)) 
 
            disease = self.cursor.execute( 
                'SELECT id FROM diseases WHERE name LIKE ?', 
                (f'%{new_diagnosis}%',) 
            ).fetchone() 
 
            if disease: 
                self.cursor.execute( 
                    'UPDATE patients SET disease_id = ? WHERE id = ?', 
                    (disease[0], patient_id) 
                ) 
 
            self.conn.commit() 
            print(f"Диагноз пациента {patient[0]} обновлен на '{new_diagnosis}'.") 
            return True 
 
        except (sqlite3.Error, ValueError) as e: 
            print(f"Ошибка обновления диагноза: {e}") 
            return False 
 
    def add_prescription(self, patient_id, doctor_id, medicine, dosage, duration): 
        try: 
            query = ''' 
                INSERT INTO prescriptions (patient_id, doctor_id, medicine, dosage, duration) 
                VALUES (?, ?, ?, ?, ?) 
            ''' 
            self.cursor.execute(query, (patient_id, doctor_id, medicine, dosage, duration)) 
            self.conn.commit() 
            print(f"Назначение добавлено.") 
            return True 
        except sqlite3.Error as e: 
            print(f"Ошибка добавления назначения: {e}") 
            return False 
 
    def get_patient_prescriptions(self, patient_id): 
        try: 
            query = ''' 
                SELECT p.medicine, p.dosage, p.duration, p.prescription_date, 
                       d.full_name as doctor_name 
                FROM prescriptions p 
                JOIN doctors d ON p.doctor_id = d.id 
                WHERE p.patient_id = ? 
                ORDER BY p.prescription_date DESC 
            ''' 
            results = self.cursor.execute(query, (patient_id,)).fetchall() 
            return results 
        except sqlite3.Error as e: 
            print(f"Ошибка получения назначений: {e}") 
            return None 
    def get_patient_info(self, patient_id): 
        try: 
            query = ''' 
                SELECT p.full_name, p.address, p.illness_date, p.current_diagnosis, 
                       d.full_name as doctor_name, d.cabinet_number 
                FROM patients p 
                LEFT JOIN doctors d ON p.doctor_id = d.id 
                WHERE p.id = ? 
            ''' 
            result = self.cursor.execute(query, (patient_id,)).fetchone() 
 
            if result: 
                print(f"\n{'=' * 50}") 
                print("ИНФОРМАЦИЯ О ПАЦИЕНТЕ") 
                print('=' * 50) 
                print(f"ФИО: {result[0]}") 
                print(f"Адрес: {result[1]}") 
                print(f"Дата заболевания: {result[2]}") 
                print(f"Диагноз: {result[3]}") 
                print(f"Лечащий врач: {result[4] if result[4] else 'Не назначен'}") 
                if result[4]: 
                    print(f"Кабинет врача: {result[5]}") 
 
                prescriptions = self.get_patient_prescriptions(patient_id) 
                if prescriptions: 
                    print(f"\nНазначения:") 
                    for pres in prescriptions: 
                        print(f"  - {pres[0]}: {pres[1]}, {pres[2]} (назначил: {pres[4]}, {pres[3]})") 
                print('=' * 50) 
            else: 
                print("Пациент не найден.") 
 
            return result 
        except sqlite3.Error as e: 
            print(f"Ошибка получения информации: {e}") 
            return None 
 
    def get_doctor_schedule(self, doctor_id): 
        try: 
            query = ''' 
                SELECT full_name, cabinet_number, working_days, working_hours 
                FROM doctors 
                WHERE id = ? AND is_active = 1 
            ''' 
            result = self.cursor.execute(query, (doctor_id,)).fetchone() 
 
            if result: 
                print(f"\nРасписание врача {result[0]}:") 
                print(f"  Кабинет: {result[1]}") 
                print(f"  Дни приема: {result[2]}") 
                print(f"  Часы приема: {result[3]}") 
            else: 
                print("Врач не найден или уволен.") 
 
            return result 
        except sqlite3.Error as e: 
            print(f"Ошибка получения расписания: {e}") 
            return None 
 
    def get_doctor_patients(self, doctor_id): 
        try: 
            query = ''' 
                SELECT id, full_name, current_diagnosis, illness_date 
                FROM patients 
                WHERE doctor_id = ? AND is_active = 1 
                ORDER BY illness_date 
            ''' 
            results = self.cursor.execute(query, (doctor_id,)).fetchall() 
 
            if results: 
                print(f"\nПациенты врача:") 
                for patient in results: 
                    print(f"  ID: {patient[0]}, ФИО: {patient[1]}, Диагноз: {patient[2]}, С: {patient[3]}") 
                print(f"Всего пациентов: {len(results)}") 
            else: 
                print("У врача нет пациентов или врач не найден.") 
 
            return results 
        except sqlite3.Error as e: 
            print(f"Ошибка получения списка пациентов: {e}") 
            return None 
 
    def get_disease_info(self, disease_name): 
        try: 
            query = ''' 
                SELECT name, symptoms, medicine 
                FROM diseases 
                WHERE name LIKE ? 
            ''' 
            result = self.cursor.execute(query, (f'%{disease_name}%',)).fetchone() 
 
            if result: 
                print(f"\nИнформация о болезни '{result[0]}':") 
                print(f"  Симптомы: {result[1]}") 
                print(f"  Рекомендуемое лекарство: {result[2]}") 
            else: 
                print("Болезнь не найдена.") 
 
            return result 
        except sqlite3.Error as e: 
            print(f"Ошибка получения информации о болезни: {e}") 
            return None 
 
    def generate_sick_note(self, patient_id): 
        try: 
            query = ''' 
                SELECT p.full_name, p.address, p.illness_date, p.current_diagnosis, 
                       d.full_name as doctor_name, d.cabinet_number 
                FROM patients p 
                LEFT JOIN doctors d ON p.doctor_id = d.id 
                WHERE p.id = ? 
            ''' 
            result = self.cursor.execute(query, (patient_id,)).fetchone() 
 
            if result: 
                filename = f"справка_{patient_id}_{datetime.now().strftime('%Y%m%d')}.txt" 
                try: 
                    with open(filename, 'w', encoding='utf-8') as f: 
                        f.write("МЕДИЦИНСКАЯ СПРАВКА\n") 
                        f.write("=" * 50 + "\n") 
                        f.write(f"Пациент: {result[0]}\n") 
                        f.write(f"Адрес: {result[1]}\n") 
                        f.write(f"Дата заболевания: {result[2]}\n") 
                        f.write(f"Диагноз: {result[3]}\n") 
                        f.write(f"Лечащий врач: {result[4] if result[4] else 'Не назначен'}\n") 
                        if result[4]: 
                            f.write(f"Кабинет врача: {result[5]}\n") 
                        f.write(f"Дата выдачи: {datetime.now().strftime('%d.%m.%Y')}\n") 
                        f.write("=" * 50 + "\n") 
                        f.write("Справка выдана для предъявления по месту требования.\n") 
                        f.write("Печать поликлиники\n") 
 
                    print(f"Справка сохранена в файл: {filename}") 
                    return filename 
                except IOError as e: 
                    print(f"Ошибка сохранения файла: {e}") 
                    return None 
            else: 
                print("Пациент не найден.") 
                return None 
        except sqlite3.Error as e: 
            print(f"Ошибка генерации справки: {e}") 
            return None 
 
    def generate_report(self): 
        try: 
            filename = f"отчет_{datetime.now().strftime('%Y%m%d_%H%M')}.txt" 
 
            with open(filename, 'w', encoding='utf-8') as f: 
                f.write("ОТЧЕТ О РАБОТЕ ПОЛИКЛИНИКИ\n") 
                f.write("=" * 60 + "\n") 
                f.write(f"Дата формирования: {datetime.now().strftime('%d.%m.%Y %H:%M')}\n") 
                f.write("=" * 60 + "\n\n") 
 
                total_patients = self.cursor.execute( 
                    'SELECT COUNT(*) FROM patients WHERE is_active = 1' 
                ).fetchone()[0] 
                f.write(f"Общее количество пациентов: {total_patients}\n\n") 
 
                f.write("ВРАЧИ И ИХ ПАЦИЕНТЫ:\n") 
                f.write("-" * 60 + "\n") 
                doctors = self.cursor.execute(''' 
                    SELECT d.id, d.full_name, d.cabinet_number, COUNT(p.id) as patient_count 
                    FROM doctors d 
                    LEFT JOIN patients p ON d.id = p.doctor_id AND p.is_active = 1 
                    WHERE d.is_active = 1 
                    GROUP BY d.id 
                    ORDER BY patient_count DESC 
                ''').fetchall() 

                for doctor in doctors: 
                    f.write(f"Врач: {doctor[1]}\n") 
                    f.write(f"Кабинет: {doctor[2]}\n") 
                    f.write(f"Количество пациентов: {doctor[3]}\n") 
                    f.write("-" * 40 + "\n") 
  
                f.write("\nСТАТИСТИКА ЗАБОЛЕВАЕМОСТИ:\n") 
                f.write("-" * 60 + "\n") 
                diseases_stats = self.cursor.execute(''' 
                    SELECT COALESCE(d.name, 'Не указано'), COUNT(p.id) 
                    FROM patients p 
                    LEFT JOIN diseases d ON p.disease_id = d.id 
                    WHERE p.is_active = 1 
                    GROUP BY p.disease_id 
                    ORDER BY COUNT(p.id) DESC 
                ''').fetchall() 
 
                for disease in diseases_stats: 
                    f.write(f"{disease[0]}: {disease[1]} пациентов\n") 
 
                f.write("\nРАСПИСАНИЕ ВРАЧЕЙ:\n") 
                f.write("-" * 60 + "\n") 
                schedules = self.cursor.execute(''' 
                    SELECT full_name, cabinet_number, working_days, working_hours 
                    FROM doctors 
                    WHERE is_active = 1 
                    ORDER BY cabinet_number 
                ''').fetchall() 
 
                for schedule in schedules: 
                    f.write(f"Врач: {schedule[0]}\n") 
                    f.write(f"Кабинет: {schedule[1]}\n") 
                    f.write(f"Дни: {schedule[2]}\n") 
                    f.write(f"Часы: {schedule[3]}\n") 
                    f.write("-" * 40 + "\n") 
 
            print(f"Отчет сохранен в файл: {filename}") 
            return filename 
        except (sqlite3.Error, IOError) as e: 
            print(f"Ошибка генерации отчета: {e}") 
            return None 
 
    def list_doctors(self, active_only=True): 
        try: 
            if active_only: 
                query = 'SELECT id, full_name, cabinet_number FROM doctors WHERE is_active = 1' 
            else: 
                query = 'SELECT id, full_name, cabinet_number, is_active FROM doctors' 
 
            results = self.cursor.execute(query).fetchall() 
 
            if active_only: 
                print("\nСписок врачей:") 
                for doctor in results: 
                    print(f"  ID: {doctor[0]}, ФИО: {doctor[1]}, Кабинет: {doctor[2]}") 
            else: 
                print("\nВсе врачи (активные и неактивные):") 
                for doctor in results: 
                    status = "активен" if doctor[3] else "уволен" 
                    print(f"  ID: {doctor[0]}, ФИО: {doctor[1]}, Кабинет: {doctor[2]}, Статус: {status}") 
 
            return results 
        except sqlite3.Error as e: 
            print(f"Ошибка получения списка врачей: {e}") 
            return None 
 
    def list_patients(self, active_only=True): 
        try: 
            if active_only: 
                query = 'SELECT id, full_name, current_diagnosis FROM patients WHERE is_active = 1' 
            else: 
                query = 'SELECT id, full_name, current_diagnosis, is_active FROM patients' 
 
            results = self.cursor.execute(query).fetchall() 
 
            if active_only: 
                print("\nСписок пациентов:") 
                for patient in results: 
                    print(f"  ID: {patient[0]}, ФИО: {patient[1]}, Диагноз: {patient[2]}") 
            else: 
                print("\nВсе пациенты (активные и выписанные):") 
                for patient in results: 
                    status = "на лечении" if patient[3] else "выписан" 
                    print(f"  ID: {patient[0]}, ФИО: {patient[1]}, Диагноз: {patient[2]}, Статус: {status}") 
 
            return results 
        except sqlite3.Error as e: 

            print(f"Ошибка получения списка пациентов: {e}") 
            return None 
 
    def get_statistics(self): 
        try: 
            today = datetime.now().strftime('%Y-%m-%d') 
            today_patients = self.cursor.execute( 
                'SELECT COUNT(*) FROM patients WHERE DATE(illness_date) = ? AND is_active = 1', 
                (today,) 
            ).fetchone()[0] 

            active_doctors = self.cursor.execute( 
                'SELECT COUNT(*) FROM doctors WHERE is_active = 1' 
            ).fetchone()[0] 

            total_patients = self.cursor.execute( 
                'SELECT COUNT(*) FROM patients WHERE is_active = 1' 
            ).fetchone()[0] 
 
            print(f"\nСтатистика поликлиники ({today}):") 
            print(f"  Пациентов сегодня: {today_patients}") 
            print(f"  Всего пациентов: {total_patients}") 
            print(f"  Активных врачей: {active_doctors}") 
 
            return { 
                'today_patients': today_patients, 
                'total_patients': total_patients, 
                'active_doctors': active_doctors 
            } 
        except sqlite3.Error as e: 
            print(f"Ошибка получения статистики: {e}") 
            return None 
 
    def export_to_excel(self):  
        try: 
            doctors_df = pd.read_sql_query("SELECT * FROM doctors", self.conn) 
            patients_df = pd.read_sql_query("SELECT * FROM patients", self.conn) 
            diseases_df = pd.read_sql_query("SELECT * FROM diseases", self.conn) 
            prescriptions_df = pd.read_sql_query("SELECT * FROM prescriptions", self.conn) 
            filename = f"экспорт_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx" 
            with pd.ExcelWriter(filename, engine='openpyxl') as writer: 
                doctors_df.to_excel(writer, sheet_name='Врачи', index=False) 
                patients_df.to_excel(writer, sheet_name='Пациенты', index=False) 
                diseases_df.to_excel(writer, sheet_name='Болезни', index=False) 
                prescriptions_df.to_excel(writer, sheet_name='Назначения', index=False) 
 
            print(f"Данные экспортированы в файл: {filename}") 
            return filename 
 
        except ImportError: 
            print("Для экспорта в Excel установите библиотеки: pip install pandas openpyxl") 
            return None 
        except Exception as e: 
            print(f"Ошибка экспорта: {e}") 
            return None 
 
    def backup_database(self): 
        try: 
            backup_dir = 'backups' 
            if not os.path.exists(backup_dir): 
                os.makedirs(backup_dir) 
 
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S') 
            backup_name = os.path.join(backup_dir, f"backup_{timestamp}.db") 
 
            backup_conn = sqlite3.connect(backup_name) 
            self.conn.backup(backup_conn) 
            backup_conn.close() 
 
            print(f"Резервная копия создана: {backup_name}") 
            return backup_name 
 
        except Exception as e: 
            print(f"Ошибка создания бэкапа: {e}") 
            return None 
 
    def close(self): 
        try: 
            self.conn.close() 
        except sqlite3.Error as e: 
            print(f"Ошибка закрытия БД: {e}") 
 
 
def validate_date(date_str): 
    try: 
        datetime.strptime(date_str, '%Y-%m-%d') 
        return True 
    except ValueError: 
        return False 
 
 
def input_int(prompt, min_val=None, max_val=None, allow_empty=False): 
    while True: 
        value = input(prompt).strip() 
        if allow_empty and value == '': 
            return None 
        if not value and not allow_empty: 
            print("Ошибка: поле не может быть пустым") 
            continue 
        try: 
            num = int(value) 
            if min_val is not None and num < min_val: 
                print(f"Число должно быть не меньше {min_val}") 
                continue 
            if max_val is not None and num > max_val: 
                print(f"Число должно быть не больше {max_val}") 
                continue 
            return num 
        except ValueError: 
            print("Ошибка: введите целое число") 
 
 
def input_non_empty(prompt): 
    while True: 
        value = input(prompt).strip() 
        if value: 
            return value 
        print("Ошибка: поле не может быть пустым") 
 
 
def login_system(db): 
    print("\n" + "=" * 50) 
    print("СИСТЕМА АУТЕНТИФИКАЦИИ ПОЛИКЛИНИКИ") 
    print("=" * 50) 
 
    attempts = 3 
    while attempts > 0: 
        print(f"\nПопыток осталось: {attempts}") 
        username = input("Логин: ").strip() 
        password = input("Пароль: ").strip() 
 
        user = db.authenticate_user(username, password) 
 
        if user: 
            print(f"\n Добро пожаловать, {username}!") 
            print(f"  Роль: {user[1]}") 
            return user 
        else: 
            print(" Неверный логин или пароль!") 
            attempts -= 1 
 
    print(" Превышено количество попыток.") 
    return None 
 
 
def doctor_menu(db, user_id): 
    doctor_info = db.cursor.execute( 'SELECT d.id FROM doctors d JOIN users u ON u.username = (SELECT username FROM users WHERE id = ?) WHERE u.role = "doctor"', (user_id,) ).fetchone() 
    doctor_id = doctor_info[0] if doctor_info else None 
 
    while True: 
        print("\n" + "=" * 40) 
        print("МЕНЮ ВРАЧА") 
        print("=" * 40) 
        print("1. Мои пациенты") 
        print("2. Осмотреть пациента") 
        print("3. Назначить лечение") 
        print("4. Выписать справку") 
        print("5. Просмотреть историю болезни") 
        print("6. Расписание приема") 
        print("7. Завершить прием пациента") 
        print("8. Выйти") 
 
        choice = input("\nВыберите действие (1-8): ") 
 
        if choice == '1': 
            if doctor_id: 
                db.get_doctor_patients(doctor_id) 
            else: 
                print(" Врач не определен в системе") 
 
        elif choice == '2': 
            patient_id = input_int("ID пациента для осмотра: ", min_val=1) 
            if patient_id: 
                patient = db.cursor.execute( 
                    'SELECT full_name, current_diagnosis FROM patients WHERE id = ? AND is_active = 1', 
                    (patient_id,) 
                ).fetchone() 
 
                if patient: 
                    print(f"\nПациент: {patient[0]}") 
                    print(f"Текущий диагноз: {patient[1]}") 
 
                    symptoms = input("Симптомы при осмотре: ") 
                    new_diagnosis = input("Диагноз после осмотра: ") 
 
                    if new_diagnosis: 
                        db.update_diagnosis(patient_id, new_diagnosis) 
                        print(" Диагноз обновлен") 
                else: 
                    print(" Пациент не найден") 
 
        elif choice == '3': 
            patient_id = input_int("ID пациента: ", min_val=1) 
            if patient_id and doctor_id: 
                medicine = input_non_empty("Лекарство: ") 
                dosage = input("Дозировка: ") 
                duration = input("Длительность приема: ") 
 
                db.add_prescription(patient_id, doctor_id, medicine, dosage, duration) 
 
        elif choice == '4': 
            patient_id = input_int("ID пациента для справки: ", min_val=1) 
            if patient_id: 
                db.generate_sick_note(patient_id) 
 
        elif choice == '5': 
            patient_id = input_int("ID пациента: ", min_val=1) 
            if patient_id: 
                db.get_patient_info(patient_id) 
 
        elif choice == '6': 
            if doctor_id: 
                db.get_doctor_schedule(doctor_id) 
            else: 
                db.list_doctors() 
 
        elif choice == '7': 
            patient_id = input_int("ID пациента для выписки: ", min_val=1) 
            if patient_id: 
                confirm = input("Вы уверены, что хотите выписать пациента? (да/нет): ") 
                if confirm.lower() == 'да': 
                    try: 
                        db.cursor.execute( 
                            'UPDATE patients SET is_active = 0 WHERE id = ?', 
                            (patient_id,) 
                        ) 
                        db.conn.commit() 
                        print(" Пациент выписан") 
                    except sqlite3.Error as e: 
                        print(f" Ошибка: {e}") 
 
        elif choice == '8': 
            break 
 
        else: 
            print(" Неверный выбор!") 
 
        input("\nНажмите Enter для продолжения...") 
 
 
def reception_menu(db): 
    while True: 
        print("\n" + "=" * 40) 
        print("МЕНЮ РЕГИСТРАТУРЫ") 
        print("=" * 40) 
        print("1. Записать нового пациента") 
        print("2. Найти пациента") 
        print("3. Расписание врачей") 
        print("4. Записать к врачу") 
        print("5. Оформить справку") 
        print("6. Справочник болезней") 
        print("7. Отчет по поликлинике") 
        print("8. Выйти") 
 
        choice = input("\nВыберите действие (1-8): ") 
 
        if choice == '1': 
            full_name = input_non_empty("ФИО пациента: ") 
            address = input_non_empty("Адрес: ") 
            initial_diagnosis = input("Предварительный диагноз: ") 
 
            while True: 
                illness_date = input("Дата заболевания (ГГГГ-ММДД): ") 
                if validate_date(illness_date): 
                    break 
                print(" Неверный формат даты! Используйте ГГГГММ-ДД") 
 
            db.list_doctors() 
            doctor_id = input_int("ID врача (оставьте пустым для очереди): ", allow_empty=True) 
 
            db.add_patient(full_name, address, initial_diagnosis, illness_date, doctor_id) 
            print(" Пациент записан. Выдайте талон.") 
 
        elif choice == '2': 
            search_type = input("Искать по (1-ID, 2-ФИО, 3диагнозу): ") 
 
            if search_type == '1': 
                patient_id = input_int("ID пациента: ", min_val=1) 
                if patient_id: 
                    db.get_patient_info(patient_id) 
 
            elif search_type == '2': 
                name = input("Фамилия или ФИО: ") 
                try: 
                    results = db.cursor.execute( 
                        'SELECT id, full_name, current_diagnosis FROM patients WHERE full_name LIKE ? AND is_active = 1', 
                        (f'%{name}%',) 
                    ).fetchall() 
 
                    if results: 
                        print("\nНайденные пациенты:") 
                        for patient in results: 
                            print(f"  ID: {patient[0]}, ФИО: {patient[1]}, Диагноз: {patient[2]}") 
                    else: 
                        print(" Пациенты не найдены") 
                except sqlite3.Error as e: 
                    print(f" Ошибка: {e}") 
 
            elif search_type == '3': 
                diagnosis = input("Диагноз: ") 
                try: 
                    results = db.cursor.execute( 
                        'SELECT id, full_name FROM patients WHERE current_diagnosis LIKE ? AND is_active = 1', 
                        (f'%{diagnosis}%',) 
                    ).fetchall() 
 
                    if results: 
                        print(f"\nПациенты с диагнозом '{diagnosis}':") 
                        for patient in results: 
                            print(f"  ID: {patient[0]}, ФИО: {patient[1]}") 
                    else: 
                        print(" Пациенты не найдены") 
                except sqlite3.Error as e: 
                    print(f" Ошибка: {e}") 
 
        elif choice == '3': 
            print("\nРасписание врачей:") 
            try: 
                results = db.cursor.execute( 
                    'SELECT id, full_name, cabinet_number, working_days, working_hours FROM doctors WHERE is_active = 1' 
                ).fetchall() 
 
                for doctor in results: 
                    print(f"\n  {doctor[0]}. {doctor[1]}") 
                    print(f"     Кабинет: {doctor[2]}") 
                    print(f"     График: {doctor[3]}, {doctor[4]}") 
            except sqlite3.Error as e: 
                print(f" Ошибка: {e}") 
 
        elif choice == '4': 
            patient_id = input_int("ID пациента: ", min_val=1) 
            db.list_doctors() 
            doctor_id = input_int("ID врача: ", min_val=1) 
 
            if patient_id and doctor_id: 
                try: 
                    db.cursor.execute( 
                        'UPDATE patients SET doctor_id = ? WHERE id = ?', 
                        (doctor_id, patient_id) 
                    ) 
                    db.conn.commit() 
 
                    doctor_name = db.cursor.execute( 
                        'SELECT full_name FROM doctors WHERE id = ?', 
                        (doctor_id,) 
                    ).fetchone() 
 
                    print(f" Пациент записан к врачу {doctor_name[0] if doctor_name else doctor_id}") 
                except sqlite3.Error as e: 
                    print(f" Ошибка: {e}") 
 
        elif choice == '5': 
            patient_id = input_int("ID пациента: ", min_val=1) 
            if patient_id: 
                db.generate_sick_note(patient_id) 
 
        elif choice == '6': 
            disease_name = input("Название болезни: ") 
            db.get_disease_info(disease_name) 
 
        elif choice == '7': 
            db.generate_report() 
 
        elif choice == '8': 
            break 
 
        else: 
            print(" Неверный выбор!") 
 
        input("\nНажмите Enter для продолжения...") 
 
 
def admin_menu(db): 
    while True: 
        print("\n" + "=" * 40) 
        print("МЕНЮ АДМИНИСТРАТОРА") 
        print("=" * 40) 
        print("1. Управление врачами") 
        print("2. Управление пациентами") 
        print("3. Управление болезнями") 
        print("4. Управление пользователями") 
        print("5. Отчеты и статистика") 
        print("6. Системные функции") 
        print("7. Выйти") 
 
        choice = input("\nВыберите раздел (1-7): ") 
 
        if choice == '1': 
            print("\nУПРАВЛЕНИЕ ВРАЧАМИ") 
            print("1. Добавить врача") 
            print("2. Уволить врача") 
            print("3. Изменить расписание") 
            print("4. Список всех врачей") 
 
            sub = input("Выбор: ") 
 
            if sub == '1': 
                full_name = input_non_empty("ФИО врача: ") 
                cabinet = input_int("Кабинет: ", min_val=1) 
                district = input_int("Участок: ", min_val=1) 
                days = input_non_empty("Дни приема (например, ПнПт): ") 
                hours = input_non_empty("Часы приема (например, 9:00-17:00): ") 
                db.add_doctor(full_name, cabinet, district, days, hours) 
            elif sub == '2': 
                db.list_doctors() 
                doctor_id = input_int("ID врача для увольнения: ", min_val=1) 
                if doctor_id: 
                    db.dismiss_doctor(doctor_id) 
 
            elif sub == '3': 
                db.list_doctors() 
                doctor_id = input_int("ID врача: ", min_val=1) 
                if doctor_id: 
                    new_days = input("Новые дни: ") 
                    new_hours = input("Новые часы: ") 
                    try: 
                        db.cursor.execute( 
                            'UPDATE doctors SET working_days = ?, working_hours = ? WHERE id = ?', 
                            (new_days, new_hours, doctor_id) 
                        ) 
                        db.conn.commit() 
                        print(" Расписание обновлено") 
                    except sqlite3.Error as e: 
                        print(f" Ошибка: {e}") 
 
            elif sub == '4': 
                db.list_doctors(active_only=False) 
 
        elif choice == '2': 
            print("\nУПРАВЛЕНИЕ ПАЦИЕНТАМИ") 
            print("1. Добавить пациента") 
            print("2. Изменить диагноз") 
            print("3. Выписать пациента") 
            print("4. Список всех пациентов") 
 
            sub = input("Выбор: ") 
 
            if sub == '1': 
                full_name = input_non_empty("ФИО: ") 
                address = input_non_empty("Адрес: ") 
                diagnosis = input_non_empty("Диагноз: ") 
 
                while True: 
                    illness_date = input("Дата заболевания (ГГГГММ-ДД): ") 
                    if validate_date(illness_date): 
                        break 
                    print(" Неверный формат!") 
 
                db.list_doctors() 
                doctor_id = input_int("ID врача: ", allow_empty=True) 
                db.add_patient(full_name, address, diagnosis, illness_date, doctor_id) 
 
            elif sub == '2': 
                db.list_patients() 
                patient_id = input_int("ID пациента: ", min_val=1) 
                if patient_id: 
                    new_diagnosis = input_non_empty("Новый диагноз: ") 
                    db.update_diagnosis(patient_id, new_diagnosis) 
 
            elif sub == '3': 
                db.list_patients() 
                patient_id = input_int("ID пациента: ", min_val=1) 
                if patient_id: 
                    confirm = input("Выписать пациента? (да/нет): ") 
                    if confirm.lower() == 'да': 
                        try: 
                            db.cursor.execute( 
                                'UPDATE patients SET is_active = 0 WHERE id = ?', 
                                (patient_id,) 
                            ) 
                            db.conn.commit() 
                            print(" Пациент выписан") 
                        except sqlite3.Error as e: 
                            print(f" Ошибка: {e}") 
 
            elif sub == '4': 
                db.list_patients(active_only=False) 
 
        elif choice == '3': 
            print("\nУПРАВЛЕНИЕ БОЛЕЗНЯМИ") 
            print("1. Добавить болезнь") 
            print("2. Изменить описание") 
            print("3. Список болезней") 
 
            sub = input("Выбор: ") 
 
            if sub == '1': 
                name = input_non_empty("Название: ") 
                symptoms = input_non_empty("Симптомы: ") 
                medicine = input_non_empty("Лекарство: ") 
                db.add_disease(name, symptoms, medicine) 
 
            elif sub == '2': 
                try: 
                    results = db.cursor.execute("SELECT id, name FROM diseases").fetchall() 
                    if results: 
                        print("\nСписок болезней:") 
                        for disease in results: 
                            print(f"  ID: {disease[0]}, Название: {disease[1]}") 
 
                        disease_id = input_int("ID болезни: ", min_val=1) 
                        if disease_id: 
                            new_symptoms = input("Новые симптомы: ") 
                            new_medicine = input("Новое лекарство: ") 
                            db.cursor.execute( 
                                'UPDATE diseases SET symptoms = ?, medicine = ? WHERE id = ?', 
                                (new_symptoms, new_medicine, disease_id) 
                            ) 
                            db.conn.commit() 
                            print(" Описание обновлено") 
                    else: 
                        print(" Нет болезней в базе") 
                except sqlite3.Error as e: 
                    print(f" Ошибка: {e}") 
 
            elif sub == '3': 
                try: 
                    results = db.cursor.execute("SELECT name, symptoms, medicine FROM diseases").fetchall() 
                    if results: 
                        print("\nСписок болезней:") 
                        for disease in results: 
                            print(f"\n  {disease[0]}:") 
                            print(f"    Симптомы: {disease[1]}") 
                            print(f"    Лекарство: {disease[2]}") 
                    else: 
                        print(" Нет болезней в базе") 
                except sqlite3.Error as e: 
                    print(f" Ошибка: {e}") 
 
        elif choice == '4': 
            print("\nУПРАВЛЕНИЕ ПОЛЬЗОВАТЕЛЯМИ") 
            print("1. Добавить пользователя") 
            print("2. Изменить пароль") 
            print("3. Удалить пользователя") 
            print("4. Список пользователей") 
 
            sub = input("Выбор: ") 
 
            if sub == '1': 
                username = input_non_empty("Логин: ") 
                password = input_non_empty("Пароль: ") 
                role = input("Роль (admin/doctor/reception): ") 
 
                if role in ['admin', 'doctor', 'reception']: 
                    try: 
                        db.cursor.execute( 
                            'INSERT INTO users (username, password, role) VALUES (?, ?, ?)', 
                            (username, password, role) 
                        ) 
                        db.conn.commit() 
                        print(f" Пользователь {username} добавлен") 
                    except sqlite3.Error as e: 
                        print(f" Ошибка: {e}") 
                else: 
                    print(" Неверная роль") 
 
            elif sub == '2': 
                try: 
                    results = db.cursor.execute("SELECT id, username, role FROM users").fetchall() 
                    if results: 
                        print("\nПользователи:") 
                        for user in results: 
                            print(f"  ID: {user[0]}, Логин: {user[1]}, Роль: {user[2]}") 
 
                        user_id = input_int("ID пользователя: ", min_val=1) 
                        if user_id: 
                            new_password = input_non_empty("Новый пароль: ") 
                            db.cursor.execute( 
                                'UPDATE users SET password = ? WHERE id = ?', 
                                (new_password, user_id) 
                            ) 
                            db.conn.commit() 
                            print(" Пароль изменен") 
                    else: 
                        print(" Нет пользователей") 
                except sqlite3.Error as e: 
                    print(f" Ошибка: {e}") 
 
            elif sub == '3': 
                try: 
                    results = db.cursor.execute( 
                        "SELECT id, username, role FROM users WHERE username != 'admin'").fetchall() 
                    if results: 
                        print("\nПользователи (кроме admin):") 
                        for user in results: 
                            print(f"  ID: {user[0]}, Логин: {user[1]}, Роль: {user[2]}") 
 
                        user_id = input_int("ID пользователя: ", min_val=1) 
                        if user_id: 
                            confirm = input("Удалить пользователя? (да/нет): ") 
                            if confirm.lower() == 'да': 
                                db.cursor.execute('DELETE FROM users WHERE id = ?', (user_id,)) 
                                db.conn.commit() 
                                print(" Пользователь удален") 
                    else: 
                        print(" Нет пользователей для удаления") 
                except sqlite3.Error as e: 
                    print(f" Ошибка: {e}") 
 
            elif sub == '4': 
                try: 
                    results = db.cursor.execute("SELECT username, role FROM users").fetchall() 
                    if results: 
                        print("\nСписок пользователей:") 
                        for user in results: 
                            print(f"  Логин: {user[0]}, Роль: {user[1]}") 
                    else: 
                        print(" Нет пользователей") 
                except sqlite3.Error as e: 
                    print(f" Ошибка: {e}") 
 
        elif choice == '5': 
            print("\nОТЧЕТЫ И СТАТИСТИКА") 
            print("1. Полный отчет") 
            print("2. Статистика") 
            print("3. Экспорт в Excel") 
 
            sub = input("Выбор: ") 
 
            if sub == '1': 
                db.generate_report() 
 
            elif sub == '2': 
                db.get_statistics() 
 
            elif sub == '3': 
                db.export_to_excel() 
 
        elif choice == '6': 
            print("\nСИСТЕМНЫЕ ФУНКЦИИ") 
            print("1. Резервное копирование") 
            print("2. Восстановить из бэкапа") 
 
            sub = input("Выбор: ") 
 
            if sub == '1': 
                db.backup_database() 
 
            elif sub == '2': 
                print(" Функция в разработке") 
 
        elif choice == '7': 
            break 
 
        else: 
            print(" Неверный выбор!") 
 
        input("\nНажмите Enter для продолжения...") 
 
 
def main(): 
    print("=" * 60) 
    print("СИСТЕМА УПРАВЛЕНИЯ ПОЛИКЛИНИКОЙ") 
    print("=" * 60) 
 
    try: 
        db = PolyclinicDB() 
 
        while True: 
            user = login_system(db) 
            if not user: 
                print("\nЗавершение работы...") 
                break 
 
            user_id, user_role = user 
 
            if user_role == 'admin': 
                admin_menu(db) 
            elif user_role == 'reception': 
                reception_menu(db) 
            elif user_role == 'doctor': 
                doctor_menu(db, user_id) 
            else: 
                print(f" Неизвестная роль: {user_role}") 
 
    except KeyboardInterrupt: 
        print("\n\nПрограмма прервана пользователем.") 
    except Exception as e: 
        print(f"\n Критическая ошибка: {e}") 
    finally: 
        if 'db' in locals(): 
            db.close() 
            print("\nДо свидания!") 

if __name__ == "__main__": 
    main()


