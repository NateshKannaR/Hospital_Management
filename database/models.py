import sqlite3
from datetime import datetime, timedelta
import json
from typing import Optional, List, Dict
import hashlib

class DatabaseManager:
    def __init__(self, db_path: str = "hospital_digital_twin.db"):
        self.db_path = db_path
        self.init_database()
    
    def get_connection(self):
        return sqlite3.connect(self.db_path)
    
    def init_database(self):
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Users table (doctors, nurses, admins, patients)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username VARCHAR(50) UNIQUE NOT NULL,
                email VARCHAR(100) UNIQUE NOT NULL,
                password_hash VARCHAR(255) NOT NULL,
                role VARCHAR(20) NOT NULL CHECK (role IN ('admin', 'doctor', 'nurse', 'patient')),
                first_name VARCHAR(50) NOT NULL,
                last_name VARCHAR(50) NOT NULL,
                phone VARCHAR(15),
                department VARCHAR(50),
                specialization VARCHAR(100),
                license_number VARCHAR(50),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                is_active BOOLEAN DEFAULT 1
            )
        ''')
        
        # Patients table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS patients (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                patient_id VARCHAR(20) UNIQUE NOT NULL,
                date_of_birth DATE NOT NULL,
                gender VARCHAR(10) NOT NULL,
                blood_type VARCHAR(5),
                emergency_contact VARCHAR(15),
                address TEXT,
                insurance_info TEXT,
                medical_history TEXT,
                allergies TEXT,
                current_medications TEXT,
                admission_date TIMESTAMP,
                discharge_date TIMESTAMP,
                status VARCHAR(20) DEFAULT 'outpatient' CHECK (status IN ('inpatient', 'outpatient', 'emergency', 'discharged')),
                assigned_doctor_id INTEGER,
                bed_id INTEGER,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (assigned_doctor_id) REFERENCES users(id),
                FOREIGN KEY (bed_id) REFERENCES beds(id)
            )
        ''')
        
        # Beds table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS beds (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bed_number VARCHAR(10) UNIQUE NOT NULL,
                ward VARCHAR(50) NOT NULL,
                bed_type VARCHAR(20) NOT NULL CHECK (bed_type IN ('general', 'icu', 'emergency', 'maternity', 'pediatric')),
                status VARCHAR(20) DEFAULT 'available' CHECK (status IN ('available', 'occupied', 'maintenance', 'reserved')),
                patient_id INTEGER,
                oxygen_level REAL DEFAULT 0,
                ventilator_connected BOOLEAN DEFAULT 0,
                last_cleaned TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES patients(id)
            )
        ''')
        
        # Medical records table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS medical_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                doctor_id INTEGER NOT NULL,
                visit_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                diagnosis TEXT,
                symptoms TEXT,
                treatment TEXT,
                prescribed_medications TEXT,
                vital_signs TEXT,
                notes TEXT,
                follow_up_date DATE,
                priority_level VARCHAR(10) DEFAULT 'green' CHECK (priority_level IN ('red', 'yellow', 'green')),
                FOREIGN KEY (patient_id) REFERENCES patients(id),
                FOREIGN KEY (doctor_id) REFERENCES users(id)
            )
        ''')
        
        # Vital signs table (IoT data)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS vital_signs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                heart_rate INTEGER,
                blood_pressure_systolic INTEGER,
                blood_pressure_diastolic INTEGER,
                temperature REAL,
                oxygen_saturation REAL,
                respiratory_rate INTEGER,
                recorded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                device_id VARCHAR(50),
                alert_triggered BOOLEAN DEFAULT 0,
                FOREIGN KEY (patient_id) REFERENCES patients(id)
            )
        ''')
        
        # Resources table (medicines, equipment, supplies)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS resources (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name VARCHAR(100) NOT NULL,
                category VARCHAR(50) NOT NULL,
                current_stock INTEGER NOT NULL DEFAULT 0,
                minimum_threshold INTEGER NOT NULL DEFAULT 10,
                maximum_capacity INTEGER NOT NULL DEFAULT 1000,
                unit VARCHAR(20) NOT NULL,
                cost_per_unit REAL DEFAULT 0,
                supplier VARCHAR(100),
                expiry_date DATE,
                location VARCHAR(100),
                last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Staff schedules table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS staff_schedules (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                staff_id INTEGER NOT NULL,
                shift_date DATE NOT NULL,
                shift_start TIME NOT NULL,
                shift_end TIME NOT NULL,
                department VARCHAR(50),
                status VARCHAR(20) DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'active', 'completed', 'cancelled')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (staff_id) REFERENCES users(id)
            )
        ''')
        
        # Alerts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_type VARCHAR(50) NOT NULL,
                severity VARCHAR(10) NOT NULL CHECK (severity IN ('low', 'medium', 'high', 'critical')),
                message TEXT NOT NULL,
                patient_id INTEGER,
                resource_id INTEGER,
                triggered_by VARCHAR(100),
                status VARCHAR(20) DEFAULT 'active' CHECK (status IN ('active', 'acknowledged', 'resolved')),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved_at TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES patients(id),
                FOREIGN KEY (resource_id) REFERENCES resources(id)
            )
        ''')
        
        # Appointments table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS appointments (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_id INTEGER NOT NULL,
                doctor_id INTEGER NOT NULL,
                appointment_date TIMESTAMP NOT NULL,
                duration_minutes INTEGER DEFAULT 30,
                appointment_type VARCHAR(50) NOT NULL,
                status VARCHAR(20) DEFAULT 'scheduled' CHECK (status IN ('scheduled', 'confirmed', 'completed', 'cancelled', 'no_show')),
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (patient_id) REFERENCES patients(id),
                FOREIGN KEY (doctor_id) REFERENCES users(id)
            )
        ''')
        
        # Predictions table (AI forecasts)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prediction_type VARCHAR(50) NOT NULL,
                target_resource VARCHAR(100),
                predicted_value REAL NOT NULL,
                confidence_score REAL,
                prediction_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                target_date TIMESTAMP NOT NULL,
                model_version VARCHAR(20),
                actual_value REAL,
                accuracy_score REAL
            )
        ''')
        
        conn.commit()
        conn.close()
        self.populate_sample_data()
    
    def populate_sample_data(self):
        """Populate database with realistic sample data"""
        conn = self.get_connection()
        cursor = conn.cursor()
        
        # Check if data already exists
        cursor.execute("SELECT COUNT(*) FROM users")
        if cursor.fetchone()[0] > 0:
            conn.close()
            return
        
        # Sample users
        users_data = [
            ('admin', 'admin@brainlowhostipal.com', self.hash_password('admin123'), 'admin', 'John', 'Smith', '555-0001', 'Administration', 'BrainLow Hostipal Management', 'ADM001'),
            ('dr_johnson', 'johnson@brainlowhostipal.com', self.hash_password('doc123'), 'doctor', 'Sarah', 'Johnson', '555-0002', 'Cardiology', 'Cardiologist', 'MD12345'),
            ('dr_williams', 'williams@brainlowhostipal.com', self.hash_password('doc123'), 'doctor', 'Michael', 'Williams', '555-0003', 'Emergency', 'Emergency Medicine', 'MD12346'),
            ('nurse_brown', 'brown@brainlowhostipal.com', self.hash_password('nurse123'), 'nurse', 'Emily', 'Brown', '555-0004', 'ICU', 'Critical Care', 'RN001'),
            ('patient_doe', 'doe@email.com', self.hash_password('patient123'), 'patient', 'Jane', 'Doe', '555-0005', None, None, None),
            ('patient_smith', 'smith@email.com', self.hash_password('patient123'), 'patient', 'Robert', 'Smith', '555-0006', None, None, None)
        ]
        
        cursor.executemany('''
            INSERT INTO users (username, email, password_hash, role, first_name, last_name, phone, department, specialization, license_number)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', users_data)
        
        # Sample beds
        beds_data = []
        for i in range(1, 51):  # 50 beds
            ward = 'ICU' if i <= 10 else 'General' if i <= 30 else 'Emergency' if i <= 40 else 'Maternity'
            bed_type = 'icu' if ward == 'ICU' else 'emergency' if ward == 'Emergency' else 'maternity' if ward == 'Maternity' else 'general'
            status = 'occupied' if i % 3 == 0 else 'available'
            beds_data.append((f'B{i:03d}', ward, bed_type, status, 21.0 if ward == 'ICU' else 0, 1 if ward == 'ICU' and i % 2 == 0 else 0))
        
        cursor.executemany('''
            INSERT INTO beds (bed_number, ward, bed_type, status, oxygen_level, ventilator_connected)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', beds_data)
        
        # Sample patients
        patients_data = [
            (5, 'P001', '1985-03-15', 'Female', 'O+', '555-1001', '123 Main St', 'Insurance A', 'Hypertension', 'Penicillin', 'Lisinopril', datetime.now(), None, 'inpatient', 2, 1),
            (6, 'P002', '1978-07-22', 'Male', 'A+', '555-1002', '456 Oak Ave', 'Insurance B', 'Diabetes', 'None', 'Metformin', datetime.now(), None, 'inpatient', 3, 2)
        ]
        
        cursor.executemany('''
            INSERT INTO patients (user_id, patient_id, date_of_birth, gender, blood_type, emergency_contact, address, insurance_info, medical_history, allergies, current_medications, admission_date, discharge_date, status, assigned_doctor_id, bed_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', patients_data)
        
        # Sample resources
        resources_data = [
            ('Oxygen Tanks', 'Medical Gas', 45, 10, 100, 'units', 25.50, 'MedSupply Co', '2025-12-31', 'Storage Room A'),
            ('Ventilators', 'Equipment', 8, 2, 15, 'units', 15000.00, 'MedTech Inc', None, 'ICU'),
            ('Paracetamol', 'Medication', 500, 50, 1000, 'tablets', 0.05, 'PharmaCorp', '2025-06-30', 'Pharmacy'),
            ('Surgical Masks', 'PPE', 200, 100, 5000, 'pieces', 0.25, 'SafetyFirst', '2024-12-31', 'Supply Room'),
            ('Blood Bags O+', 'Blood Products', 15, 5, 50, 'units', 150.00, 'Blood Bank', '2024-02-28', 'Blood Bank')
        ]
        
        cursor.executemany('''
            INSERT INTO resources (name, category, current_stock, minimum_threshold, maximum_capacity, unit, cost_per_unit, supplier, expiry_date, location)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', resources_data)
        
        # Sample vital signs
        import random
        vital_signs_data = []
        for patient_id in [1, 2]:
            for i in range(24):  # 24 hours of data
                timestamp = datetime.now() - timedelta(hours=23-i)
                vital_signs_data.append((
                    patient_id,
                    random.randint(60, 100),  # heart_rate
                    random.randint(110, 140),  # bp_systolic
                    random.randint(70, 90),   # bp_diastolic
                    round(random.uniform(36.0, 38.5), 1),  # temperature
                    round(random.uniform(95.0, 100.0), 1),  # oxygen_saturation
                    random.randint(12, 20),   # respiratory_rate
                    timestamp,
                    f'IOT_DEVICE_{patient_id}',
                    0
                ))
        
        cursor.executemany('''
            INSERT INTO vital_signs (patient_id, heart_rate, blood_pressure_systolic, blood_pressure_diastolic, temperature, oxygen_saturation, respiratory_rate, recorded_at, device_id, alert_triggered)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', vital_signs_data)
        
        conn.commit()
        conn.close()
    
    def hash_password(self, password: str) -> str:
        return hashlib.sha256(password.encode()).hexdigest()
    
    def verify_password(self, password: str, hash: str) -> bool:
        return self.hash_password(password) == hash

# Initialize database
db = DatabaseManager()