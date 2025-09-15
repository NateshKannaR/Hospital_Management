#!/usr/bin/env python3
"""
Smart Hospital Digital Twin System - Simple Startup Script
"""

import subprocess
import sys
import os
import time
import threading
from datetime import datetime

def check_dependencies():
    """Check and install required packages"""
    required_packages = ['flask', 'numpy', 'pandas', 'scikit-learn']
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"Installing missing packages: {', '.join(missing_packages)}")
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing_packages)
            print("Packages installed successfully!")
        except subprocess.CalledProcessError:
            print(f"Failed to install packages. Please run: pip install {' '.join(missing_packages)}")
            return False
    
    return True

def initialize_database():
    """Initialize the database"""
    print("Initializing database...")
    try:
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from database.models import DatabaseManager
        db = DatabaseManager()
        print("Database initialized successfully!")
        return True
    except Exception as e:
        print(f"Database initialization failed: {e}")
        return False

def start_iot_simulation():
    """Start IoT simulation"""
    try:
        from shared_services.iot_simulation.iot_simulator import iot_simulator
        iot_simulator.start_simulation()
        print("IoT simulation started!")
    except Exception as e:
        print(f"IoT simulation warning: {e}")

def run_hospital_management():
    """Run Hospital Management System"""
    try:
        os.chdir('hospital_management')
        subprocess.run([sys.executable, 'app.py'], check=True)
    except KeyboardInterrupt:
        print("\nHospital Management System stopped")
    except Exception as e:
        print(f"Hospital Management System error: {e}")
    finally:
        os.chdir('..')

def run_patient_portal():
    """Run Patient & Doctor Portal"""
    try:
        os.chdir('patient_doctor_portal')
        subprocess.run([sys.executable, 'app.py'], check=True)
    except KeyboardInterrupt:
        print("\nPatient & Doctor Portal stopped")
    except Exception as e:
        print(f"Patient & Doctor Portal error: {e}")
    finally:
        os.chdir('..')

def main():
    """Main startup function"""
    print("=" * 60)
    print("SMART HOSPITAL DIGITAL TWIN SYSTEM")
    print("=" * 60)
    print(f"Startup Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    # Check dependencies
    if not check_dependencies():
        print("Dependency check failed. Exiting...")
        return
    
    # Initialize database
    if not initialize_database():
        print("Database initialization failed. Exiting...")
        return
    
    # Start IoT simulation
    start_iot_simulation()
    
    print("\nStarting web applications...")
    print("Hospital Management System: http://localhost:5000")
    print("Patient & Doctor Portal: http://localhost:5001")
    print("\nDefault Login Credentials:")
    print("  Administrator: admin / admin123")
    print("  Doctor: dr_johnson / doc123")
    print("  Patient: patient_doe / patient123")
    print("\nPress Ctrl+C to stop all services")
    print("=" * 60)
    
    try:
        # Start both applications
        hospital_thread = threading.Thread(target=run_hospital_management, daemon=True)
        portal_thread = threading.Thread(target=run_patient_portal, daemon=True)
        
        hospital_thread.start()
        time.sleep(2)
        portal_thread.start()
        
        # Keep main thread alive
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n\nShutting down Smart Hospital Digital Twin System...")
        print("All services stopped successfully!")

if __name__ == "__main__":
    main()