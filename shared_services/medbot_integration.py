import requests
import subprocess
import os
import time
import json
from typing import Dict, Optional

class MedBotAnalyzer:
    def __init__(self, medbot_port: int = 5002):
        self.medbot_port = medbot_port
        self.medbot_url = f"http://localhost:{medbot_port}"
        self.medbot_process = None
        
    def start_medbot_server(self) -> bool:
        """Start the MEDBOT Node.js server"""
        try:
            # Check if server is already running
            if self.is_server_running():
                print("MEDBOT server is already running")
                return True
            
            medbot_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "MEDBOT-main")
            
            # Start the Node.js server with detached process
            self.medbot_process = subprocess.Popen(
                ['node', 'server.js'],
                cwd=medbot_path,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                creationflags=subprocess.CREATE_NEW_CONSOLE if os.name == 'nt' else 0
            )
            
            # Wait for server to start
            for i in range(10):  # Try for 10 seconds
                time.sleep(1)
                if self.is_server_running():
                    print(f"MEDBOT server started successfully on port {self.medbot_port}")
                    return True
            
            print("MEDBOT server failed to start within timeout")
            return False
                
        except Exception as e:
            print(f"Failed to start MEDBOT server: {e}")
            return False
    
    def stop_medbot_server(self):
        """Stop the MEDBOT server"""
        if self.medbot_process:
            self.medbot_process.terminate()
            self.medbot_process = None
    
    def analyze_report(self, file_path: str) -> Dict:
        """Analyze a medical report using MEDBOT"""
        try:
            # Ensure server is running
            if not self.is_server_running():
                if not self.start_medbot_server():
                    return {"error": "Failed to start MEDBOT server"}
            
            # Upload and analyze the file
            with open(file_path, 'rb') as f:
                files = {'file': f}
                response = requests.post(
                    f"{self.medbot_url}/api/upload-report",
                    files=files,
                    timeout=60
                )
            
            if response.status_code == 200:
                return response.json()
            else:
                return {"error": f"Analysis failed with status {response.status_code}"}
                
        except Exception as e:
            return {"error": f"Analysis failed: {str(e)}"}
    
    def is_server_running(self) -> bool:
        """Check if MEDBOT server is running"""
        try:
            response = requests.get(f"{self.medbot_url}/", timeout=2)
            return response.status_code == 200
        except:
            return False

# Global instance
medbot_analyzer = MedBotAnalyzer()