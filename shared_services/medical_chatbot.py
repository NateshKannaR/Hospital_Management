import random
from typing import Dict, List

class MedicalChatbot:
    def __init__(self):
        self.responses = {
            # Greetings
            "hello": ["Hello! I'm your medical assistant. How can I help you today?", "Hi there! What medical questions do you have?"],
            "hi": ["Hello! I'm here to help with your medical questions.", "Hi! How can I assist you with your health today?"],
            
            # Symptoms
            "headache": ["Headaches can be caused by stress, dehydration, or lack of sleep. Try resting in a dark room and staying hydrated. If severe or persistent, consult your doctor."],
            "fever": ["For fever, rest and stay hydrated. Take temperature regularly. If fever is above 101°F (38.3°C) or persists, contact your healthcare provider."],
            "cough": ["For a cough, try warm liquids and honey. If cough persists for more than a week or includes blood, see your doctor immediately."],
            "pain": ["For general pain, rest the affected area and apply ice or heat as appropriate. If pain is severe or persistent, consult your healthcare provider."],
            
            # Medications
            "medication": ["Always take medications as prescribed by your doctor. Never skip doses or stop suddenly without consulting your healthcare provider."],
            "medicine": ["Take your medicines exactly as prescribed. If you have side effects or concerns, contact your doctor or pharmacist."],
            "pills": ["Store pills in a cool, dry place. Check expiration dates regularly and never share prescription medications with others."],
            
            # Appointments
            "appointment": ["You can book appointments through your patient dashboard. Click the 'Book Appointment' button to schedule with available doctors."],
            "doctor": ["Your assigned doctor can be found in your patient information. You can also book appointments with specialists through the portal."],
            
            # Emergency
            "emergency": ["For medical emergencies, call 911 immediately. For urgent but non-emergency issues, contact your doctor or visit urgent care."],
            "urgent": ["If you have urgent symptoms like chest pain, difficulty breathing, or severe bleeding, seek immediate medical attention."],
            
            # General health
            "diet": ["Maintain a balanced diet with fruits, vegetables, whole grains, and lean proteins. Stay hydrated and limit processed foods."],
            "exercise": ["Regular exercise is important for health. Start slowly and gradually increase activity. Consult your doctor before starting new exercise programs."],
            "sleep": ["Aim for 7-9 hours of quality sleep per night. Maintain a regular sleep schedule and create a comfortable sleep environment."],
            
            # Test results
            "results": ["Your test results and medical records are available in your dashboard. Your doctor will discuss any concerning results with you."],
            "report": ["You can view your medical reports in the 'Recent Medical Records' section. Use the AI Report Analysis feature for detailed insights."],
            
            # Default responses
            "default": [
                "I understand you have a medical question. For specific medical advice, please consult with your healthcare provider.",
                "That's a good question. I recommend discussing this with your doctor for personalized medical advice.",
                "For detailed medical guidance, please schedule an appointment with your healthcare provider through the patient portal."
            ]
        }
        
        self.quick_questions = [
            "How do I book an appointment?",
            "What should I do for a headache?",
            "How do I take my medications properly?",
            "When should I seek emergency care?",
            "How can I view my test results?",
            "What are healthy diet tips?",
            "How much sleep do I need?",
            "What should I do for a fever?"
        ]
    
    def get_response(self, message: str) -> str:
        """Get chatbot response for user message"""
        message_lower = message.lower().strip()
        
        # Check for keywords in the message
        for keyword, responses in self.responses.items():
            if keyword != "default" and keyword in message_lower:
                return random.choice(responses)
        
        # Return default response if no keywords match
        return random.choice(self.responses["default"])
    
    def get_quick_questions(self) -> List[str]:
        """Get list of quick questions for users"""
        return self.quick_questions

# Global chatbot instance
medical_chatbot = MedicalChatbot()