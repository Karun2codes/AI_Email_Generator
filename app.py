import os
os.environ["STREAMLIT_SERVER_ENABLE_FILE_WATCHER"] = "false"
import torch
# Fix for torch.classes warning in Streamlit
try:
    torch.classes.__path__ = []
except Exception:
    pass

import streamlit as st
from audio_recorder_streamlit import audio_recorder
import utils
from model import EmailGenerator

# Initialize session state variables
if 'logged_in' not in st.session_state:
    st.session_state.logged_in = False
if 'user_email' not in st.session_state:
    st.session_state.user_email = None
if 'app_password' not in st.session_state:
    st.session_state.app_password = None
if 'user_name' not in st.session_state:
    st.session_state.user_name = None


st.set_page_config(page_title="AI Email Generator", page_icon="📧", layout="wide")

# Custom CSS for some minor styling tweaks
st.markdown("""
<style>
    .stTextArea textarea {
        font-size: 16px;
    }
    .success-msg {
        color: #0f5132;
        background-color: #d1e7dd;
        padding: 10px;
        border-radius: 5px;
    }
    .auth-container {
        max-width: 400px;
        margin: 0 auto;
        padding: 20px;
        border: 1px solid #ddd;
        border-radius: 10px;
        background-color: #f9f9f9;
    }
</style>
""", unsafe_allow_html=True)

def show_auth_screen():
    """Show sign-in/sign-up screen"""
    st.title("📧 AI Email Generator")
    st.markdown("Welcome! Please sign in or create an account to continue.")
    
    tab1, tab2 = st.tabs(["🔐 Sign In", "📝 Sign Up"])
    
    with tab1:
        st.subheader("Sign In")
        email = st.text_input("Email", key="signin_email")
        password = st.text_input("Password", type="password", key="signin_password")
        
        if st.button("Sign In", use_container_width=True):
            if email and password:
                success, result = utils.sign_in(email, password)
                if success:
                    st.session_state.logged_in = True
                    st.session_state.user_email = email
                    st.session_state.app_password = result["app_password"]
                    st.session_state.user_name = result["name"]
                    st.success("Signed in successfully!")
                    st.rerun()
                else:
                    st.error(result)
            else:
                st.error("Please fill in all fields.")
    
    with tab2:
        st.subheader("Sign Up")
        new_email = st.text_input("Email", key="signup_email")
        name = st.text_input("Your Name", key="signup_name", help="This will be used in email signatures")
        new_password = st.text_input("Password", type="password", key="signup_password")
        confirm_password = st.text_input("Confirm Password", type="password", key="confirm_password")
        app_password = st.text_input("Gmail App Password", type="password", 
                                   help="Use a Google App Password, not your account password.", 
                                   key="signup_app_password")
        
        if st.button("Sign Up", use_container_width=True):
            if new_email and name and new_password and confirm_password and app_password:
                if new_password != confirm_password:
                    st.error("Passwords do not match.")
                else:
                    success, result = utils.sign_up(new_email, new_password, app_password, name)
                    if success:
                        st.success(result)
                        st.info("Please sign in with your new account.")
                    else:
                        st.error(result)
            else:
                st.error("Please fill in all fields.")

def show_main_app():
    """Show main email generator application"""
    st.title("📧 AI-Powered Email Generator and Sender")
    st.markdown("Generate and send professional emails using AI powered by Groq.")
    
    # Logout button in the top right
    col1, col2, col3 = st.columns([1, 2, 1])
    with col3:
        if st.button("🚪 Logout", use_container_width=True):
            st.session_state.logged_in = False
            st.session_state.user_email = None
            st.session_state.app_password = None
            st.rerun()
    
    # Show logged-in user info
    user_display = f"👤 {st.session_state.user_name}" if st.session_state.user_name else f"👤 {st.session_state.user_email}"
    st.info(f"Logged in as: {user_display}")

# Main app logic
if not st.session_state.logged_in:
    show_auth_screen()
