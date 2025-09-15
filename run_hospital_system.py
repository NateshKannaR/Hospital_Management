#!/usr/bin/env python3
"""
Smart AI-Powered Hospital Digital Twin System
Main startup script to run both applications simultaneously
"""

import subprocess
import sys
import os
import time
import threading
from datetime import datetime

def print_banner():
    """Print system banner"""
    banner = """
    ╔══════════════════════════════════════════════════════════════════════════════╗
    ║                    SMART HOSPITAL DIGITAL TWIN SYSTEM                       ║
    ║                          AI-Powered Healthcare Management                    ║
    ╠══════════════════════════════════════════════════════════════════════════════╣
    ║  🏥 Real-time Patient Monitoring    🤖 AI Predictive Analytics             ║
    ║  📊 Resource Management             🚨 Smart Emergency Triage               ║
    ║  💊 Inventory Tracking              📱 Patient & Doctor Portals            ║
    ║  🔄 IoT Device Simulation           📈 Digital Twin Visualization           ║
    ╚══════════════════════════════════════════════════════════════════════════════╝
    """
    print(banner)

def check_dependencies():
    """Check if required packages are installed"""
    required_packages = [
        'flask', 'numpy', 'pandas', 'scikit-learn'
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    if missing_packages:
        print(f"❌ Missing required packages: {', '.join(missing_packages)}")
        print("📦 Installing missing packages...")
        
        try:
            subprocess.check_call([sys.executable, '-m', 'pip', 'install'] + missing_packages)
            print("✅ All packages installed successfully!")
        except subprocess.CalledProcessError:
            print("❌ Failed to install packages. Please install manually:")
            print(f"   pip install {' '.join(missing_packages)}")
            return False
    
    return True

def initialize_database():
    """Initialize the database with sample data"""
    print("🗄️  Initializing database...")
    try:
        # Import and initialize database
        sys.path.append(os.path.dirname(os.path.abspath(__file__)))
        from database.models import DatabaseManager
        
        db = DatabaseManager()
        print("✅ Database initialized successfully!")
        return True
    except Exception as e:
        print(f"❌ Database initialization failed: {e}")
        return False

def run_hospital_management():
    """Run the Hospital Management System"""
    try:
        os.chdir('hospital_management')
        subprocess.run([sys.executable, 'app.py'], check=True)
    except KeyboardInterrupt:
        print("\n🛑 Hospital Management System stopped")
    except Exception as e:
        print(f"❌ Hospital Management System error: {e}")
    finally:
        os.chdir('..')

def run_patient_portal():
    """Run the Patient & Doctor Portal"""
    try:
        os.chdir('patient_doctor_portal')
        subprocess.run([sys.executable, 'app.py'], check=True)
    except KeyboardInterrupt:
        print("\n🛑 Patient & Doctor Portal stopped")
    except Exception as e:
        print(f"❌ Patient & Doctor Portal error: {e}")
    finally:
        os.chdir('..')

def start_iot_simulation():
    """Start IoT device simulation"""
    try:
        from shared_services.iot_simulation.iot_simulator import iot_simulator
        iot_simulator.start_simulation()
        print("🔄 IoT simulation started successfully!")
    except Exception as e:
        print(f"⚠️  IoT simulation warning: {e}")

def main():
    """Main function to start the hospital system"""
    print_banner()
    print(f"🚀 Starting Smart Hospital Digital Twin System...")
    print(f"⏰ Startup Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("=" * 80)
    
    # Check dependencies
    if not check_dependencies():
        print("❌ Dependency check failed. Exiting...")
        return
    
    # Initialize database
    if not initialize_database():
        print("❌ Database initialization failed. Exiting...")
        return
    
    # Start IoT simulation
    start_iot_simulation()
    
    print("\n🌐 Starting web applications...")
    print("📋 Hospital Management System: http://localhost:5000")
    print("👥 Patient & Doctor Portal: http://localhost:5001")
    print("\n📝 Default Login Credentials:")
    print("   Administrator: admin / admin123")
    print("   Doctor: dr_johnson / doc123")
    print("   Nurse: nurse_brown / nurse123")
    print("   Patient: patient_doe / patient123")
    print("\n⚠️  Press Ctrl+C to stop all services")
    print("=" * 80)
    
    try:
        # Start both applications in separate threads
        hospital_thread = threading.Thread(target=run_hospital_management, daemon=True)
        portal_thread = threading.Thread(target=run_patient_portal, daemon=True)
        
        hospital_thread.start()
        time.sleep(2)  # Small delay to avoid port conflicts
        portal_thread.start()
        
        # Keep main thread alive
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n\n🛑 Shutting down Smart Hospital Digital Twin System...")
        print("✅ All services stopped successfully!")
        print("👋 Thank you for using our healthcare management system!")

if __name__ == "__main__":
    main()