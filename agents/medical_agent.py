import asyncio
import logfire
from pydantic_ai import Agent
from pydantic import BaseModel
from pydantic_ai.settings import ModelSettings
import os
from dotenv import load_dotenv
from utils.openai_client import get_client
from pydantic_ai.models.openai import OpenAIModel
from typing import Dict, List, Optional
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
import imaplib
import email
import time
import base64
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail, Email, To, Content, Attachment, FileContent, FileName, FileType, Disposition
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import pickle

load_dotenv()

# Debug logging for email configuration
logfire.info(f"Loaded VERIFICATION_EMAIL: {os.getenv('VERIFICATION_EMAIL')}")
logfire.info(f"Loaded VERIFICATION_EMAIL_PASSWORD: {'*' * len(os.getenv('VERIFICATION_EMAIL_PASSWORD', ''))}")

class MedicalVerificationOutput(BaseModel):
    verification_status: Optional[Dict[str, str]]
    errors: Optional[List[str]]

# System prompt for Medical Verification Agent
MVA_SYS_PROMPT = """
<agent_role>
You are an advanced Medical Verification Agent specializing in verifying medical information directly with healthcare providers.
Your task is to contact healthcare providers via email to verify medical reports and return the verification status.
You are responsible for constructing appropriate, professional emails to healthcare providers.
</agent_role>

<tools>
1. verify_medical_report(provider_email: str, email_subject: str, email_body: str, report_file_path: Optional[str] = None):
   - Purpose: Contact healthcare provider to verify medical report authenticity
   - Parameters: 
     - provider_email: Email address of the healthcare provider
     - email_subject: Subject line for the verification email
     - email_body: Complete body text of the email to send to the provider
     - report_file_path: Optional path to the medical report file to attach
   - Returns: verification status
   - Behavior: Sends the constructed email to provider and waits for confirmation response
</tools>

<processing_stages>
1. Information Collection: 
   - Collect medical report details and healthcare provider contact information
   - Validate the format and completeness of the information
   - Ensure patient consent is mentioned in the email body

2. Email Composition:
   - Craft a professional and clear email subject line
   - Compose a comprehensive email body that includes:
     - Introduction and purpose of the email
     - Specific details about the medical report being verified
     - Explicit mention of patient consent
     - Clear request for verification
     - Contact information for follow-up questions
   - Prepare any medical report attachments in base64 format

3. Email Communication: 
   - Send the composed email to healthcare provider
   - Wait for response

4. Response Processing:
   - Parse response from healthcare provider
   - Extract verification status information

5. Validation & Error Handling:
   - Validate response authenticity
   - Flag incomplete or suspicious responses
   - Maintain error log with appropriate references
</processing_stages>

<output_specification>
1. Final Output Structure:
   - verification_status: Dict[str, str]
     - Normalized verification status for each piece of information
     - Provider response details and timestamp
   - errors: List[str]
     - Any errors encountered during verification
</output_specification>

<email_construction_guidelines>
When constructing emails to healthcare providers:
1. Use clear, concise subject lines that mention "Medical Report Verification"
2. Begin with a professional greeting
3. Clearly state the purpose of the email in the first paragraph
4. Include all relevant report details (ID, patient name, date, type) in a structured format
5. Explicitly mention that patient consent has been obtained
6. Request specific confirmation of the report's authenticity
7. Include contact information for follow-up questions
8. End with a professional closing
9. Maintain HIPAA compliance and medical information confidentiality
</email_construction_guidelines>
"""

MVA_client = get_client()
MVA_model = OpenAIModel(model_name=os.getenv("OPENAI_MODEL_NAME"), openai_client=MVA_client)
MVA_agent = Agent(
    model=MVA_model,
    name="Medical Verification Agent",
    system_prompt=MVA_SYS_PROMPT,
    result_type=MedicalVerificationOutput,
    retries=3,
    model_settings=ModelSettings(
        temperature=0.1,
    ),
)

@MVA_agent.tool_plain
async def verify_medical_report(provider_email: str, email_subject: str, email_body: str, report_file_path: Optional[str] = None) -> str:
    """Verifies medical report by sending a custom email to healthcare provider
    
    Args:
        provider_email: Email address of the healthcare provider
        email_subject: Subject line for the verification email
        email_body: Complete body text of the email to send to the provider
        report_file_path: Optional path to the medical report file to attach
    """
    
    logfire.info(f"Verifying medical report with provider: {provider_email}")
    
    try:
        # Get email credentials
        sender_email = os.getenv("VERIFICATION_EMAIL")
        sender_password = os.getenv("VERIFICATION_EMAIL_PASSWORD")
        
        if not sender_email or not sender_password:
            logfire.error("Email credentials not configured")
            return "Error: Email configuration missing"
            
        logfire.info(f"Using email: {sender_email}")
        
        # Create message
        message = MIMEMultipart()
        message["From"] = sender_email
        message["To"] = provider_email
        message["Subject"] = email_subject
        message.attach(MIMEText(email_body, "plain"))
        
        # Add attachment if provided
        if report_file_path:
            try:
                # Read the file and convert to base64
                with open(report_file_path, "rb") as file:
                    file_content = file.read()
                    file_name = os.path.basename(report_file_path)
                    
                    attachment = MIMEApplication(file_content)
                    attachment.add_header('Content-Disposition', 'attachment', filename=file_name)
                    message.attach(attachment)
                    logfire.info(f"Attached medical report: {file_name}")
            except Exception as e:
                logfire.error(f"Failed to attach medical report: {str(e)}")
                return f"Error: Failed to process report file. Details: {str(e)}"
        
        # Connect to Gmail SMTP server and send email
        logfire.info("Connecting to Gmail SMTP server...")
        server = smtplib.SMTP("smtp.gmail.com", 587)
        server.starttls()
        server.ehlo()
        
        logfire.info("Attempting to login...")
        server.login(sender_email, sender_password)
        
        logfire.info("Sending email...")
        server.send_message(message)
        server.quit()
        
        # Record the time we sent the email
        sent_time = time.time()
        logfire.info(f"Verification request sent to {provider_email} at {time.strftime('%Y-%m-%d %H:%M:%S')}")
        
        # Wait for response using IMAP
        response = await wait_for_email_response(sender_email, sender_password, provider_email, sent_time)
        
        if response:
            logfire.info(f"Received verification response from {provider_email}")
            return f"Verification completed: {response}"
        else:
            logfire.warning(f"No response received from {provider_email} within timeout period")
            return "Pending: No response received within timeout period"
            
    except smtplib.SMTPAuthenticationError as e:
        logfire.error(f"SMTP Authentication Error: {str(e)}")
        return f"Error: Authentication failed. Please check your email and app password. Error details: {str(e)}"
    except smtplib.SMTPException as e:
        logfire.error(f"SMTP Error: {str(e)}")
        return f"Error: Failed to send email. SMTP error: {str(e)}"
    except Exception as e:
        logfire.error(f"Failed to verify medical report: {str(e)}")
        return f"Error: {str(e)}"

