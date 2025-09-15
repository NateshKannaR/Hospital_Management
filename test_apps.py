#!/usr/bin/env python3
"""
Test both applications for basic functionality
"""

import sys
import os
import sqlite3
from datetime import datetime

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_database():
    """Test database connectivity"""
    print("Testing database...")
    try:
        conn = sqlite3.connect('hospital_digital_twin.db')
        
        # Test basic queries
        users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        patients = conn.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
        resources = conn.execute("SELECT COUNT(*) FROM resources").fetchone()[0]
        
        print(f"   Users: {users}")
        print(f"   Patients: {patients}")
        print(f"   Resources: {resources}")
        
        # Test resource query structure
        resource_test = conn.execute("""
            SELECT name, current_stock, minimum_threshold, maximum_capacity, unit
            FROM resources LIMIT 1
        """).fetchone()
        
        if resource_test:
            print(f"   Sample resource: {resource_test[0]} - {resource_test[1]} {resource_test[4]}")
        
        conn.close()
        print("   Database test PASSED")
        return True
        
    except Exception as e:
        print(f"   Database test FAILED: {e}")
        return False

def test_imports():
    """Test all imports work"""
    print("Testing imports...")
    try:
        from database.models import DatabaseManager
        from shared_services.ai_models.predictive_analytics import HospitalPredictiveAnalytics
        from shared_services.iot_simulation.iot_simulator import IoTDeviceSimulator
        
        print("   All imports successful")
        return True
        
    except Exception as e:
        print(f"   Import test FAILED: {e}")
        return False

def test_ai_functionality():
    """Test AI models"""
    print("Testing AI functionality...")
    try:
        from shared_services.ai_models.predictive_analytics import HospitalPredictiveAnalytics
        
        analytics = HospitalPredictiveAnalytics()
        
        # Test triage
        triage = analytics.triage_priority_prediction(['chest pain'], {'heart_rate': 120})
        print(f"   Triage test: Priority {triage['priority_level']}")
        
        # Test bed prediction
        bed_pred = analytics.predict_bed_occupancy(3)
        print(f"   Bed prediction: {len(bed_pred['predictions'])} days forecast")
        
        print("   AI functionality test PASSED")
        return True
        
    except Exception as e:
        print(f"   AI functionality test FAILED: {e}")
        return False

def main():
    print("=" * 50)
    print("HOSPITAL DIGITAL TWIN - COMPREHENSIVE TEST")
    print("=" * 50)
    print(f"Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    tests = [
        ("Database", test_database),
        ("Imports", test_imports),
        ("AI Functionality", test_ai_functionality)
    ]
    
    passed = 0
    total = len(tests)
    
    for test_name, test_func in tests:
        if test_func():
            passed += 1
        print()
    
    print("=" * 50)
    print(f"TEST SUMMARY: {passed}/{total} tests passed")
    
    if passed == total:
        print("✅ ALL TESTS PASSED!")
        print("\n🚀 Both applications should work correctly:")
        print("   Hospital Management: http://localhost:5000")
        print("   Patient Portal: http://localhost:5001")
        print("\n📝 Login Credentials:")
        print("   Admin: admin / admin123")
        print("   Doctor: dr_johnson / doc123")
        print("   Patient: patient_doe / patient123")
    else:
        print("❌ Some tests failed. Check errors above.")
    
    print("=" * 50)

if __name__ == "__main__":
    main()