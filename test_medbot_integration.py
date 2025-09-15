#!/usr/bin/env python3
"""
Test MEDBOT integration for report analysis
"""

import sys
import os
from datetime import datetime

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_medbot_integration():
    """Test MEDBOT integration"""
    print("Testing MEDBOT integration...")
    
    try:
        from shared_services.medbot_integration import medbot_analyzer
        
        # Test server startup
        print("   Starting MEDBOT server...")
        success = medbot_analyzer.start_medbot_server()
        
        if success:
            print("   ✅ MEDBOT server started successfully")
            
            # Test server status
            if medbot_analyzer.is_server_running():
                print("   ✅ MEDBOT server is running")
            else:
                print("   ❌ MEDBOT server not responding")
                return False
            
            # Clean up
            medbot_analyzer.stop_medbot_server()
            print("   ✅ MEDBOT server stopped")
            
            return True
        else:
            print("   ❌ Failed to start MEDBOT server")
            return False
            
    except Exception as e:
        print(f"   ❌ MEDBOT integration test failed: {e}")
        return False

def main():
    print("=" * 60)
    print("MEDBOT INTEGRATION TEST")
    print("=" * 60)
    print(f"Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    if test_medbot_integration():
        print("\n✅ MEDBOT integration test PASSED!")
        print("\n🎉 Report analysis feature is ready!")
        print("\n📋 How to use:")
        print("   1. Start patient portal: python patient_doctor_portal/app.py")
        print("   2. Login as patient: patient_doe / patient123")
        print("   3. Click 'Analyze Report (AI)' button")
        print("   4. Upload a PDF medical report")
        print("   5. Get AI-powered analysis and insights")
    else:
        print("\n❌ MEDBOT integration test FAILED!")
        print("\n🔧 Troubleshooting:")
        print("   1. Ensure Node.js is installed")
        print("   2. Install MEDBOT dependencies: cd MEDBOT-main && npm install")
        print("   3. Set up Hugging Face API key in MEDBOT-main/.env")
    
    print("=" * 60)

if __name__ == "__main__":
    main()