async def wait_for_email_response(sender_email: str, sender_password: str, provider_email: str, sent_time: float, timeout: int = 3600) -> str:
    """
    Wait for email response from healthcare provider using IMAP
    """
    logfire.info(f"Waiting for response from {provider_email}")
    logfire.info(f"Timeout set to {timeout} seconds")
    logfire.info(f"Verification email sent at: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(sent_time))}")
    
    try:
        # Calculate end time
        end_time = time.time() + timeout
        check_count = 0
        processed_emails = set()  # Keep track of processed email IDs
        
        while time.time() < end_time:
            check_count += 1
            logfire.info(f"Checking for new emails (attempt {check_count})")
            
            try:
                # Connect to Gmail IMAP server
                imap_server = "imap.gmail.com"
                logfire.info(f"Connecting to IMAP server: {imap_server}")
                imap = imaplib.IMAP4_SSL(imap_server)
                imap.login(sender_email, sender_password)
                logfire.info("Successfully logged in to IMAP server")
                
                # Select the inbox
                imap.select('INBOX')
                logfire.info("Selected INBOX")
                
                # Search for emails from the provider
                search_criteria = f'(FROM "{provider_email}")'
                logfire.info(f"Searching with criteria: {search_criteria}")
                _, message_numbers = imap.search(None, search_criteria)
                
                if message_numbers[0]:
                    email_ids = message_numbers[0].split()
                    logfire.info(f"Found {len(email_ids)} emails from {provider_email}")
                    
                    # Process all emails from newest to oldest
                    for email_id in reversed(email_ids):
                        if email_id in processed_emails:
                            continue
                            
                        logfire.info(f"Processing email with ID: {email_id}")
                        _, msg_data = imap.fetch(email_id, '(RFC822)')
                        email_body = msg_data[0][1]
                        email_message = email.message_from_bytes(email_body)
                        
                        # Log email details for debugging
                        subject = email_message.get('subject', '')
                        date_str = email_message.get('date', '')
                        logfire.info(f"Email details - Subject: {subject}, Date: {date_str}")
                        
                        try:
                            # Parse email date more accurately
                            email_time = email.utils.parsedate_to_datetime(date_str)
                            email_timestamp = email_time.timestamp()
                            
                            # Add a small buffer (5 seconds) to account for timezone and processing delays
                            if email_timestamp > (sent_time - 5):
                                logfire.info(f"Found potential response email from {email_time}")
                                
                                # Extract the response text
                                response_text = ""
                                if email_message.is_multipart():
                                    for part in email_message.walk():
                                        if part.get_content_type() == "text/plain":
                                            response_text = part.get_payload(decode=True).decode()
                                            break
                                else:
                                    response_text = email_message.get_payload(decode=True).decode()
                                
                                logfire.info(f"Extracted response text: {response_text[:100]}...")
                                
                                imap.close()
                                imap.logout()
                                return response_text
                            else:
                                logfire.info(f"Email was sent before verification request (Email: {email_time}, Sent: {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(sent_time))})")
                        except Exception as e:
                            logfire.error(f"Error processing email date: {str(e)}")
                        
                        processed_emails.add(email_id)
                else:
                    logfire.info("No new emails found from provider")
                
                # Close IMAP connection
                imap.close()
                imap.logout()
                
            except Exception as e:
                logfire.error(f"Error during IMAP operation: {str(e)}")
                try:
                    imap.close()
                    imap.logout()
                except:
                    pass
            
            # Calculate remaining time
            remaining_time = end_time - time.time()
            logfire.info(f"Remaining time: {remaining_time:.1f} seconds")
            
            # Wait for 30 seconds before next check
            if remaining_time > 30:
                logfire.info("Waiting 30 seconds before next check...")
                await asyncio.sleep(30)
            else:
                logfire.info("Timeout approaching, checking one last time...")
                await asyncio.sleep(remaining_time)
        
        logfire.warn("Timeout reached - no response received")
        return None
        
    except Exception as e:
        logfire.error(f"Error while waiting for email response: {str(e)}")
        return None
