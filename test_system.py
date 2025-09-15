#!/usr/bin/env python3
"""
Test script to verify the Smart Hospital Digital Twin System
"""

import sys
import os
import sqlite3
from datetime import datetime

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_database():
    """Test database connectivity and data"""
    print("🗄️  Testing database...")
    
    try:
        conn = sqlite3.connect('hospital_digital_twin.db')
        cursor = conn.cursor()
        
        # Test users table
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        print(f"   ✅ Users table: {user_count} records")
        
        # Test patients table
        cursor.execute("SELECT COUNT(*) FROM patients")
        patient_count = cursor.fetchone()[0]
        print(f"   ✅ Patients table: {patient_count} records")
        
        # Test beds table
        cursor.execute("SELECT COUNT(*) FROM beds")
        bed_count = cursor.fetchone()[0]
        print(f"   ✅ Beds table: {bed_count} records")
        
        # Test resources table
        cursor.execute("SELECT COUNT(*) FROM resources")
        resource_count = cursor.fetchone()[0]
        print(f"   ✅ Resources table: {resource_count} records")
        
        # Test vital signs table
        cursor.execute("SELECT COUNT(*) FROM vital_signs")
        vitals_count = cursor.fetchone()[0]
        print(f"   ✅ Vital signs table: {vitals_count} records")
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"   ❌ Database test failed: {e}")
        return False

def test_ai_models():
    """Test AI predictive analytics"""
    print("🤖 Testing AI models...")
    
    try:
        from shared_services.ai_models.predictive_analytics import HospitalPredictiveAnalytics
        
        analytics = HospitalPredictiveAnalytics()
        
        # Test bed occupancy prediction
        bed_prediction = analytics.predict_bed_occupancy(3)
        print(f"   ✅ Bed occupancy prediction: {len(bed_prediction['predictions'])} days forecast")
        
        # Test resource prediction
        resource_prediction = analytics.predict_resource_consumption('Oxygen Tanks', 3)
        if 'error' not in resource_prediction:
            print(f"   ✅ Resource prediction: Oxygen Tanks forecast generated")
        else:
            print(f"   ⚠️  Resource prediction: {resource_prediction['error']}")
        
        # Test patient anomaly detection
        anomaly_result = analytics.detect_patient_anomalies(1)
        if 'error' not in anomaly_result:
            print(f"   ✅ Anomaly detection: Patient analysis completed")
        else:
            print(f"   ⚠️  Anomaly detection: {anomaly_result['error']}")
        
        # Test triage system
        triage_result = analytics.triage_priority_prediction(
            ['chest pain', 'difficulty breathing'], 
            {'heart_rate': 120, 'oxygen_saturation': 88}
        )
        print(f"   ✅ Triage system: Priority {triage_result['priority_level']} assigned")
        
        return True
        
    except Exception as e:
        print(f"   ❌ AI models test failed: {e}")
        return False

def test_iot_simulation():
    """Test IoT device simulation"""
    print("🔄 Testing IoT simulation...")
    
    try:
        from shared_services.iot_simulation.iot_simulator import IoTDeviceSimulator
        
        iot_sim = IoTDeviceSimulator()
        
        # Initialize devices
        iot_sim.initialize_devices()
        device_count = len(iot_sim.devices)
        print(f"   ✅ IoT devices initialized: {device_count} devices")
        
        # Test device status
        status = iot_sim.get_device_status()
        print(f"   ✅ Device status: {status['device_count']} devices ready")
        
        # Test emergency simulation
        if device_count > 0:
            patient_id = list(iot_sim.devices.values())[0]['patient_id']
            success = iot_sim.simulate_emergency_event(patient_id, 'cardiac')
            if success:
                print(f"   ✅ Emergency simulation: Cardiac event simulated for patient {patient_id}")
            else:
                print(f"   ⚠️  Emergency simulation: Failed to simulate event")
        
        return True
        
    except Exception as e:
        print(f"   ❌ IoT simulation test failed: {e}")
        return False

def test_authentication():
    """Test user authentication"""
    print("🔐 Testing authentication...")
    
    try:
        from database.models import DatabaseManager
        
        db = DatabaseManager()
        
        # Test password hashing
        password = "test123"
        hashed = db.hash_password(password)
        verified = db.verify_password(password, hashed)
        
        if verified:
            print("   ✅ Password hashing and verification working")
        else:
            print("   ❌ Password verification failed")
            return False
        
        # Test user lookup
        conn = db.get_connection()
        user = conn.execute('''
            SELECT id, username, role FROM users WHERE username = ?
        ''', ('admin',)).fetchone()
        
        if user:
            print(f"   ✅ User lookup: Found admin user (ID: {user[0]}, Role: {user[2]})")
        else:
            print("   ❌ Admin user not found")
            return False
        
        conn.close()
        return True
        
    except Exception as e:
        print(f"   ❌ Authentication test failed: {e}")
        return False

