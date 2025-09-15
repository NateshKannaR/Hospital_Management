import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import sqlite3
from typing import Dict, List, Tuple
import json
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

class HospitalPredictiveAnalytics:
    def __init__(self, db_path: str = "hospital_digital_twin.db"):
        self.db_path = db_path
        self.scaler = StandardScaler()
    
    def get_connection(self):
        return sqlite3.connect(self.db_path)
    
    def predict_bed_occupancy(self, days_ahead: int = 7) -> Dict:
        """Predict bed occupancy for next N days"""
        conn = self.get_connection()
        
        # Get historical bed occupancy data
        query = '''
            SELECT DATE(admission_date) as date, COUNT(*) as admissions,
                   COUNT(CASE WHEN discharge_date IS NOT NULL THEN 1 END) as discharges
            FROM patients 
            WHERE admission_date >= date('now', '-30 days')
            GROUP BY DATE(admission_date)
            ORDER BY date
        '''
        
        df = pd.read_sql_query(query, conn)
        
        if len(df) < 7:
            # Not enough data, use current occupancy as baseline
            current_occupied = self.get_current_bed_occupancy()
            predictions = []
            for i in range(days_ahead):
                future_date = datetime.now() + timedelta(days=i+1)
                # Simple trend: slight increase during weekdays
                weekday_factor = 1.1 if future_date.weekday() < 5 else 0.9
                predicted_occupancy = int(current_occupied['occupied'] * weekday_factor)
                predictions.append({
                    'date': future_date.strftime('%Y-%m-%d'),
                    'predicted_occupancy': min(predicted_occupancy, current_occupied['total']),
                    'confidence': 0.7
                })
            
            conn.close()
            return {
                'predictions': predictions,
                'current_occupancy': current_occupied,
                'model': 'baseline_trend'
            }
        
        # Simple moving average prediction
        df['net_change'] = df['admissions'] - df['discharges']
        avg_change = df['net_change'].rolling(window=7).mean().iloc[-1]
        
        current_occupied = self.get_current_bed_occupancy()
        predictions = []
        
        for i in range(days_ahead):
            future_date = datetime.now() + timedelta(days=i+1)
            # Apply seasonal factors
            weekday_factor = 1.2 if future_date.weekday() < 5 else 0.8
            predicted_change = avg_change * weekday_factor
            
            if i == 0:
                predicted_occupancy = current_occupied['occupied'] + predicted_change
            else:
                predicted_occupancy = predictions[i-1]['predicted_occupancy'] + predicted_change
            
            predicted_occupancy = max(0, min(predicted_occupancy, current_occupied['total']))
            
            predictions.append({
                'date': future_date.strftime('%Y-%m-%d'),
                'predicted_occupancy': int(predicted_occupancy),
                'confidence': max(0.5, 0.9 - i * 0.1)
            })
        
        conn.close()
        return {
            'predictions': predictions,
            'current_occupancy': current_occupied,
            'model': 'moving_average'
        }
    
    def predict_resource_consumption(self, resource_name: str, days_ahead: int = 7) -> Dict:
        """Predict resource consumption and potential shortages"""
        conn = self.get_connection()
        
        # Get current resource info
        query = '''
            SELECT current_stock, minimum_threshold, maximum_capacity, unit
            FROM resources 
            WHERE name = ?
        '''
        
        resource_info = conn.execute(query, (resource_name,)).fetchone()
        
        if not resource_info:
            conn.close()
            return {'error': f'Resource {resource_name} not found'}
        
        current_stock, min_threshold, max_capacity, unit = resource_info
        
        # Simulate consumption based on patient load and resource type
        current_patients = conn.execute('SELECT COUNT(*) FROM patients WHERE status = "inpatient"').fetchone()[0]
        
        # Base consumption rates per patient per day
        consumption_rates = {
            'Oxygen Tanks': 0.5,
            'Surgical Masks': 3.0,
            'Paracetamol': 2.0,
            'Blood Bags O+': 0.1,
            'Ventilators': 0.0  # Equipment doesn't get consumed
        }
        
        daily_consumption = consumption_rates.get(resource_name, 1.0) * current_patients
        
        predictions = []
        remaining_stock = current_stock
        
        for i in range(days_ahead):
            future_date = datetime.now() + timedelta(days=i+1)
            
            # Add some randomness and seasonal factors
            weekday_factor = 1.1 if future_date.weekday() < 5 else 0.9
            random_factor = np.random.uniform(0.8, 1.2)
            
            predicted_consumption = daily_consumption * weekday_factor * random_factor
            remaining_stock -= predicted_consumption
            
            shortage_risk = 'low'
            if remaining_stock <= min_threshold:
                shortage_risk = 'critical'
            elif remaining_stock <= min_threshold * 2:
                shortage_risk = 'high'
            elif remaining_stock <= min_threshold * 3:
                shortage_risk = 'medium'
            
            predictions.append({
                'date': future_date.strftime('%Y-%m-%d'),
                'predicted_stock': max(0, int(remaining_stock)),
                'predicted_consumption': round(predicted_consumption, 2),
                'shortage_risk': shortage_risk,
                'days_until_shortage': max(0, int(remaining_stock / daily_consumption)) if daily_consumption > 0 else 999
            })
        
        conn.close()
        return {
            'resource_name': resource_name,
            'current_stock': current_stock,
            'unit': unit,
            'predictions': predictions,
            'recommendation': self.generate_resource_recommendation(predictions, min_threshold)
        }
    
    def detect_patient_anomalies(self, patient_id: int) -> Dict:
        """Detect anomalies in patient vital signs using AI"""
        conn = self.get_connection()
        
        # Get recent vital signs
        query = '''
            SELECT heart_rate, blood_pressure_systolic, blood_pressure_diastolic,
                   temperature, oxygen_saturation, respiratory_rate, recorded_at
            FROM vital_signs 
            WHERE patient_id = ? AND recorded_at >= datetime('now', '-24 hours')
            ORDER BY recorded_at DESC
        '''
        
        df = pd.read_sql_query(query, conn, params=(patient_id,))
        
        if len(df) < 5:
            conn.close()
            return {'error': 'Insufficient data for anomaly detection'}
        
        # Prepare features for anomaly detection
        features = ['heart_rate', 'blood_pressure_systolic', 'blood_pressure_diastolic',
                   'temperature', 'oxygen_saturation', 'respiratory_rate']
        
        X = df[features].fillna(df[features].mean())
        
        # Use Isolation Forest for anomaly detection
        iso_forest = IsolationForest(contamination=0.1, random_state=42)
        anomalies = iso_forest.fit_predict(X)
        
        # Get patient info
        patient_query = '''
            SELECT p.patient_id, u.first_name, u.last_name, p.status,
                   d.first_name as doctor_first_name, d.last_name as doctor_last_name
            FROM patients p
            LEFT JOIN users u ON p.user_id = u.id
            LEFT JOIN users d ON p.assigned_doctor_id = d.id
            WHERE p.id = ?
        '''
        
        patient_info = conn.execute(patient_query, (patient_id,)).fetchone()
        
        # Analyze anomalies
        anomaly_indices = np.where(anomalies == -1)[0]
        alerts = []
        
        for idx in anomaly_indices:
            row = df.iloc[idx]
            alert_reasons = []
            
            # Check specific thresholds
            if row['heart_rate'] > 100 or row['heart_rate'] < 60:
                alert_reasons.append(f"Abnormal heart rate: {row['heart_rate']} bpm")
            if row['temperature'] > 38.0 or row['temperature'] < 36.0:
                alert_reasons.append(f"Abnormal temperature: {row['temperature']}°C")
            if row['oxygen_saturation'] < 95.0:
                alert_reasons.append(f"Low oxygen saturation: {row['oxygen_saturation']}%")
            if row['blood_pressure_systolic'] > 140 or row['blood_pressure_systolic'] < 90:
                alert_reasons.append(f"Abnormal blood pressure: {row['blood_pressure_systolic']}/{row['blood_pressure_diastolic']}")
            
            if alert_reasons:
                severity = 'critical' if (row['oxygen_saturation'] < 90 or row['heart_rate'] > 120 or row['temperature'] > 39.0) else 'high'
                alerts.append({
                    'timestamp': row['recorded_at'],
                    'severity': severity,
                    'reasons': alert_reasons,
                    'vital_signs': row[features].to_dict()
                })
        
        conn.close()
        return {
            'patient_id': patient_info[0] if patient_info else f'P{patient_id:03d}',
            'patient_name': f"{patient_info[1]} {patient_info[2]}" if patient_info else "Unknown",
            'assigned_doctor': f"Dr. {patient_info[4]} {patient_info[5]}" if patient_info and patient_info[4] else "Unassigned",
            'total_readings': len(df),
            'anomalies_detected': len(anomaly_indices),
            'alerts': alerts,
            'risk_score': len(anomaly_indices) / len(df) * 100
        }
    
    def triage_priority_prediction(self, symptoms: List[str], vital_signs: Dict) -> Dict:
        """AI-powered triage system to prioritize patients"""
        
        # Critical symptoms that require immediate attention
        critical_symptoms = ['chest pain', 'difficulty breathing', 'unconscious', 'severe bleeding', 
                           'stroke symptoms', 'heart attack', 'severe trauma']
        
        high_priority_symptoms = ['severe pain', 'high fever', 'vomiting blood', 'severe headache',
                                'allergic reaction', 'seizure', 'broken bone']
        
        # Analyze vital signs
        vital_score = 0
        vital_alerts = []
        
        if vital_signs.get('heart_rate'):
            hr = vital_signs['heart_rate']
            if hr > 120 or hr < 50:
                vital_score += 3
                vital_alerts.append(f"Critical heart rate: {hr} bpm")
            elif hr > 100 or hr < 60:
                vital_score += 1
                vital_alerts.append(f"Abnormal heart rate: {hr} bpm")
        
        if vital_signs.get('oxygen_saturation'):
            o2 = vital_signs['oxygen_saturation']
            if o2 < 90:
                vital_score += 3
                vital_alerts.append(f"Critical oxygen saturation: {o2}%")
            elif o2 < 95:
                vital_score += 2
                vital_alerts.append(f"Low oxygen saturation: {o2}%")
        
        if vital_signs.get('temperature'):
            temp = vital_signs['temperature']
            if temp > 39.5 or temp < 35.0:
                vital_score += 2
                vital_alerts.append(f"Critical temperature: {temp}°C")
            elif temp > 38.5:
                vital_score += 1
                vital_alerts.append(f"High fever: {temp}°C")
        
        if vital_signs.get('blood_pressure_systolic'):
            bp_sys = vital_signs['blood_pressure_systolic']
            if bp_sys > 180 or bp_sys < 80:
                vital_score += 2
                vital_alerts.append(f"Critical blood pressure: {bp_sys} mmHg")
        
        # Analyze symptoms
        symptom_score = 0
        for symptom in symptoms:
            symptom_lower = symptom.lower()
            if any(critical in symptom_lower for critical in critical_symptoms):
                symptom_score += 3
            elif any(high_priority in symptom_lower for high_priority in high_priority_symptoms):
                symptom_score += 2
            else:
                symptom_score += 1
        
        # Calculate total priority score
        total_score = vital_score + symptom_score
        
        # Determine priority level
        if total_score >= 6:
            priority = 'red'  # Critical - Immediate attention
            estimated_wait = 0
        elif total_score >= 3:
            priority = 'yellow'  # Urgent - Within 30 minutes
            estimated_wait = 15
        else:
            priority = 'green'  # Standard - Within 2 hours
            estimated_wait = 60
        
        return {
            'priority_level': priority,
            'priority_score': total_score,
            'estimated_wait_minutes': estimated_wait,
            'vital_alerts': vital_alerts,
            'recommendations': self.generate_triage_recommendations(priority, vital_alerts),
            'requires_immediate_attention': priority == 'red'
        }
    
    def get_current_bed_occupancy(self) -> Dict:
        """Get current bed occupancy statistics"""
        conn = self.get_connection()
        
        query = '''
            SELECT 
                COUNT(*) as total_beds,
                COUNT(CASE WHEN status = 'occupied' THEN 1 END) as occupied,
                COUNT(CASE WHEN status = 'available' THEN 1 END) as available,
                COUNT(CASE WHEN bed_type = 'icu' AND status = 'occupied' THEN 1 END) as icu_occupied,
                COUNT(CASE WHEN bed_type = 'icu' THEN 1 END) as icu_total
            FROM beds
        '''
        
        result = conn.execute(query).fetchone()
        conn.close()
        
        return {
            'total': result[0],
            'occupied': result[1],
            'available': result[2],
            'occupancy_rate': (result[1] / result[0] * 100) if result[0] > 0 else 0,
            'icu_occupied': result[3],
            'icu_total': result[4],
            'icu_occupancy_rate': (result[3] / result[4] * 100) if result[4] > 0 else 0
        }
    
    def generate_resource_recommendation(self, predictions: List[Dict], min_threshold: int) -> str:
        """Generate recommendations based on resource predictions"""
        critical_days = [p for p in predictions if p['shortage_risk'] == 'critical']
        
        if critical_days:
            return f"URGENT: Order immediately! Critical shortage expected in {critical_days[0]['days_until_shortage']} days."
        
        high_risk_days = [p for p in predictions if p['shortage_risk'] == 'high']
        if high_risk_days:
            return f"Order soon. High shortage risk expected in {high_risk_days[0]['days_until_shortage']} days."
        
        return "Stock levels appear adequate for the forecast period."
    
    def generate_triage_recommendations(self, priority: str, vital_alerts: List[str]) -> List[str]:
        """Generate triage recommendations based on priority and alerts"""
        recommendations = []
        
        if priority == 'red':
            recommendations.extend([
                "Immediate medical attention required",
                "Assign to emergency bay",
                "Notify attending physician immediately",
                "Prepare for potential ICU admission"
            ])
        elif priority == 'yellow':
            recommendations.extend([
                "Priority assessment within 30 minutes",
                "Monitor vital signs closely",
                "Prepare diagnostic equipment"
            ])
        else:
            recommendations.extend([
                "Standard triage process",
                "Regular monitoring",
                "Patient education on symptoms"
            ])
        
        if any('oxygen' in alert.lower() for alert in vital_alerts):
            recommendations.append("Administer supplemental oxygen")
        
        if any('heart rate' in alert.lower() for alert in vital_alerts):
            recommendations.append("Continuous cardiac monitoring")
        
        return recommendations

# Initialize analytics engine
analytics = HospitalPredictiveAnalytics()