#!/usr/bin/env python3
"""
Test medical chatbot functionality
"""

import sys
import os
from datetime import datetime

# Add current directory to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

def test_chatbot():
    """Test medical chatbot responses"""
    print("Testing medical chatbot...")
    
    try:
        from shared_services.medical_chatbot import medical_chatbot
        
        # Test basic responses
        test_messages = [
            "hello",
            "I have a headache",
            "How do I book an appointment?",
            "What should I do for a fever?",
            "Tell me about my medications",
            "This is a random message"
        ]
        
        print("   Testing chatbot responses:")
        for message in test_messages:
            response = medical_chatbot.get_response(message)
            print(f"   Q: {message}")
            print(f"   A: {response[:60]}...")
            print()
        
        # Test quick questions
        questions = medical_chatbot.get_quick_questions()
        print(f"   Quick questions available: {len(questions)}")
        for i, q in enumerate(questions[:3], 1):
            print(f"   {i}. {q}")
        
        print("   ✅ Medical chatbot test PASSED")
        return True
        
    except Exception as e:
        print(f"   ❌ Medical chatbot test FAILED: {e}")
        return False

def main():
    print("=" * 50)
    print("MEDICAL CHATBOT TEST")
    print("=" * 50)
    print(f"Test Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    
    if test_chatbot():
        print("\n✅ Medical chatbot is ready!")
        print("\n🎉 Chat feature available for patients!")
        print("\n📋 How to use:")
        print("   1. Login as patient: patient_doe / patient123")
        print("   2. Look for chat icon in bottom-right corner")
        print("   3. Click to open chat window")
        print("   4. Ask medical questions or use quick questions")
        print("   5. Get instant AI-powered responses")
    else:
        print("\n❌ Medical chatbot test failed!")
    
    print("=" * 50)

if __name__ == "__main__":
    main()