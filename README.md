# AI-Powered Email Generator and Sender

A complete Streamlit application that generates professional emails from short intents or voice inputs using Groq API. It also supports sending the generated email directly via SMTP.

## Features

- ✍️ **Text & Voice Input:** Describe what you want to say by typing or speaking.
- 🎨 **Tone Selection:** Choose from Professional, Formal, Casual, Friendly, or Urgent.
- 🤖 **AI Model:** Uses Groq API with Llama 3.3 70B model for fast and accurate email generation.
- 📤 **Direct Email Sending:** Enter your SMTP credentials and send the email right from the app.
- 📝 **Editable Preview:** Tweak the subject and body before sending.
- 📚 **History:** Automatically saves your recently sent emails.

## File Structure

- `app.py`: Main Streamlit UI. Handles layouts, inputs, and state.
- `model.py`: AI logic. Contains `EmailGenerator` using Groq API.
- `utils.py`: Helper functions for SMTP email sending, saving/loading history, and converting audio to text.
- `requirements.txt`: Python dependencies.

## Setup Instructions

### 1. Prerequisites
- Python 3.9+
- A Google Account (if using Gmail to send emails)

### 2. Installation
Clone or navigate to the project directory, then install the dependencies:
```bash
pip install -r requirements.txt
```

### 3. Google App Password (For Sending Emails)
To send emails via Gmail, you cannot use your regular password if 2-Factor Authentication is enabled.
1. Go to your Google Account -> Security.
2. Under "Signing in to Google", select **App passwords**.
3. Generate a new password for "Mail" and save it. You will use this in the sidebar of the app.

## Running the Application Locally

Start the Streamlit server:
```bash
streamlit run app.py
```
This will open the app in your default web browser (usually at `http://localhost:8501`).

## Deployment (Streamlit Cloud)

1. Push this code to a GitHub repository.
2. Go to [share.streamlit.io](https://share.streamlit.io) and log in.
3. Click "New App", select your repository, branch, and specify `app.py` as the main file.
4. Click "Deploy".

The app uses a hardcoded Groq API key, so no additional configuration is needed for deployment.
