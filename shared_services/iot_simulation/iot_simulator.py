import random
import time
import threading
from datetime import datetime, timedelta
import sqlite3
import json
from typing import Dict, List
import logging

class IoTDeviceSimulator:
    def __init__(self, db_path: str = "hospital_digital_twin.db"):
        self.db_path = db_path
        self.running = False
        self.devices = {}
        self.simulation_thread = None
        
    def get_connection(self):
        return sqlite3.connect(self.db_path)
    
    def start_simulation(self):
        """Start IoT device simulation"""
        if self.running:
            return
        
        self.running = True
        self.initialize_devices()
        self.simulation_thread = threading.Thread(target=self._simulation_loop)
        self.simulation_thread.daemon = True
        self.simulation_thread.start()
        print("IoT Simulation started...")
    
    def stop_simulation(self):
        """Stop IoT device simulation"""
        self.running = False
        if self.simulation_thread:
            self.simulation_thread.join()
        print("IoT Simulation stopped...")
    
    def initialize_devices(self):
        """Initialize virtual IoT devices for active patients"""
        conn = self.get_connection()
        
        # Get active patients
        query = '''
            SELECT p.id, p.patient_id, u.first_name, u.last_name, p.status, p.bed_id
            FROM patients p
            JOIN users u ON p.user_id = u.id
            WHERE p.status IN ('inpatient', 'emergency')
        '''
        
        patients = conn.execute(query).fetchall()
        
        for patient in patients:
            patient_id, patient_code, first_name, last_name, status, bed_id = patient
            
            device_id = f"IOT_DEVICE_{patient_id}"
            self.devices[device_id] = {
                'patient_id': patient_id,
                'patient_code': patient_code,
                'patient_name': f"{first_name} {last_name}",
                'status': status,
                'bed_id': bed_id,
                'last_reading': datetime.now(),
                'baseline_vitals': self.generate_baseline_vitals(status),
                'trend': 'stable'  # stable, improving, deteriorating
            }
        
        conn.close()
        print(f"Initialized {len(self.devices)} IoT devices")
    
    def generate_baseline_vitals(self, patient_status: str) -> Dict:
        """Generate baseline vital signs based on patient status"""
        if patient_status == 'emergency':
            # Emergency patients may have more unstable vitals
            return {
                'heart_rate': random.randint(80, 120),
                'bp_systolic': random.randint(120, 160),
                'bp_diastolic': random.randint(80, 100),
                'temperature': round(random.uniform(37.0, 39.0), 1),
                'oxygen_saturation': round(random.uniform(92.0, 98.0), 1),
                'respiratory_rate': random.randint(16, 24)
            }
        else:
            # Regular inpatients have more stable vitals
            return {
                'heart_rate': random.randint(60, 90),
                'bp_systolic': random.randint(110, 130),
                'bp_diastolic': random.randint(70, 85),
                'temperature': round(random.uniform(36.5, 37.5), 1),
                'oxygen_saturation': round(random.uniform(96.0, 100.0), 1),
                'respiratory_rate': random.randint(12, 18)
            }
    
    def _simulation_loop(self):
        """Main simulation loop"""
        while self.running:
            try:
                for device_id, device_info in self.devices.items():
                    # Generate new vital signs reading
                    vitals = self.generate_realistic_vitals(device_info)
                    
                    # Store in database
                    self.store_vital_signs(device_info['patient_id'], vitals, device_id)
                    
                    # Check for alerts
                    self.check_and_create_alerts(device_info['patient_id'], vitals)
                    
                    # Update device trend
                    self.update_device_trend(device_id, vitals)
                
                # Sleep for 30 seconds before next reading
                time.sleep(30)
                
            except Exception as e:
                print(f"Error in IoT simulation: {e}")
                time.sleep(5)
    
    def generate_realistic_vitals(self, device_info: Dict) -> Dict:
        """Generate realistic vital signs with trends and variations"""
        baseline = device_info['baseline_vitals']
        trend = device_info['trend']
        
        # Apply trend modifications
        trend_factor = 1.0
        if trend == 'improving':
            trend_factor = 0.95  # Slight improvement
        elif trend == 'deteriorating':
            trend_factor = 1.05  # Slight deterioration
        
        # Add realistic variations
        vitals = {}
        
        # Heart rate with natural variation
        hr_variation = random.uniform(-10, 10)
        vitals['heart_rate'] = max(40, min(180, int(baseline['heart_rate'] + hr_variation * trend_factor)))
        
        # Blood pressure
        bp_sys_variation = random.uniform(-15, 15)
        bp_dia_variation = random.uniform(-10, 10)
        vitals['blood_pressure_systolic'] = max(80, min(200, int(baseline['bp_systolic'] + bp_sys_variation * trend_factor)))
        vitals['blood_pressure_diastolic'] = max(50, min(120, int(baseline['bp_diastolic'] + bp_dia_variation * trend_factor)))
        
        # Temperature
        temp_variation = random.uniform(-0.5, 0.5)
        vitals['temperature'] = round(max(35.0, min(42.0, baseline['temperature'] + temp_variation * trend_factor)), 1)
        
        # Oxygen saturation
        o2_variation = random.uniform(-2.0, 1.0)
        vitals['oxygen_saturation'] = round(max(80.0, min(100.0, baseline['oxygen_saturation'] + o2_variation / trend_factor)), 1)
        
        # Respiratory rate
        rr_variation = random.uniform(-3, 3)
        vitals['respiratory_rate'] = max(8, min(40, int(baseline['respiratory_rate'] + rr_variation * trend_factor)))
        
        return vitals
    
    def store_vital_signs(self, patient_id: int, vitals: Dict, device_id: str):
        """Store vital signs in database"""
        conn = self.get_connection()
        
        query = '''
            INSERT INTO vital_signs 
            (patient_id, heart_rate, blood_pressure_systolic, blood_pressure_diastolic, 
             temperature, oxygen_saturation, respiratory_rate, device_id, recorded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        '''
        
        conn.execute(query, (
            patient_id,
            vitals['heart_rate'],
            vitals['blood_pressure_systolic'],
            vitals['blood_pressure_diastolic'],
            vitals['temperature'],
            vitals['oxygen_saturation'],
            vitals['respiratory_rate'],
            device_id,
            datetime.now()
        ))
        
        conn.commit()
        conn.close()
    
    def check_and_create_alerts(self, patient_id: int, vitals: Dict):
        """Check vital signs and create alerts if necessary"""
        alerts = []
        
        # Critical thresholds
        if vitals['heart_rate'] > 120 or vitals['heart_rate'] < 50:
            alerts.append({
                'type': 'vital_signs_critical',
                'severity': 'critical',
                'message': f"Critical heart rate: {vitals['heart_rate']} bpm"
            })
        
        if vitals['oxygen_saturation'] < 90:
            alerts.append({
                'type': 'vital_signs_critical',
                'severity': 'critical',
                'message': f"Critical oxygen saturation: {vitals['oxygen_saturation']}%"
            })
        
        if vitals['temperature'] > 39.0 or vitals['temperature'] < 35.5:
            alerts.append({
                'type': 'vital_signs_abnormal',
                'severity': 'high',
                'message': f"Abnormal temperature: {vitals['temperature']}°C"
            })
        
        if vitals['blood_pressure_systolic'] > 160 or vitals['blood_pressure_systolic'] < 90:
            alerts.append({
                'type': 'vital_signs_abnormal',
                'severity': 'medium',
                'message': f"Abnormal blood pressure: {vitals['blood_pressure_systolic']}/{vitals['blood_pressure_diastolic']} mmHg"
            })
        
        # Store alerts in database
        if alerts:
            conn = self.get_connection()
            for alert in alerts:
                query = '''
                    INSERT INTO alerts (alert_type, severity, message, patient_id, triggered_by, status)
                    VALUES (?, ?, ?, ?, ?, 'active')
                '''
                conn.execute(query, (
                    alert['type'],
                    alert['severity'],
                    alert['message'],
                    patient_id,
                    'IoT_Monitor'
                ))
            conn.commit()
            conn.close()
    
    def update_device_trend(self, device_id: str, vitals: Dict):
        """Update device trend based on vital signs patterns"""
        if device_id not in self.devices:
            return
        
        device = self.devices[device_id]
        
        # Simple trend analysis based on vital signs
        critical_count = 0
        
        if vitals['heart_rate'] > 100 or vitals['heart_rate'] < 60:
            critical_count += 1
        if vitals['oxygen_saturation'] < 95:
            critical_count += 1
        if vitals['temperature'] > 38.0:
            critical_count += 1
        if vitals['blood_pressure_systolic'] > 140:
            critical_count += 1
        
        # Update trend
        if critical_count >= 2:
            device['trend'] = 'deteriorating'
        elif critical_count == 0:
            device['trend'] = 'improving'
        else:
            device['trend'] = 'stable'
        
        # Occasionally change baseline for realism
        if random.random() < 0.1:  # 10% chance
            device['baseline_vitals'] = self.generate_baseline_vitals(device['status'])
    
    def get_device_status(self) -> Dict:
        """Get current status of all IoT devices"""
        return {
            'running': self.running,
            'device_count': len(self.devices),
            'devices': {
                device_id: {
                    'patient_name': info['patient_name'],
                    'patient_code': info['patient_code'],
                    'status': info['status'],
                    'trend': info['trend'],
                    'last_reading': info['last_reading'].isoformat()
                }
                for device_id, info in self.devices.items()
            }
        }
    
    def simulate_emergency_event(self, patient_id: int, event_type: str = 'cardiac'):
        """Simulate an emergency event for testing"""
        device_id = f"IOT_DEVICE_{patient_id}"
        
        if device_id not in self.devices:
            return False
        
        device = self.devices[device_id]
        
        # Modify baseline vitals to simulate emergency
        if event_type == 'cardiac':
            device['baseline_vitals']['heart_rate'] = random.randint(140, 180)
            device['baseline_vitals']['bp_systolic'] = random.randint(160, 200)
            device['trend'] = 'deteriorating'
        elif event_type == 'respiratory':
            device['baseline_vitals']['oxygen_saturation'] = random.uniform(85.0, 92.0)
            device['baseline_vitals']['respiratory_rate'] = random.randint(25, 35)
            device['trend'] = 'deteriorating'
        elif event_type == 'fever':
            device['baseline_vitals']['temperature'] = random.uniform(39.0, 40.5)
            device['baseline_vitals']['heart_rate'] = random.randint(100, 130)
            device['trend'] = 'deteriorating'
        
        print(f"Emergency event '{event_type}' simulated for patient {patient_id}")
        return True

# Global IoT simulator instance
iot_simulator = IoTDeviceSimulator()