def display_system_info():
    """Display system information"""
    print("📊 System Information:")
    
    try:
        conn = sqlite3.connect('hospital_digital_twin.db')
        cursor = conn.cursor()
        
        # Get statistics
        stats = {
            'total_users': cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            'total_patients': cursor.execute("SELECT COUNT(*) FROM patients").fetchone()[0],
            'inpatients': cursor.execute("SELECT COUNT(*) FROM patients WHERE status = 'inpatient'").fetchone()[0],
            'emergency_patients': cursor.execute("SELECT COUNT(*) FROM patients WHERE status = 'emergency'").fetchone()[0],
            'total_beds': cursor.execute("SELECT COUNT(*) FROM beds").fetchone()[0],
            'occupied_beds': cursor.execute("SELECT COUNT(*) FROM beds WHERE status = 'occupied'").fetchone()[0],
            'available_beds': cursor.execute("SELECT COUNT(*) FROM beds WHERE status = 'available'").fetchone()[0],
            'total_resources': cursor.execute("SELECT COUNT(*) FROM resources").fetchone()[0],
            'low_stock_resources': cursor.execute("SELECT COUNT(*) FROM resources WHERE current_stock <= minimum_threshold").fetchone()[0],
            'vital_signs_records': cursor.execute("SELECT COUNT(*) FROM vital_signs").fetchone()[0],
            'active_alerts': cursor.execute("SELECT COUNT(*) FROM alerts WHERE status = 'active'").fetchone()[0]
        }
        
        print(f"   👥 Total Users: {stats['total_users']}")
        print(f"   🏥 Total Patients: {stats['total_patients']} (Inpatients: {stats['inpatients']}, Emergency: {stats['emergency_patients']})")
        print(f"   🛏️  Beds: {stats['occupied_beds']}/{stats['total_beds']} occupied ({stats['available_beds']} available)")
        print(f"   📦 Resources: {stats['total_resources']} items ({stats['low_stock_resources']} low stock)")
        print(f"   💓 Vital Signs: {stats['vital_signs_records']} records")
        print(f"   🚨 Active Alerts: {stats['active_alerts']}")
        
        # Get sample data
        print("\n📋 Sample Data:")
        
        # Sample users
        users = cursor.execute('''
            SELECT username, role, first_name, last_name 
            FROM users 
            ORDER BY role, username 
            LIMIT 5
        ''').fetchall()
        
        print("   Users:")
        for user in users:
            print(f"     • {user[2]} {user[3]} ({user[0]}) - {user[1].title()}")
        
        # Sample patients
        patients = cursor.execute('''
            SELECT patient_id, first_name, last_name, status 
            FROM patients 
            ORDER BY status, patient_id 
            LIMIT 3
        ''').fetchall()
        
        print("   Patients:")
        for patient in patients:
            print(f"     • {patient[1]} {patient[2]} ({patient[0]}) - {patient[3].title()}")
        
        conn.close()
        
    except Exception as e:
        print(f"   ❌ Failed to get system info: {e}")

def main():
    """Main test function"""
    print("=" * 80)
    print("🏥 SMART HOSPITAL DIGITAL TWIN SYSTEM - SYSTEM TEST")
    print("=" * 80)
    print(f"⏰ Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Run tests
    tests = [
        ("Database", test_database),
        ("AI Models", test_ai_models),
        ("IoT Simulation", test_iot_simulation),
        ("Authentication", test_authentication)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        print(f"Running {test_name} test...")
        if test_func():
            passed += 1
            print(f"✅ {test_name} test PASSED\n")
        else:
            print(f"❌ {test_name} test FAILED\n")
    
    # Display system information
    display_system_info()
    
    # Summary
    print("\n" + "=" * 80)
    print(f"📊 TEST SUMMARY: {passed}/{total} tests passed")
    
    if passed == total:
        print("🎉 ALL TESTS PASSED! System is ready to use.")
        print("\n🚀 To start the system, run:")
        print("   python run_hospital_system.py")
        print("\n🌐 Access URLs:")
        print("   Hospital Management: http://localhost:5000")
        print("   Patient & Doctor Portal: http://localhost:5001")
    else:
        print("⚠️  Some tests failed. Please check the errors above.")
    
    print("=" * 80)

if __name__ == "__main__":
    main()