else:
    show_main_app()
    
    # --- SIDEBAR CONFIGURATION ---
    st.sidebar.header("⚙️ Configuration")

    # Pre-fill with logged-in user's email
    sender_email = st.sidebar.text_input("Sender Email (e.g., Gmail)", value=st.session_state.user_email or "")
    # Hide app password from UI when logged in (show masked but keep value in background)
    if st.session_state.logged_in and st.session_state.app_password:
        app_password = st.sidebar.text_input("App Password", type="password", 
                                           value="●●●●●●●●●●", 
                                           help="App password is saved and masked for security.", disabled=True)
        # Use the actual app password from session state for sending emails
        actual_app_password = st.session_state.app_password
    else:
        app_password = st.sidebar.text_input("App Password", type="password", 
                                           value="", 
                                           help="Use a Google App Password, not your account password.")
        actual_app_password = app_password
    recipient_email = st.sidebar.text_input("Recipient Email")
    cc_email = st.sidebar.text_input("CC (Optional)", help="Enter comma-separated emails for CC")
    bcc_email = st.sidebar.text_input("BCC (Optional)", help="Enter comma-separated emails for BCC")
    recipient_name = st.sidebar.text_input("Recipient Name (Optional)", help="Optional: Enter recipient's name for personalized salutation")


    st.sidebar.markdown("---")
    if st.sidebar.checkbox("Show History"):
        st.sidebar.subheader("Recent Emails")
        history = utils.get_history()
        if history:
            for idx, entry in enumerate(reversed(history[-5:])): # Show last 5
                with st.sidebar.expander(f"To: {entry['recipient']} - {entry['subject'][:20]}..."):
                    st.write(f"**Tone:** {entry['tone']}")
                    st.write(entry['body'])
        else:
            st.sidebar.write("No history found.")
    
    # --- MAIN INTERFACE ---
    col1, col2 = st.columns([1, 1])

    with col1:
        st.subheader("1. Describe your intent")
        
        # Input Methods Tabs
        input_tab1, input_tab2 = st.tabs(["✍️ Text Input", "🎤 Voice Input"])
        
        with input_tab1:
            intent_text = st.text_area("What do you want to say in the email?", 
                                       placeholder="e.g., I will be on leave today due to fever.", 
                                       height=150)
            
        with input_tab2:
            st.write("Voice Input (System Microphone)")
            
            # Device Selection
            devices = utils.list_audio_devices()
            device_names = [f"{d['name']} (ID: {d['index']})" for d in devices]
            selected_device_name = st.selectbox("Select Input Device", device_names)
            selected_device_index = devices[device_names.index(selected_device_name)]['index'] if selected_device_name else None
            
            if 'is_recording' not in st.session_state:
                st.session_state.is_recording = False

            # Display recording button
            if not st.session_state.is_recording:
                if st.button("🎤 Click to Start Recording", use_container_width=True, type="primary"):
                    if selected_device_index is not None:
                        success, msg = utils.start_background_recording(selected_device_index)
                        if success:
                            st.session_state.is_recording = True
                            st.rerun()
                        else:
                            st.error(msg)
                    else:
                        st.error("Please select a valid input device.")
            else:
                st.warning("🔴 Recording in progress... Speak now!")
                if st.button("🛑 Click to Stop Recording", use_container_width=True):
                    with st.spinner("Processing recording..."):
                        success, result = utils.stop_background_recording()
                        if success:
                            st.session_state.system_audio_bytes = result
                            st.session_state.is_recording = False
                            st.success("Recording complete!")
                            st.rerun()
                        else:
                            st.error(result)
                            st.session_state.is_recording = False

            # Process audio
            if 'system_audio_bytes' in st.session_state and st.session_state['system_audio_bytes']:
                st.audio(st.session_state['system_audio_bytes'], format="audio/wav")
                
                col_tr, col_cl = st.columns(2)
                with col_tr:
                    if st.button("📝 Transcribe", use_container_width=True):
                        with st.spinner("Transcribing..."):
                            success, text = utils.audio_to_text(st.session_state['system_audio_bytes'])
                            if success:
                                st.success("Transcribed!")
                                st.session_state['transcribed_intent'] = text
                            else:
                                st.error(text)
                with col_cl:
                    if st.button("🗑️ Clear", use_container_width=True):
                        st.session_state['system_audio_bytes'] = None
                        st.session_state['transcribed_intent'] = None
                        st.rerun()

            if 'transcribed_intent' in st.session_state and st.session_state['transcribed_intent']:
                st.info(f"**Transcribed Text:** {st.session_state['transcribed_intent']}")
        
        # Get final intent
        final_intent = intent_text
        if 'transcribed_intent' in st.session_state and st.session_state['transcribed_intent']:
            # If user typed something AND transcribed something, prioritize typed, or let them choose.
            # We will default to transcribed if text is empty.
            if not intent_text:
                final_intent = st.session_state['transcribed_intent']

        tone = st.selectbox("Select Tone", ["Professional", "Formal", "Casual", "Friendly", "Urgent"])
        
        email_length = st.selectbox("Select Email Length", 
                                   ["Short", "Medium", "Long"], 
                                   help="Short: 50-100 words, Medium: 100-200 words, Long: 200+ words")
        
        generate_btn = st.button("✨ Generate Email", type="primary", use_container_width=True)

    with col2:
        st.subheader("2. Review & Send")
        
        if 'generated_subject' not in st.session_state:
            st.session_state['generated_subject'] = ""
        if 'generated_body' not in st.session_state:
            st.session_state['generated_body'] = ""
        
        if generate_btn:
            if not final_intent:
                st.warning("Please provide an intent via text or voice.")
            else:
                with st.spinner("Generating email..."):
                    generator = EmailGenerator()
                    success, result = generator.generate_email(
                        final_intent, 
                        tone, 
                        user_name=st.session_state.get('user_name'),
                        recipient_name=recipient_name if 'recipient_name' in locals() else None,
                        length=email_length
                    )
                    if success:
                        st.session_state['generated_subject'] = result['subject']
                        st.session_state['generated_body'] = result['body']
                    else:
                        st.error(result)
                            
        # Editable Preview
        final_subject = st.text_input("Subject", value=st.session_state['generated_subject'])
        final_body = st.text_area("Body", value=st.session_state['generated_body'], height=250)
        
        if st.button("📤 Send Email", use_container_width=True):
            if not sender_email or not actual_app_password or not recipient_email:
                st.error("Please fill in all Email Settings (Sender, App Password, Recipient) in the sidebar.")
            elif not final_subject or not final_body:
                st.error("Cannot send an empty email. Please generate or write one first.")
            else:
                with st.spinner("Sending email..."):
                    try:
                        # Clean up inputs
                        clean_cc = cc_email.strip() if 'cc_email' in locals() and cc_email else None
                        clean_bcc = bcc_email.strip() if 'bcc_email' in locals() and bcc_email else None
                        
                        success, msg = utils.send_email(
                            sender_email, 
                            actual_app_password, 
                            recipient_email, 
                            final_subject, 
                            final_body,
                            cc=clean_cc,
                            bcc=clean_bcc
                        )
                        if success:
                            st.success(msg)
                            utils.save_history(sender_email, recipient_email, final_subject, final_body, tone)
                        else:
                            st.error(msg)
                    except Exception as e:
                        st.error(f"UI Error during sending: {str(e)}")
                        import traceback
                        st.code(traceback.format_exc())
