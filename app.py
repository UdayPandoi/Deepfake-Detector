import os
import base64
import tempfile
import json
from flask import Flask, request, jsonify
import google.generativeai as genai

# --- CONFIGURATION ---
# 1. PASTE YOUR GOOGLE API KEY BELOW (Keep the quotes!)
GOOGLE_API_KEY = "AIzaSyBFQaOiVqPx__r8ASyK29_ya8ix1TVoyE0"

# 2. This is the password you will give to the judges (Source: PDF Page 2)
JUDGE_API_KEY = "sk_test_123456789"

# Setup the AI Model
genai.configure(api_key=GOOGLE_API_KEY)
model = genai.GenerativeModel(
    model_name="gemini-flash-latest",
    system_instruction="""
    You are an expert AI Voice Forensics system. 
    Your job is to analyze audio and detect if it is HUMAN or AI_GENERATED.
    
    You must output ONLY valid JSON in this exact format:
    {
        "status": "success",
        "language": "English", 
        "classification": "AI_GENERATED", 
        "confidenceScore": 0.98,
        "explanation": "Brief reason (e.g., robotic breath patterns)."
    }
    
    Rules:
    - classification must be exactly "AI_GENERATED" or "HUMAN".
    - confidenceScore must be between 0.0 and 1.0.
    - Detect the language automatically (Tamil, English, Hindi, Malayalam, or Telugu).
    """
)

app = Flask(__name__)

@app.route('/api/voice-detection', methods=['POST'])
def voice_detection():
    try:
        # --- 1. SECURITY CHECK (Source: PDF Page 2) ---
        # The PDF says we must reject requests without the correct x-api-key
        incoming_key = request.headers.get('x-api-key')
        if incoming_key != JUDGE_API_KEY:
            return jsonify({"status": "error", "message": "Invalid API Key"}), 401

        # --- 2. READ INPUT (Source: PDF Page 2) ---
        data = request.json
        # The PDF says the audio comes as a "Base64" string
        audio_base64 = data.get('audioBase64')
        
        if not audio_base64:
            return jsonify({"status": "error", "message": "No audioBase64 provided"}), 400

        # --- 3. PREPARE AUDIO FOR AI ---
        # We must turn the text code (Base64) back into an actual MP3 file
        audio_data = base64.b64decode(audio_base64)
        
        # Save it secretly to a temporary file
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as temp_audio:
            temp_audio.write(audio_data)
            temp_file_path = temp_audio.name

        # --- 4. ASK THE AGENT ---
        # Upload the file to Google
        uploaded_file = genai.upload_file(temp_file_path)
        
        # Ask for analysis
        result = model.generate_content([uploaded_file, "Analyze this audio."])
        
        # --- 5. FORMAT RESPONSE (Source: PDF Page 3) ---
        # Clean up the result to make sure it is pure JSON
        clean_text = result.text.replace("```json", "").replace("```", "").strip()
        response_json = json.loads(clean_text)

        # Return the answer to the judge
        return jsonify(response_json)

    except Exception as e:
        return jsonify({"status": "error", "message": str(e)}), 500

if __name__ == '__main__':
    # This starts the server on your computer
    app.run(debug=True, port=5000)
