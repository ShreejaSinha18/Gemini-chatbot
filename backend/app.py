from flask import Flask, request, jsonify
import firebase_admin
from firebase_admin import credentials, firestore, auth
from chatbot import get_gemini_reply
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

# Initialize Firebase
cred_path = os.getenv("FIREBASE_CRED_PATH")
if not cred_path or not os.path.exists(cred_path):
    raise FileNotFoundError("Firebase credentials file not found. Check FIREBASE_CRED_PATH in .env")

cred = credentials.Certificate(cred_path)
firebase_admin.initialize_app(cred)
db = firestore.client()

app = Flask(__name__)

from flask_cors import CORS
CORS(app)

@app.route('/login', methods=['POST'])
def verify_token():
    token = request.json.get('token')
    if not token:
        return jsonify({'error': 'Token is required'}), 400

    try:
        decoded = auth.verify_id_token(token)
        uid = decoded['uid']
        email = decoded.get('email', '')

        user_ref = db.collection('users').document(uid)
        user_ref.set({'email': email}, merge=True)

        return jsonify({'message': 'User verified', 'uid': uid})
    except Exception as e:
        return jsonify({'error': str(e)}), 401

@app.route('/chat', methods=['POST'])
def chat():
    data = request.json
    uid = data.get('uid')
    user_message = data.get('message')

    if not uid or not user_message:
        return jsonify({'error': 'Missing uid or message'}), 400

    if len(user_message) > 1000:
        return jsonify({'error': 'Message too long'}), 400

    try:
        reply = get_gemini_reply(user_message)

        chat_ref = db.collection('users').document(uid).collection('chats').document()
        chat_ref.set({
            'user_message': user_message,
            'bot_reply': reply
        })

        return jsonify({'reply': reply})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True)