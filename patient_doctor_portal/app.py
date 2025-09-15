from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
import sqlite3
import json
from datetime import datetime, timedelta
import sys
import os
from werkzeug.utils import secure_filename

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.models import DatabaseManager, db
from shared_services.ai_models.predictive_analytics import HospitalPredictiveAnalytics, analytics
from shared_services.medbot_integration import medbot_analyzer
from shared_services.medical_chatbot import medical_chatbot

app = Flask(__name__)
app.secret_key = 'patient_doctor_portal_secret_key_2024'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'uploads'

# Ensure upload folder exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Initialize services
db_manager = DatabaseManager()
analytics_engine = HospitalPredictiveAnalytics()

@app.route('/')
def home():
    if 'user_id' not in session:
        return render_template('home.html')
    
    if session.get('role') == 'patient':
        return redirect(url_for('patient_dashboard'))
    elif session.get('role') in ['doctor', 'nurse']:
        return redirect(url_for('doctor_dashboard'))
    else:
        return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        conn = db_manager.get_connection()
        user = conn.execute('''
            SELECT id, username, password_hash, role, first_name, last_name, is_active
            FROM users 
            WHERE username = ? AND is_active = 1
        ''', (username,)).fetchone()
        
        if user and db_manager.verify_password(password, user[2]):
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['role'] = user[3]
            session['user_name'] = f"{user[4]} {user[5]}"
            
            conn.close()
            flash(f'Welcome, {session["user_name"]}!', 'success')
            
            if user[3] == 'patient':
                return redirect(url_for('patient_dashboard'))
            elif user[3] in ['doctor', 'nurse']:
                return redirect(url_for('doctor_dashboard'))
            else:
                flash('Invalid role for this portal', 'error')
                session.clear()
        else:
            flash('Invalid credentials', 'error')
        
        conn.close()
    
    return render_template('login.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        data = request.form
        
        # Validate required fields
        required_fields = ['username', 'email', 'password', 'first_name', 'last_name', 'phone', 'role']
        if not all(field in data for field in required_fields):
            flash('All fields are required', 'error')
            return render_template('register.html')
        
        conn = db_manager.get_connection()
        
        # Check if username or email already exists
        existing_user = conn.execute('''
            SELECT id FROM users WHERE username = ? OR email = ?
        ''', (data['username'], data['email'])).fetchone()
        
        if existing_user:
            flash('Username or email already exists', 'error')
            conn.close()
            return render_template('register.html')
        
        # Create new user
        password_hash = db_manager.hash_password(data['password'])
        
        try:
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO users (username, email, password_hash, role, first_name, last_name, phone, department, specialization, license_number)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                data['username'],
                data['email'],
                password_hash,
                data['role'],
                data['first_name'],
                data['last_name'],
                data['phone'],
                data.get('department'),
                data.get('specialization'),
                data.get('license_number')
            ))
            
            user_id = cursor.lastrowid
            
            # If registering as patient, create patient record
            if data['role'] == 'patient':
                patient_id = f"P{user_id:03d}"
                cursor.execute('''
                    INSERT INTO patients (user_id, patient_id, date_of_birth, gender, blood_type, emergency_contact, address, status)
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'outpatient')
                ''', (
                    user_id,
                    patient_id,
                    data.get('date_of_birth'),
                    data.get('gender'),
                    data.get('blood_type'),
                    data.get('emergency_contact'),
                    data.get('address')
                ))
            
            conn.commit()
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
            
        except Exception as e:
            conn.rollback()
            flash(f'Registration failed: {str(e)}', 'error')
        finally:
            conn.close()
    
    return render_template('register.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'info')
    return redirect(url_for('home'))

@app.route('/patient/dashboard')
def patient_dashboard():
    if 'user_id' not in session or session.get('role') != 'patient':
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    
    conn = db_manager.get_connection()
    
    # Get patient information
    patient_query = '''
        SELECT p.*, u.first_name, u.last_name, 
               d.first_name as doctor_first_name, d.last_name as doctor_last_name,
               b.bed_number, b.ward
        FROM patients p
        LEFT JOIN users u ON p.user_id = u.id
        LEFT JOIN users d ON p.assigned_doctor_id = d.id
        LEFT JOIN beds b ON p.bed_id = b.id
        WHERE p.user_id = ?
    '''
    
    patient = conn.execute(patient_query, (session['user_id'],)).fetchone()
    
    if not patient:
        flash('Patient record not found', 'error')
        return redirect(url_for('logout'))
    
    # Get recent vital signs
    vitals_query = '''
        SELECT heart_rate, blood_pressure_systolic, blood_pressure_diastolic,
               temperature, oxygen_saturation, respiratory_rate, recorded_at
        FROM vital_signs
        WHERE patient_id = ?
        ORDER BY recorded_at DESC
        LIMIT 10
    '''
    
    vitals = conn.execute(vitals_query, (patient[0],)).fetchall()
    
    # Get upcoming appointments
    appointments_query = '''
        SELECT a.*, u.first_name, u.last_name, u.specialization
        FROM appointments a
        JOIN users u ON a.doctor_id = u.id
        WHERE a.patient_id = ? AND a.appointment_date >= datetime('now')
        ORDER BY a.appointment_date
        LIMIT 5
    '''
    
    appointments = conn.execute(appointments_query, (patient[0],)).fetchall()
    
    # Get recent medical records
    records_query = '''
        SELECT mr.*, u.first_name, u.last_name
        FROM medical_records mr
        JOIN users u ON mr.doctor_id = u.id
        WHERE mr.patient_id = ?
        ORDER BY mr.visit_date DESC
        LIMIT 5
    '''
    
    medical_records = conn.execute(records_query, (patient[0],)).fetchall()
    
    conn.close()
    
    return render_template('patient_dashboard.html',
                         patient=patient,
                         vitals=vitals,
                         appointments=appointments,
                         medical_records=medical_records)

@app.route('/doctor/dashboard')
def doctor_dashboard():
    if 'user_id' not in session or session.get('role') not in ['doctor', 'nurse']:
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    
    conn = db_manager.get_connection()
    
    # Get assigned patients
    patients_query = '''
        SELECT p.id, p.patient_id, u.first_name, u.last_name, p.status, p.admission_date,
               b.bed_number, b.ward, p.gender, p.blood_type
        FROM patients p
        LEFT JOIN users u ON p.user_id = u.id
        LEFT JOIN beds b ON p.bed_id = b.id
        WHERE p.assigned_doctor_id = ? AND p.status IN ('inpatient', 'emergency', 'outpatient')
        ORDER BY 
            CASE p.status 
                WHEN 'emergency' THEN 1 
                WHEN 'inpatient' THEN 2 
                ELSE 3 
            END, p.admission_date DESC
    '''
    
    patients = conn.execute(patients_query, (session['user_id'],)).fetchall()
    
    # Get today's appointments
    appointments_query = '''
        SELECT a.*, p.patient_id, u.first_name, u.last_name
        FROM appointments a
        JOIN patients p ON a.patient_id = p.id
        JOIN users u ON p.user_id = u.id
        WHERE a.doctor_id = ? AND DATE(a.appointment_date) = DATE('now')
        ORDER BY a.appointment_date
    '''
    
    appointments = conn.execute(appointments_query, (session['user_id'],)).fetchall()
    
    # Get recent alerts for assigned patients
    alerts_query = '''
        SELECT a.*, p.patient_id, u.first_name, u.last_name
        FROM alerts a
        JOIN patients p ON a.patient_id = p.id
        JOIN users u ON p.user_id = u.id
        WHERE p.assigned_doctor_id = ? AND a.status = 'active'
        ORDER BY a.created_at DESC
        LIMIT 10
    '''
    
    alerts = conn.execute(alerts_query, (session['user_id'],)).fetchall()
    
    conn.close()
    
    return render_template('doctor_dashboard.html',
                         patients=patients,
                         appointments=appointments,
                         alerts=alerts)

@app.route('/patient/<int:patient_id>')
def patient_detail(patient_id):
    if 'user_id' not in session or session.get('role') not in ['doctor', 'nurse']:
        flash('Access denied', 'error')
        return redirect(url_for('login'))
    
    conn = db_manager.get_connection()
    
    # Get patient details
    patient_query = '''
        SELECT p.*, u.first_name, u.last_name,
               d.first_name as doctor_first_name, d.last_name as doctor_last_name,
               b.bed_number, b.ward
        FROM patients p
        LEFT JOIN users u ON p.user_id = u.id
        LEFT JOIN users d ON p.assigned_doctor_id = d.id
        LEFT JOIN beds b ON p.bed_id = b.id
        WHERE p.id = ?
    '''
    
    patient = conn.execute(patient_query, (patient_id,)).fetchone()
    
    if not patient:
        flash('Patient not found', 'error')
        return redirect(url_for('doctor_dashboard'))
    
    # Get recent vital signs
    vitals_query = '''
        SELECT heart_rate, blood_pressure_systolic, blood_pressure_diastolic,
               temperature, oxygen_saturation, respiratory_rate, recorded_at
        FROM vital_signs
        WHERE patient_id = ?
        ORDER BY recorded_at DESC
        LIMIT 20
    '''
    
    vitals = conn.execute(vitals_query, (patient_id,)).fetchall()
    
    # Get medical records
    records_query = '''
        SELECT mr.*, u.first_name, u.last_name
        FROM medical_records mr
        JOIN users u ON mr.doctor_id = u.id
        WHERE mr.patient_id = ?
        ORDER BY mr.visit_date DESC
    '''
    
    medical_records = conn.execute(records_query, (patient_id,)).fetchall()
    
    # Get AI analysis
    anomaly_analysis = analytics_engine.detect_patient_anomalies(patient_id)
    
    conn.close()
    
    return render_template('patient_detail.html',
                         patient=patient,
                         vitals=vitals,
                         medical_records=medical_records,
                         anomaly_analysis=anomaly_analysis)

@app.route('/add_medical_record', methods=['POST'])
def add_medical_record():
    if 'user_id' not in session or session.get('role') not in ['doctor', 'nurse']:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    
    conn = db_manager.get_connection()
    
    try:
        conn.execute('''
            INSERT INTO medical_records 
            (patient_id, doctor_id, diagnosis, symptoms, treatment, prescribed_medications, vital_signs, notes, priority_level)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['patient_id'],
            session['user_id'],
            data.get('diagnosis', ''),
            data.get('symptoms', ''),
            data.get('treatment', ''),
            data.get('medications', ''),
            data.get('vital_signs', ''),
            data.get('notes', ''),
            data.get('priority', 'green')
        ))
        
        conn.commit()
        return jsonify({'success': True})
        
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/book_appointment', methods=['POST'])
def book_appointment():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    
    conn = db_manager.get_connection()
    
    try:
        # Get patient ID if user is a patient
        if session.get('role') == 'patient':
            patient_record = conn.execute('SELECT id FROM patients WHERE user_id = ?', (session['user_id'],)).fetchone()
            if not patient_record:
                return jsonify({'error': 'Patient record not found'}), 404
            patient_id = patient_record[0]
        else:
            patient_id = data['patient_id']
        
        conn.execute('''
            INSERT INTO appointments 
            (patient_id, doctor_id, appointment_date, appointment_type, notes)
            VALUES (?, ?, ?, ?, ?)
        ''', (
            patient_id,
            data['doctor_id'],
            data['appointment_date'],
            data.get('appointment_type', 'consultation'),
            data.get('notes', '')
        ))
        
        conn.commit()
        return jsonify({'success': True})
        
    except Exception as e:
        conn.rollback()
        return jsonify({'error': str(e)}), 500
    finally:
        conn.close()

@app.route('/api/triage_assessment', methods=['POST'])
def triage_assessment():
    if 'user_id' not in session or session.get('role') not in ['doctor', 'nurse']:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    symptoms = data.get('symptoms', [])
    vital_signs = data.get('vital_signs', {})
    
    # Get AI triage prediction
    triage_result = analytics_engine.triage_priority_prediction(symptoms, vital_signs)
    
    return jsonify(triage_result)

@app.route('/api/doctors')
def get_doctors():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = db_manager.get_connection()
    
    doctors = conn.execute('''
        SELECT id, first_name, last_name, specialization, department
        FROM users
        WHERE role = 'doctor' AND is_active = 1
        ORDER BY first_name, last_name
    ''').fetchall()
    
    conn.close()
    
    doctors_list = [
        {
            'id': doctor[0],
            'name': f"Dr. {doctor[1]} {doctor[2]}",
            'specialization': doctor[3],
            'department': doctor[4]
        }
        for doctor in doctors
    ]
    
    return jsonify(doctors_list)

@app.route('/api/patient_vitals/<int:patient_id>')
def get_patient_vitals(patient_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = db_manager.get_connection()
    
    # Check if user has access to this patient
    if session.get('role') == 'patient':
        patient_record = conn.execute('SELECT id FROM patients WHERE user_id = ? AND id = ?', 
                                    (session['user_id'], patient_id)).fetchone()
        if not patient_record:
            return jsonify({'error': 'Access denied'}), 403
    
    vitals = conn.execute('''
        SELECT heart_rate, blood_pressure_systolic, blood_pressure_diastolic,
               temperature, oxygen_saturation, respiratory_rate, recorded_at
        FROM vital_signs
        WHERE patient_id = ?
        ORDER BY recorded_at DESC
        LIMIT 50
    ''', (patient_id,)).fetchall()
    
    conn.close()
    
    vitals_data = [
        {
            'heart_rate': vital[0],
            'blood_pressure': f"{vital[1]}/{vital[2]}",
            'temperature': vital[3],
            'oxygen_saturation': vital[4],
            'respiratory_rate': vital[5],
            'timestamp': vital[6]
        }
        for vital in vitals
    ]
    
    return jsonify(vitals_data)

@app.route('/analyze_report', methods=['POST'])
def analyze_report():
    if 'user_id' not in session or session.get('role') != 'patient':
        return jsonify({'error': 'Unauthorized'}), 401
    
    if 'report_file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['report_file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if file and file.filename.lower().endswith('.pdf'):
        try:
            # Save uploaded file
            filename = secure_filename(file.filename)
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            filename = f"{timestamp}_{filename}"
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            file.save(filepath)
            
            # Try to analyze with MEDBOT, fallback to simple analysis
            analysis_result = medbot_analyzer.analyze_report(filepath)
            
            # If MEDBOT fails, provide basic analysis
            if 'error' in analysis_result:
                analysis_result = {
                    'summary': 'Report uploaded successfully. Basic analysis: This appears to be a medical document. Please consult with your healthcare provider for detailed interpretation.',
                    'problems': ['MEDBOT analysis service temporarily unavailable', 'Manual review by healthcare provider recommended']
                }
            
            # Clean up uploaded file
            try:
                os.remove(filepath)
            except:
                pass
            
            # Store analysis in database for patient
            if True:  # Always store, even with fallback analysis
                conn = db_manager.get_connection()
                patient_record = conn.execute('SELECT id FROM patients WHERE user_id = ?', (session['user_id'],)).fetchone()
                
                if patient_record:
                    conn.execute('''
                        INSERT INTO medical_records 
                        (patient_id, doctor_id, diagnosis, symptoms, treatment, notes, priority_level, visit_date)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    ''', (
                        patient_record[0],
                        1,  # System analysis
                        'AI Report Analysis',
                        'Automated analysis of uploaded medical report',
                        analysis_result.get('summary', ''),
                        f"AI Analysis Results:\n\nSummary: {analysis_result.get('summary', '')}\n\nIdentified Issues: {'; '.join(analysis_result.get('problems', []))}",
                        'green',
                        datetime.now()
                    ))
                    conn.commit()
                conn.close()
            
            return jsonify(analysis_result)
            
        except Exception as e:
            return jsonify({'error': f'Analysis failed: {str(e)}'}), 500
    
    return jsonify({'error': 'Only PDF files are supported'}), 400

@app.route('/api/chat', methods=['POST'])
def chat_with_bot():
    if 'user_id' not in session or session.get('role') != 'patient':
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    message = data.get('message', '').strip()
    
    if not message:
        return jsonify({'error': 'Message is required'}), 400
    
    # Get chatbot response
    response = medical_chatbot.get_response(message)
    
    return jsonify({
        'response': response,
        'timestamp': datetime.now().isoformat()
    })

@app.route('/api/quick_questions')
def get_quick_questions():
    if 'user_id' not in session or session.get('role') != 'patient':
        return jsonify({'error': 'Unauthorized'}), 401
    
    questions = medical_chatbot.get_quick_questions()
    return jsonify({'questions': questions})

@app.route('/api/recent_medical_reports/<int:patient_id>')
def get_recent_medical_reports(patient_id):
    if 'user_id' not in session or session.get('role') != 'patient':
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = db_manager.get_connection()
    
    # Verify patient access
    patient_record = conn.execute('SELECT id FROM patients WHERE user_id = ? AND id = ?', 
                                (session['user_id'], patient_id)).fetchone()
    if not patient_record:
        return jsonify({'error': 'Access denied'}), 403
    
    # Get recent medical records
    records_query = '''
        SELECT mr.id, mr.diagnosis, mr.visit_date, mr.priority_level,
               u.first_name, u.last_name
        FROM medical_records mr
        JOIN users u ON mr.doctor_id = u.id
        WHERE mr.patient_id = ?
        ORDER BY mr.visit_date DESC
        LIMIT 10
    '''
    
    records = conn.execute(records_query, (patient_id,)).fetchall()
    conn.close()
    
    reports = []
    for record in records:
        reports.append({
            'id': record[0],
            'diagnosis': record[1],
            'visit_date': record[2],
            'priority': record[3],
            'doctor_name': f"{record[4]} {record[5]}"
        })
    
    return jsonify({'reports': reports})

if __name__ == '__main__':
    print("Initializing Patient & Doctor Portal...")
    # Start MEDBOT server for report analysis
    print("Starting MEDBOT server for report analysis...")
    medbot_analyzer.start_medbot_server()
    print("Medical chatbot ready for patient assistance...")
    
    try:
        app.run(debug=True, host='0.0.0.0', port=5001)
    finally:
        # Clean up MEDBOT server on exit
        medbot_analyzer.stop_medbot_server()