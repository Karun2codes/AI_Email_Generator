from groq import Groq

class EmailGenerator:
    """
    Email generator using Groq API.
    Uses hardcoded API key for simplicity.
    """
    
    def __init__(self):
        self.client = Groq(api_key="YOUR API KEY")

    def generate_email(self, intent, tone, user_name=None, recipient_name=None, length="Medium"):
        # Create personalized salutation if recipient name is provided
        if recipient_name and recipient_name.strip():
            # Tone-aware salutation
            if tone.lower() == 'friendly':
                salutation = f"Hi {recipient_name.strip()},"
            elif tone.lower() == 'casual':
                salutation = f"Hey {recipient_name.strip()},"
            elif tone.lower() == 'urgent':
                salutation = f"{recipient_name.strip()},"
            else:  # Professional, Formal
                salutation = f"Dear {recipient_name.strip()},"
        else:
            # Tone-aware generic salutation
            if tone.lower() == 'friendly':
                salutation = "Hi there,"
            elif tone.lower() == 'casual':
                salutation = "Hey there,"
            elif tone.lower() == 'urgent':
                salutation = "Attention,"
            else:  # Professional, Formal
                salutation = "Dear Sir/Madam,"
        
        # Create signature if user name is provided
        signature = f"\n\nBest regards,\n{user_name}" if user_name else "\n\nBest regards,\n[Your Name]"
        
        # Length instructions
        length_instructions = {
            "Short": "Keep the email concise and brief (1-2 sentences, 50-100 words). Get straight to the point.",
            "Medium": "Write a standard email (3-5 sentences, 100-200 words) with appropriate detail and context.",
            "Long": "Write a detailed email (6+ sentences, 200+ words) with comprehensive information, explanations, and context."
        }
        
        prompt = f"""You are an expert email assistant. Generate an email based on the following instructions:
        
        Intent/Message: "{intent}"
        Required Tone: {tone.upper()}
        Email Length: {length.upper()}
        Recipient Name: {recipient_name if recipient_name else "Not specified"}
        Sender Name: {user_name if user_name else "Not specified"}
        
        CRITICAL REQUIREMENTS:
        1. The email MUST have exactly "{tone}" tone - this is non-negotiable
        2. The email MUST follow the {length.upper()} length requirement: {length_instructions.get(length, length_instructions["Medium"])}
        3. SALUTATION RULES:
           - If recipient name is provided: Use tone-appropriate salutation:
             * Friendly: "Hi {recipient_name},"
             * Casual: "Hey {recipient_name},"
             * Urgent: "{recipient_name},"
             * Professional/Formal: "Dear {recipient_name},"
           - If no recipient name: Use tone-appropriate generic salutation:
             * Friendly: "Hi there,"
             * Casual: "Hey there,"
             * Urgent: "Attention,"
             * Professional/Formal: "Dear Sir/Madam,"
           - NEVER use "Dear [Recipient's Name]," as a placeholder
        4. Use the provided signature: {signature.strip()}
        5. Format: "Subject: [Your Subject]" on the first line, followed by a blank line, and then the body of the email.
        6. Make the email professional and well-structured.
        7. The salutation must be real and personalized, not a template placeholder.
        
        Tone Examples:
        - Professional: Formal, respectful, business-appropriate language
        - Formal: Very formal, traditional business communication
        - Casual: Relaxed, friendly but still appropriate
        - Friendly: Warm, conversational, personal
        - Urgent: Direct, action-oriented, time-sensitive
        
        Generate the email now ensuring that {tone} tone is perfectly reflected in word choice, sentence structure, and overall feel, and the email length is exactly {length.upper()} as specified."""
        
        try:
            response = self.client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "system", "content": "You are an expert email writer."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=256
            )
            
            content = response.choices[0].message.content.strip()
            
            if "Subject:" in content:
                parts = content.split('\n', 1)
                subject = parts[0].replace("Subject:", "").strip()
                body = parts[1].strip()
            else:
                subject = "Generated Email"
                body = content
                
            return True, {"subject": subject, "body": body}
            
        except Exception as e:
            return False, f"Groq API Error: {str(e)}"
