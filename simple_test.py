#!/usr/bin/env python3
"""
Simple test script to verify the Smart Hospital Digital Twin System
"""

import sys
import os
import sqlite3
from datetime import datetime

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_database():
    """Test database connectivity and data"""
    print("Testing database...")
    
    try:
        conn = sqlite3.connect('hospital_digital_twin.db')
        cursor = conn.cursor()
        
        # Test users table
        cursor.execute("SELECT COUNT(*) FROM users")
        user_count = cursor.fetchone()[0]
        print(f"   Users table: {user_count} records")
        
        # Test patients table
        cursor.execute("SELECT COUNT(*) FROM patients")
        patient_count = cursor.fetchone()[0]
        print(f"   Patients table: {patient_count} records")
        
        # Test beds table
        cursor.execute("SELECT COUNT(*) FROM beds")
        bed_count = cursor.fetchone()[0]
        print(f"   Beds table: {bed_count} records")
        
        # Test resources table
        cursor.execute("SELECT COUNT(*) FROM resources")
        resource_count = cursor.fetchone()[0]
        print(f"   Resources table: {resource_count} records")
        
        # Test vital signs table
        cursor.execute("SELECT COUNT(*) FROM vital_signs")
        vitals_count = cursor.fetchone()[0]
        print(f"   Vital signs table: {vitals_count} records")
        
        conn.close()
        print("   Database test PASSED")
        return True
        
    except Exception as e:
        print(f"   Database test FAILED: {e}")
        return False

def test_ai_models():
    """Test AI predictive analytics"""
    print("Testing AI models...")
    
    try:
        from shared_services.ai_models.predictive_analytics import HospitalPredictiveAnalytics
        
        analytics = HospitalPredictiveAnalytics()
        
        # Test bed occupancy prediction
        bed_prediction = analytics.predict_bed_occupancy(3)
        print(f"   Bed occupancy prediction: {len(bed_prediction['predictions'])} days forecast")
        
        # Test triage system
        triage_result = analytics.triage_priority_prediction(
            ['chest pain', 'difficulty breathing'], 
            {'heart_rate': 120, 'oxygen_saturation': 88}
        )
        print(f"   Triage system: Priority {triage_result['priority_level']} assigned")
        
        print("   AI models test PASSED")
        return True
        
    except Exception as e:
        print(f"   AI models test FAILED: {e}")
        return False

def display_system_info():
    """Display system information"""
    print("System Information:")
    
    try:
        conn = sqlite3.connect('hospital_digital_twin.db')
        cursor = conn.cursor()
        
        # Get statistics
        total_users = cursor.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        total_patients = cursor.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
        inpatients = cursor.execute("SELECT COUNT(*) FROM patients WHERE status = 'inpatient'").fetchone()[0]
        total_beds = cursor.execute("SELECT COUNT(*) FROM beds").fetchone()[0]
        occupied_beds = cursor.execute("SELECT COUNT(*) FROM beds WHERE status = 'occupied'").fetchone()[0]
        
        print(f"   Total Users: {total_users}")
        print(f"   Total Patients: {total_patients} (Inpatients: {inpatients})")
        print(f"   Beds: {occupied_beds}/{total_beds} occupied")
        
        # Sample users
        users = cursor.execute('''
            SELECT username, role, first_name, last_name 
            FROM users 
            ORDER BY role, username 
            LIMIT 5
        ''').fetchall()
        
        print("   Sample Users:")
        for user in users:
            print(f"     - {user[2]} {user[3]} ({user[0]}) - {user[1].title()}")
        
        conn.close()
        
    except Exception as e:
        print(f"   Failed to get system info: {e}")

def main():
    """Main test function"""
    print("=" * 60)
    print("SMART HOSPITAL DIGITAL TWIN SYSTEM - SYSTEM TEST")
    print("=" * 60)
    print(f"Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Run tests
    tests_passed = 0
    total_tests = 2
    
    if test_database():
        tests_passed += 1
    
    if test_ai_models():
        tests_passed += 1
    
    print()
    display_system_info()
    
    # Summary
    print("\n" + "=" * 60)
    print(f"TEST SUMMARY: {tests_passed}/{total_tests} tests passed")
    
    if tests_passed == total_tests:
        print("ALL TESTS PASSED! System is ready to use.")
        print("\nTo start the system, run:")
        print("   python run_hospital_system.py")
        print("\nAccess URLs:")
        print("   Hospital Management: http://localhost:5000")
        print("   Patient & Doctor Portal: http://localhost:5001")
        print("\nDefault Login Credentials:")
        print("   Administrator: admin / admin123")
        print("   Doctor: dr_johnson / doc123")
        print("   Patient: patient_doe / patient123")
    else:
        print("Some tests failed. Please check the errors above.")
    
    print("=" * 60)

if __name__ == "__main__":
    main()