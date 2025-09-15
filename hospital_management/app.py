from flask import Flask, render_template, request, jsonify, session, redirect, url_for, flash
import sqlite3
import json
from datetime import datetime, timedelta
import sys
import os

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.models import DatabaseManager, db
from shared_services.ai_models.predictive_analytics import HospitalPredictiveAnalytics, analytics
from shared_services.iot_simulation.iot_simulator import IoTDeviceSimulator, iot_simulator

app = Flask(__name__)
app.secret_key = 'hospital_digital_twin_secret_key_2024'

# Initialize services
db_manager = DatabaseManager()
analytics_engine = HospitalPredictiveAnalytics()
iot_sim = IoTDeviceSimulator()

@app.route('/')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    if session.get('role') not in ['admin', 'doctor', 'nurse']:
        flash('Access denied. Hospital staff only.', 'error')
        return redirect(url_for('login'))
    
    # Get dashboard data
    conn = db_manager.get_connection()
    
    # Current statistics
    stats = {
        'total_patients': conn.execute('SELECT COUNT(*) FROM patients WHERE status IN ("inpatient", "emergency")').fetchone()[0],
        'available_beds': conn.execute('SELECT COUNT(*) FROM beds WHERE status = "available"').fetchone()[0],
        'total_beds': conn.execute('SELECT COUNT(*) FROM beds').fetchone()[0],
        'active_alerts': conn.execute('SELECT COUNT(*) FROM alerts WHERE status = "active"').fetchone()[0],
        'staff_on_duty': conn.execute('SELECT COUNT(*) FROM users WHERE role IN ("doctor", "nurse") AND is_active = 1').fetchone()[0]
    }
    
    # Recent alerts
    alerts_query = '''
        SELECT a.severity, a.message, a.created_at, p.patient_id, u.first_name, u.last_name
        FROM alerts a
        LEFT JOIN patients p ON a.patient_id = p.id
        LEFT JOIN users u ON p.user_id = u.id
        WHERE a.status = 'active'
        ORDER BY a.created_at DESC
        LIMIT 10
    '''
    alerts = conn.execute(alerts_query).fetchall()
    
    # Bed occupancy by ward
    bed_occupancy_query = '''
        SELECT ward, 
               COUNT(*) as total,
               COUNT(CASE WHEN status = 'occupied' THEN 1 END) as occupied
        FROM beds
        GROUP BY ward
    '''
    bed_occupancy = conn.execute(bed_occupancy_query).fetchall()
    
    # Resource status
    resources_query = '''
        SELECT name, current_stock, minimum_threshold, maximum_capacity, unit,
               CASE 
                   WHEN current_stock <= minimum_threshold THEN 'critical'
                   WHEN current_stock <= minimum_threshold * 2 THEN 'low'
                   ELSE 'normal'
               END as status
        FROM resources
        ORDER BY 
            CASE 
                WHEN current_stock <= minimum_threshold THEN 1
                WHEN current_stock <= minimum_threshold * 2 THEN 2
                ELSE 3
            END, name
    '''
    resources = conn.execute(resources_query).fetchall()
    
    conn.close()
    
    return render_template('dashboard.html', 
                         stats=stats, 
                         alerts=alerts, 
                         bed_occupancy=bed_occupancy,
                         resources=resources,
                         user_name=session.get('user_name'),
                         user_role=session.get('role'))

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
            if user[3] in ['admin', 'doctor', 'nurse']:  # Hospital staff only
                session['user_id'] = user[0]
                session['username'] = user[1]
                session['role'] = user[3]
                session['user_name'] = f"{user[4]} {user[5]}"
                
                conn.close()
                flash(f'Welcome, {session["user_name"]}!', 'success')
                return redirect(url_for('dashboard'))
            else:
                flash('Access denied. Hospital staff only.', 'error')
        else:
            flash('Invalid credentials', 'error')
        
        conn.close()
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('Logged out successfully', 'info')
    return redirect(url_for('login'))

@app.route('/patients')
def patients():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = db_manager.get_connection()
    
    # Get patients with their assigned doctors and bed info
    patients_query = '''
        SELECT p.id, p.patient_id, u.first_name, u.last_name, p.status, p.admission_date,
               d.first_name as doctor_first_name, d.last_name as doctor_last_name,
               b.bed_number, b.ward, p.gender, p.blood_type
        FROM patients p
        LEFT JOIN users u ON p.user_id = u.id
        LEFT JOIN users d ON p.assigned_doctor_id = d.id
        LEFT JOIN beds b ON p.bed_id = b.id
        WHERE p.status IN ('inpatient', 'emergency', 'outpatient')
        ORDER BY 
            CASE p.status 
                WHEN 'emergency' THEN 1 
                WHEN 'inpatient' THEN 2 
                ELSE 3 
            END, p.admission_date DESC
    '''
    
    patients_data = conn.execute(patients_query).fetchall()
    conn.close()
    
    return render_template('patients.html', patients=patients_data)

@app.route('/patient/<int:patient_id>')
def patient_detail(patient_id):
    if 'user_id' not in session:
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
        return redirect(url_for('patients'))
    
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
        LIMIT 10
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

