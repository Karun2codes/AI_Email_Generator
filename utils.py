import smtplib
import ssl
from email.message import EmailMessage
import json
import os
import io
from pydub import AudioSegment
import hashlib
import numpy as np
import whisper
import torch
import pyaudio
import wave
import time
import threading
import streamlit as st

HISTORY_FILE = "email_history.json"
USERS_FILE = "users.json"

# Initialize Whisper model lazily
whisper_model = None

def get_whisper_model():
    global whisper_model
    if whisper_model is None:
        device = "cuda" if torch.cuda.is_available() else "cpu"
        # Upgrading to whisper-small for significantly better multi-language support (approx 460MB)
        whisper_model = whisper.load_model("small", device=device)
    return whisper_model

def send_email(sender_email, app_password, recipient_email, subject, body, cc=None, bcc=None):
    """
    Sends an email using SMTP (configured for Gmail by default).
    """
    try:
        msg = EmailMessage()
        msg.set_content(body)
        msg['Subject'] = subject
        msg['From'] = sender_email
        msg['To'] = recipient_email
        
        if cc and cc.strip():
            msg['Cc'] = cc.strip()
        if bcc and bcc.strip():
            msg['Bcc'] = bcc.strip()

        # Create a secure SSL context
        context = ssl.create_default_context()

        # Connect to Gmail's SMTP server
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, context=context) as server:
            server.login(sender_email, app_password)
            server.send_message(msg)
        print(f"Email successfully sent to {recipient_email}")
        return True, "Email sent successfully!"
    except smtplib.SMTPAuthenticationError:
        print("SMTP Authentication Error")
        return False, "Authentication failed. Please check your email and app password."
    except Exception as e:
        print(f"SMTP Error: {str(e)}")
        import traceback
        traceback.print_exc()
        return False, f"An error occurred: {str(e)}"

def save_history(sender, recipient, subject, body, tone):
    """
    Saves generated email to a local JSON file.
    """
    entry = {
        "sender": sender,
        "recipient": recipient,
        "subject": subject,
        "body": body,
        "tone": tone
    }
    
    history = get_history()
    history.append(entry)
    
    try:
        with open(HISTORY_FILE, 'w') as f:
            json.dump(history, f, indent=4)
    except Exception as e:
        print(f"Failed to save history: {e}")

def get_history():
    """
    Retrieves email history from local JSON file.
    """
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            return []
    return []

def audio_to_text(audio_bytes, language=None):
    """
    Converts audio bytes to text using OpenAI Whisper model.
    language: optional language code (e.g., 'es', 'fr', 'hi')
    """
    try:
        # Convert audio bytes to standard WAV format using pydub
        audio_file = io.BytesIO(audio_bytes)
        audio_segment = AudioSegment.from_file(audio_file)
        
        # Whisper expects 16000Hz mono audio
        audio_segment = audio_segment.set_frame_rate(16000).set_channels(1)
        
        # Convert to numpy array
        samples = np.array(audio_segment.get_array_of_samples()).astype(np.float32)
        
        # Normalize to [-1.0, 1.0]
        if audio_segment.sample_width == 1:
            samples = (samples - 128) / 128.0
        elif audio_segment.sample_width == 2:
            samples = samples / 32768.0
        elif audio_segment.sample_width == 4:
            samples = samples / 2147483648.0
            
        # Get transcription
        model = get_whisper_model()
        
        # transcribe will just convert speech to text in the original language
        # Adding a prompt to help the model with context (email intent)
        result = model.transcribe(
            samples, 
            language="en", 
            initial_prompt="Generate an email intent or message for a professional setting.",
            fp16=torch.cuda.is_available()
        )
        
        transcribed_text = result["text"].strip()
        print(f"OpenAI Whisper Transcription: {transcribed_text}")
        
        return True, transcribed_text
    except Exception as e:
        return False, f"Error processing audio with Whisper: {str(e)}"

def hash_password(password):
    """Hash password using SHA-256"""
    return hashlib.sha256(password.encode()).hexdigest()

def load_users():
    """Load users from JSON file"""
    if os.path.exists(USERS_FILE):
        try:
            with open(USERS_FILE, 'r') as f:
                return json.load(f)
        except json.JSONDecodeError:
            return {}
    return {}

def save_users(users):
    """Save users to JSON file"""
    with open(USERS_FILE, 'w') as f:
        json.dump(users, f, indent=2)

def sign_up(email, password, app_password, name):
    """Register a new user"""
    users = load_users()
    
    if email in users:
        return False, "Email already registered. Please sign in."
    
    users[email] = {
        "name": name,
        "password": hash_password(password),
        "app_password": app_password
    }
    
    save_users(users)
    return True, "Account created successfully!"

def sign_in(email, password):
    """Authenticate user and return credentials"""
    users = load_users()
    
    if email not in users:
        return False, "Email not found. Please sign up first."
    
    if users[email]["password"] != hash_password(password):
        return False, "Incorrect password."
    
    return True, {
        "app_password": users[email]["app_password"],
        "name": users[email].get("name", "")
    }


def get_user_app_password(email):
    """Get app password for a logged-in user"""
    users = load_users()
    if email in users:
        return users[email]["app_password"]
    return None

@st.cache_resource
def list_audio_devices():
    """List available audio input devices"""
    import pyaudio
    p = pyaudio.PyAudio()
    devices = []
    for i in range(p.get_device_count()):
        dev_info = p.get_device_info_by_index(i)
        if dev_info.get('maxInputChannels') > 0:
            devices.append({"index": i, "name": dev_info.get('name')})
    p.terminate()
    return devices

# Global variables for background recording
recording_event = None
recording_thread = None
recording_frames = []

def record_worker(device_index):
    global recording_frames, recording_event
    CHUNK = 1024
    FORMAT = pyaudio.paInt16
    CHANNELS = 1
    RATE = 16000
    
    p = pyaudio.PyAudio()
    recording_frames = []
    
    try:
        stream = p.open(format=FORMAT,
                        channels=CHANNELS,
                        rate=RATE,
                        input=True,
                        input_device_index=device_index,
                        frames_per_buffer=CHUNK)
        
        while not recording_event.is_set():
            data = stream.read(CHUNK, exception_on_overflow=False)
            recording_frames.append(data)
            
        stream.stop_stream()
        stream.close()
    except Exception as e:
        print(f"Error in record_worker: {e}")
    finally:
        p.terminate()

def start_background_recording(device_index):
    global recording_event, recording_thread
    if recording_thread is not None and recording_thread.is_alive():
        return False, "Recording already in progress"
    
    recording_event = threading.Event()
    recording_thread = threading.Thread(target=record_worker, args=(device_index,))
    recording_thread.start()
    return True, "Recording started"

def stop_background_recording():
    global recording_event, recording_thread, recording_frames
    if recording_event is None or recording_thread is None:
        return False, "No recording in progress"
    
    recording_event.set()
    recording_thread.join()
    
    # Process frames into WAV bytes
    if not recording_frames:
        return False, "No audio captured"
        
    p = pyaudio.PyAudio()
    wav_io = io.BytesIO()
    with wave.open(wav_io, 'wb') as wf:
        wf.setnchannels(1)
        wf.setsampwidth(p.get_sample_size(pyaudio.paInt16))
        wf.setframerate(16000)
        wf.writeframes(b''.join(recording_frames))
    p.terminate()
    
    return True, wav_io.getvalue()