@app.route('/resources')
def resources():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = db_manager.get_connection()
    
    resources_query = '''
        SELECT *, 
               CASE 
                   WHEN current_stock <= minimum_threshold THEN 'critical'
                   WHEN current_stock <= minimum_threshold * 2 THEN 'low'
                   ELSE 'normal'
               END as status,
               ROUND((current_stock * 1.0 / maximum_capacity) * 100, 1) as fill_percentage
        FROM resources
        ORDER BY 
            CASE 
                WHEN current_stock <= minimum_threshold THEN 1
                WHEN current_stock <= minimum_threshold * 2 THEN 2
                ELSE 3
            END, name
    '''
    
    resources_data = conn.execute(resources_query).fetchall()
    conn.close()
    
    return render_template('resources.html', resources=resources_data)

@app.route('/predictions')
def predictions():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    # Get bed occupancy predictions
    bed_predictions = analytics_engine.predict_bed_occupancy(7)
    
    # Get resource predictions for key resources
    resource_predictions = {}
    key_resources = ['Oxygen Tanks', 'Surgical Masks', 'Paracetamol', 'Blood Bags O+']
    
    for resource in key_resources:
        try:
            prediction = analytics_engine.predict_resource_consumption(resource, 7)
            if 'error' not in prediction:
                resource_predictions[resource] = prediction
        except Exception as e:
            print(f"Error predicting {resource}: {e}")
    
    return render_template('predictions.html', 
                         bed_predictions=bed_predictions,
                         resource_predictions=resource_predictions)

@app.route('/alerts')
def alerts():
    if 'user_id' not in session:
        return redirect(url_for('login'))
    
    conn = db_manager.get_connection()
    
    alerts_query = '''
        SELECT a.*, p.patient_id, u.first_name, u.last_name, r.name as resource_name
        FROM alerts a
        LEFT JOIN patients p ON a.patient_id = p.id
        LEFT JOIN users u ON p.user_id = u.id
        LEFT JOIN resources r ON a.resource_id = r.id
        ORDER BY a.created_at DESC
        LIMIT 50
    '''
    
    alerts_data = conn.execute(alerts_query).fetchall()
    conn.close()
    
    return render_template('alerts.html', alerts=alerts_data)

@app.route('/api/acknowledge_alert/<int:alert_id>', methods=['POST'])
def acknowledge_alert(alert_id):
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = db_manager.get_connection()
    conn.execute('''
        UPDATE alerts 
        SET status = 'acknowledged' 
        WHERE id = ?
    ''', (alert_id,))
    conn.commit()
    conn.close()
    
    return jsonify({'success': True})

@app.route('/api/triage', methods=['POST'])
def triage_assessment():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    symptoms = data.get('symptoms', [])
    vital_signs = data.get('vital_signs', {})
    
    # Get AI triage prediction
    triage_result = analytics_engine.triage_priority_prediction(symptoms, vital_signs)
    
    return jsonify(triage_result)

@app.route('/api/iot_status')
def iot_status():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    status = iot_sim.get_device_status()
    return jsonify(status)

@app.route('/api/start_iot', methods=['POST'])
def start_iot():
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 401
    
    iot_sim.start_simulation()
    return jsonify({'success': True, 'message': 'IoT simulation started'})

@app.route('/api/stop_iot', methods=['POST'])
def stop_iot():
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 401
    
    iot_sim.stop_simulation()
    return jsonify({'success': True, 'message': 'IoT simulation stopped'})

@app.route('/api/simulate_emergency', methods=['POST'])
def simulate_emergency():
    if 'user_id' not in session or session.get('role') != 'admin':
        return jsonify({'error': 'Unauthorized'}), 401
    
    data = request.get_json()
    patient_id = data.get('patient_id')
    event_type = data.get('event_type', 'cardiac')
    
    success = iot_sim.simulate_emergency_event(patient_id, event_type)
    
    if success:
        return jsonify({'success': True, 'message': f'Emergency event simulated for patient {patient_id}'})
    else:
        return jsonify({'error': 'Patient not found or not monitored'})

@app.route('/api/dashboard_data')
def dashboard_data():
    if 'user_id' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    conn = db_manager.get_connection()
    
    # Real-time statistics
    stats = {
        'timestamp': datetime.now().isoformat(),
        'total_patients': conn.execute('SELECT COUNT(*) FROM patients WHERE status IN ("inpatient", "emergency")').fetchone()[0],
        'available_beds': conn.execute('SELECT COUNT(*) FROM beds WHERE status = "available"').fetchone()[0],
        'active_alerts': conn.execute('SELECT COUNT(*) FROM alerts WHERE status = "active"').fetchone()[0],
        'critical_alerts': conn.execute('SELECT COUNT(*) FROM alerts WHERE status = "active" AND severity = "critical"').fetchone()[0]
    }
    
    conn.close()
    return jsonify(stats)

if __name__ == '__main__':
    # Initialize database and start IoT simulation
    print("Initializing Hospital Management System...")
    print("Database initialized successfully")
    
    # Start IoT simulation automatically
    iot_sim.start_simulation()
    
    app.run(debug=True, host='0.0.0.0', port=5000)