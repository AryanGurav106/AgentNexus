import asyncio
import logfire
from pydantic_ai import Agent
from pydantic import BaseModel, Field
from pydantic_ai.settings import ModelSettings
import os
from dotenv import load_dotenv
from src.core.utils.anthropic_client import get_client
from pydantic_ai.models.anthropic import AnthropicModel
from typing import Dict, List, Optional, Any
import xml.etree.ElementTree as ET
from xml.dom import minidom
import cairosvg
from datetime import datetime
import tempfile
import shutil
import json
import random
import re

load_dotenv()

class CertificateData(BaseModel):
    """Strict structure for athlete verification certificate data"""
    athlete_name: str = Field(..., description="Full name of the athlete")
    date_of_birth: str = Field(..., description="Date of birth in DD Month YYYY format")
    certificate_id: str = Field(..., description="Unique certificate identifier")
    verification_status: Dict[str, str] = Field(
        ...,
        description="Dictionary containing verification details with keys: status, verified_by, verification_date"
    )
    athlete_details: Dict[str, str] = Field(
        ...,
        description="Dictionary containing essential athlete information with keys: blood_group, height, weight, sport_category"
    )

class CertificationOutput(BaseModel):
    certificate_path: Optional[str]
    errors: Optional[List[str]]

def transform_data_to_certificate_format(data: Dict[str, Any]) -> CertificateData:
    """Transform the provided data into the required certificate format"""
    try:
        # Extract general info
        general_info = data.get('general_info', {})
        medical_info = data.get('medical_info', {})
        
        # Ensure medical_info is in the correct format
        if isinstance(medical_info, str):
            # Try to parse it if it's a string
            try:
                medical_info = json.loads(medical_info)
            except:
                # If it can't be parsed, create a minimal structure
                medical_info = {"personal_info": medical_info}
        
        # Extract personal info from medical_info
        personal_info = ""
        personal_info_dict = {}
        
        # Handle different formats of medical_info
        if isinstance(medical_info, dict):
            # Check if 'personal_info' exists as a key
            if 'personal_info' in medical_info:
                if isinstance(medical_info['personal_info'], str):
                    personal_info = medical_info.get('personal_info', '')
                    # Parse the string into a dictionary
                    for item in personal_info.split(', '):
                        if ':' in item:
                            key, value = item.split(': ', 1)
                            personal_info_dict[key] = value
                elif isinstance(medical_info['personal_info'], dict):
                    # If it's already a dictionary, use it directly
                    personal_info_dict = medical_info['personal_info']
                    personal_info = ", ".join([f"{k}: {v}" for k, v in personal_info_dict.items()])
        
        # Extract healthcare providers
        healthcare_providers = ""
        primary_doctor = None
        
        if isinstance(medical_info, dict) and 'healthcare_providers' in medical_info:
            healthcare_provider_data = medical_info.get('healthcare_providers', '')
            
            # Handle healthcare_providers as string
            if isinstance(healthcare_provider_data, str):
                healthcare_providers = healthcare_provider_data
                for provider in healthcare_providers.split('; '):
                    if 'Is Primary Care: true' in provider:
                        primary_doctor = provider.split(', ')[0].split(': ')[1]
                        break
            # Handle healthcare_providers as list of dictionaries
            elif isinstance(healthcare_provider_data, list):
                provider_strings = []
                for provider in healthcare_provider_data:
                    if isinstance(provider, dict):
                        if provider.get('Is Primary Care') == True:
                            primary_doctor = provider.get('Name')
                        
                        provider_str = "; ".join([f"{k}: {v}" for k, v in provider.items()])
                        provider_strings.append(provider_str)
                
                healthcare_providers = "; ".join(provider_strings)
        
        # Generate certificate ID
        aadhar_number = ""
        if isinstance(general_info, dict):
            aadhar_number = general_info.get('Aadhar Card Number', '')
            # Alternative field names for Aadhar
            if not aadhar_number:
                aadhar_number = general_info.get('Aadhar Number', '')
            if not aadhar_number:
                aadhar_number = general_info.get('Aadhaar Number', '')
        
        # Extract the first 4 digits of Aadhar or use a random number if not available
        aadhar_prefix = aadhar_number[:4] if aadhar_number else str(random.randint(1000, 9999))
        certificate_id = f"ATH-{datetime.now().strftime('%Y%m%d')}-{aadhar_prefix}"
        
        # Create verification status
        verification_status = {
            "status": "Verified",
            "verified_by": primary_doctor or "Sports Medicine Authority",
            "verification_date": datetime.now().strftime("%d %B %Y")
        }
        
        # Extract blood group, height, and weight from personal info
        blood_group = personal_info_dict.get('Blood Group', 'Not Specified')
        height = personal_info_dict.get('Height', 'Not Specified')
        weight = personal_info_dict.get('Weight', 'Not Specified')
        
        # Create athlete details
        athlete_details = {
            "blood_group": blood_group,
            "height": height,
            "weight": weight,
            "sport_category": "Sports Medicine"  # Default category
        }
        
        # Extract athlete name and DOB, checking all possible formats
        athlete_name = ""
        if isinstance(general_info, dict):
            athlete_name = general_info.get('Full Name', '')
            # Try alternative field names
            if not athlete_name:
                athlete_name = general_info.get('Name', '')
        
        # If athlete name not found in general_info, try personal_info_dict
        if not athlete_name:
            athlete_name = personal_info_dict.get('Full Name', '')
            if not athlete_name:
                athlete_name = personal_info_dict.get('Name', '')
        
        # Extract date of birth with various formats
        date_of_birth = ""
        if isinstance(general_info, dict):
            date_of_birth = general_info.get('Date of Birth', '')
            # Try alternative field names and formats
            if not date_of_birth:
                date_of_birth = general_info.get('DOB', '')
                
        # If DOB not found in general_info, try personal_info_dict
        if not date_of_birth:
            date_of_birth = personal_info_dict.get('Date of Birth', '')
            if not date_of_birth:
                date_of_birth = personal_info_dict.get('DOB', '')
        
        # Format DOB if it doesn't match the required format (DD Month YYYY)
        if date_of_birth and not re.match(r'\d{1,2}\s+[A-Za-z]+\s+\d{4}', date_of_birth):
            try:
                # Try parsing with common formats
                for fmt in ['%d/%m/%Y', '%m/%d/%Y', '%Y-%m-%d', '%d-%m-%Y', '%Y/%m/%d']:
                    try:
                        date_obj = datetime.strptime(date_of_birth, fmt)
                        date_of_birth = date_obj.strftime('%d %B %Y')
                        break
                    except ValueError:
                        continue
            except:
                # If parsing fails, keep the original format
                pass
                
        # Create CertificateData object
        return CertificateData(
            athlete_name=athlete_name or "Unnamed Athlete",
            date_of_birth=date_of_birth or "Not Specified",
            certificate_id=certificate_id,
            verification_status=verification_status,
            athlete_details=athlete_details
        )
    except Exception as e:
        logfire.error(f"Error transforming data: {str(e)}")
        raise ValueError(f"Failed to transform data: {str(e)}")

# System prompt for Certification Agent
CA_SYS_PROMPT = """
<agent_role>
You are an advanced Certification Agent specializing in generating professional athlete verification certificates.
Your task is to create visually appealing and legally valid certificates based on verified athlete information.
You are responsible for constructing appropriate XML templates and converting them to professional images.
</agent_role>

<requirements>
1. Data Requirements:
   The agent will receive data in the following format:
   {
       "general_info": {
           "Full Name": "Athlete's full name",
           "Date of Birth": "DD Month YYYY",
           "Aadhar Card Number": "XXXX XXXX XXXX",
           ...
       },
       "medical_info": {
           "personal_info": {
               "Full Name": "X", 
               "Date of Birth": "Y", 
               "Blood Group": "Z",
               "Height": "X.XX m",
               "Weight": "XX kg",
               ...
           },
           "healthcare_providers": [
               {
                   "Name": "Dr. X",
                   "Specialty": "Y",
                   "Is Primary Care": true,
                   ...
               },
               ...
           ],
           ...
       }
   }
   
   The data transformation function is designed to handle variations in data structure including:
   - personal_info as a string: "Full Name: X, Date of Birth: Y, Blood Group: Z, ..."
   - personal_info as a dictionary: {"Full Name": "X", "Date of Birth": "Y", ...}
   - healthcare_providers as a string: "Name: Dr. X, Specialty: Y, Is Primary Care: true; ..."
   - healthcare_providers as a list of dictionaries: [{"Name": "Dr. X", "Is Primary Care": true}, ...]
   
   The transformation function will handle these variations and create a consistent certificate structure.

2. Technical Requirements:
   - XML template generation capability
   - SVG conversion capability
   - Image conversion tools (cairosvg for PNG)
   - File system access for saving certificates
   - Temporary directory handling

3. Visual Design Requirements:
   - Professional sports certificate styling
   - High-quality fonts (Arial)
   - Professional color scheme (#2c3e50 for text)
   - Proper spacing and alignment
   - Decorative borders
   - Sports symbols and watermarks
   - Security features

4. Content Structure Requirements:
   - Header section with title
   - Athlete information section
   - Verification details section
   - Footer section with:
     * Verification officer signature
     * Date of issuance

5. Quality Requirements:
   - High-resolution output (1200x800 pixels)
   - Clear readability
   - Professional formatting
   - Proper element alignment
   - Valid sports terminology
   - Security features implementation

6. Processing Requirements:
   - Data transformation stage
   - Template generation stage
   - Image conversion stage
   - Quality assurance stage

7. Output Requirements:
   - Certificate path
   - Error handling and reporting
   - PNG format output
   - Professional athlete certificate layout

8. Security Requirements:
   - Watermark implementation
   - Security features
   - Verification seals
   - Certificate ID system
   - QR code capability (if applicable)

10. Error Handling Requirements:
    - Proper error logging
    - Error reporting in output
    - Graceful failure handling
    - Retry mechanism (3 retries)
</requirements>

<tools>
1. generate_certificate(data: Dict[str, Any], output_path: str):
   - Purpose: Generate a professional athlete verification certificate
   - Parameters: 
     - data: Dictionary containing athlete information
     - output_path: Path where the certificate should be saved
   - Returns: Path to the generated certificate
   - Behavior: Transforms data, creates XML template, converts to SVG, then to image
</tools>

<processing_stages>
1. Data Transformation:
   - Extract relevant information from input data
   - Format dates and names appropriately
   - Generate certificate ID
   - Create verification status
</processing_stages>

<output_specification>
1. Final Output Structure:
   - certificate_path: str
     - Path to the generated certificate image
   - errors: List[str]
     - Any errors encountered during generation
</output_specification>

<certificate_guidelines>
When generating certificates:
1. Use professional sports terminology
2. Include all verified information clearly
3. Add appropriate sports symbols and seals
4. Use high-quality fonts and colors
5. Include verification dates and signatures
6. Add security features like watermarks
7. Ensure proper spacing and alignment
8. Include certificate ID and QR code if applicable
</certificate_guidelines>
"""

CA_client = get_client()
CA_model = AnthropicModel(model_name=os.getenv("ANTHROPIC_MODEL_NAME"), anthropic_client=CA_client)
CA_agent = Agent(
    model=CA_model,
    name="Certification Agent",
    system_prompt=CA_SYS_PROMPT,
    result_type=CertificationOutput,
    retries=3,
    model_settings=ModelSettings(
        temperature=0.1,
    ),
)

def create_certificate_html(certificate_data: CertificateData) -> str:
    """Creates an HTML template for the certificate using a clean grid structure"""
    
    html = f'''
    <html>
    <head>
        <style>
            @page {{
                margin: 0;
                size: 1200px 800px;
            }}
            body {{
                margin: 0;
                padding: 0;
                font-family: "Times New Roman", Times, serif;
                background: #f9f9f9;
                width: 1200px;
                height: 800px;
                display: flex;
                justify-content: center;
                align-items: center;
                overflow: hidden;
            }}
            *, *::before, *::after {{
                box-sizing: border-box;
            }}
            .certificate-container {{
                width: 1100px;
                height: 700px;
                position: relative;
            }}
            .certificate {{
                width: 100%;
                height: 100%;
                background: #fff;
                position: relative;
                box-shadow: 0 5px 20px rgba(0,0,0,0.1);
                padding: 2px;
            }}
            .outer-border {{
                width: 100%;
                height: 100%;
                border: 2px solid #d4af37;
                padding: 10px;
            }}
            .corner {{
                position: absolute;
                width: 30px;
                height: 30px;
                z-index: 2;
            }}
            .corner-tl {{
                top: 2px;
                left: 2px;
                border-top: 3px solid #d4af37;
                border-left: 3px solid #d4af37;
            }}
            .corner-tr {{
                top: 2px;
                right: 2px;
                border-top: 3px solid #d4af37;
                border-right: 3px solid #d4af37;
            }}
            .corner-bl {{
                bottom: 2px;
                left: 2px;
                border-bottom: 3px solid #d4af37;
                border-left: 3px solid #d4af37;
            }}
            .corner-br {{
                bottom: 2px;
                right: 2px;
                border-bottom: 3px solid #d4af37;
                border-right: 3px solid #d4af37;
            }}
            .inner-border {{
                width: 100%;
                height: 100%;
                border: 1px solid #d4af37;
                padding: 30px;
                background: linear-gradient(to bottom right, #ffffff, #f8f9fa);
            }}
            .header {{
                text-align: center;
                margin-bottom: 30px;
                position: relative;
            }}
            .title {{
                font-size: 42px;
                color: #2c3e50;
                font-weight: bold;
                text-transform: uppercase;
                letter-spacing: 3px;
                margin-bottom: 8px;
            }}
            .subtitle {{
                font-size: 18px;
                color: #2c3e50;
                margin-bottom: 12px;
                font-style: italic;
            }}
            .divider {{
                width: 70%;
                height: 1px;
                background-color: #d4af37;
                margin: 15px auto;
            }}
            .certificate-id {{
                font-size: 14px;
                color: #666;
                background: #f8f8f8;
                display: inline-block;
                padding: 4px 15px;
                border: 1px solid #e0e0e0;
                border-radius: 15px;
                margin-top: 5px;
            }}
            
            /* QR Code */
            .qr-code-container {{
                position: absolute;
                top: 20px;
                right: 20px;
            }}
            .qr-code {{
                width: 65px;
                height: 65px;
                background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Crect x='10' y='10' width='30' height='30' fill='%23062f4e'/%3E%3Crect x='15' y='15' width='20' height='20' fill='white'/%3E%3Crect x='20' y='20' width='10' height='10' fill='%23062f4e'/%3E%3Crect x='60' y='10' width='30' height='30' fill='%23062f4e'/%3E%3Crect x='65' y='15' width='20' height='20' fill='white'/%3E%3Crect x='70' y='20' width='10' height='10' fill='%23062f4e'/%3E%3Crect x='10' y='60' width='30' height='30' fill='%23062f4e'/%3E%3Crect x='15' y='65' width='20' height='20' fill='white'/%3E%3Crect x='20' y='70' width='10' height='10' fill='%23062f4e'/%3E%3Crect x='40' y='40' width='5' height='5' fill='%23062f4e'/%3E%3Crect x='45' y='45' width='5' height='5' fill='%23062f4e'/%3E%3Crect x='50' y='40' width='5' height='5' fill='%23062f4e'/%3E%3Crect x='55' y='45' width='5' height='5' fill='%23062f4e'/%3E%3C/svg%3E");
                background-size: contain;
                margin-bottom: 5px;
            }}
            .qr-text {{
                font-size: 9px;
                color: #666;
                text-align: center;
            }}
            
            /* Content Grid */
            .content {{
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 25px;
                margin-bottom: 30px;
            }}
            .section {{
                background: #ffffff;
                border: 1px solid #d4af37;
                padding: 20px;
                position: relative;
                box-shadow: 0 2px 5px rgba(0,0,0,0.05);
            }}
            .section-title {{
                font-size: 18px;
                color: #2c3e50;
                padding-bottom: 10px;
                margin-bottom: 15px;
                border-bottom: 1px solid #d4af37;
                font-weight: bold;
                text-align: center;
                letter-spacing: 1px;
            }}
            .field {{
                margin-bottom: 12px;
                position: relative;
            }}
            .label {{
                font-size: 12px;
                color: #666;
                margin-bottom: 4px;
                text-transform: uppercase;
                letter-spacing: 1px;
                display: block;
            }}
            .value {{
                font-size: 16px;
                color: #2c3e50;
                font-weight: bold;
                padding: 3px 0;
                border-bottom: 1px dotted #d4af37;
                display: block;
            }}
            
            /* Footer */
            .footer {{
                display: grid;
                grid-template-columns: repeat(3, 1fr);
                gap: 25px;
                margin-top: 40px;
            }}
            .signature, .date, .seal-container {{
                text-align: center;
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: flex-end;
            }}
            .signature-line, .date-line {{
                width: 80%;
                height: 1px;
                background: #062f4e;
                margin-bottom: 5px;
            }}
            .signature-image {{
                height: 35px;
                margin-bottom: 5px;
                background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='100' height='35' viewBox='0 0 100 35'%3E%3Cpath d='M10,20 C20,10 30,25 40,15 C50,5 60,15 70,10 C80,5 90,15 95,20' stroke='%23062f4e' fill='none' stroke-width='1.5'/%3E%3C/svg%3E");
                background-repeat: no-repeat;
                background-position: center;
                width: 100%;
            }}
            .seal {{
                position: relative;
                width: 90px;
                height: 90px;
                border: 2px solid #d4af37;
                border-radius: 50%;
                display: flex;
                align-items: center;
                justify-content: center;
                margin-bottom: 5px;
            }}
            .seal::before {{
                content: '';
                position: absolute;
                top: 5px;
                left: 5px;
                right: 5px;
                bottom: 5px;
                border: 1px solid #d4af37;
                border-radius: 50%;
            }}
            .seal-star {{
                position: absolute;
                width: 70%;
                height: 70%;
                top: 15%;
                left: 15%;
                background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'%3E%3Cpolygon points='50,0 61,35 97,35 68,57 79,91 50,70 21,91 32,57 3,35 39,35' fill='%23d4af37' fill-opacity='0.3'/%3E%3C/svg%3E");
                background-size: contain;
                background-repeat: no-repeat;
                background-position: center;
            }}
            .seal-text {{
                font-size: 12px;
                color: #062f4e;
                font-weight: bold;
                text-align: center;
                position: relative;
                z-index: 2;
            }}
            .signature .label, .date .label, .seal-container .label {{
                font-size: 10px;
                color: #666;
                margin-bottom: 2px;
                margin-top: 4px;
            }}
            .signature .value, .date .value, .seal-container .value {{
                font-size: 14px;
                border-bottom: none;
                padding: 0;
            }}
        </style>
    </head>
    <body>
        <div class="certificate-container">
            <div class="certificate">
                <div class="corner corner-tl"></div>
                <div class="corner corner-tr"></div>
                <div class="corner corner-bl"></div>
                <div class="corner corner-br"></div>
                <div class="outer-border">
                    <div class="inner-border">
                        <!-- QR Code -->
                        <div class="qr-code-container">
                            <div class="qr-code"></div>
                            <div class="qr-text">Scan to verify</div>
                        </div>
                        
                        <!-- Header -->
                        <div class="header">
                            <div class="title">Athlete Verification Certificate</div>
                            <div class="subtitle">National Sports Authority</div>
                            <div class="divider"></div>
                            <div class="certificate-id">Certificate ID: {certificate_data.certificate_id}</div>
                        </div>
                        
                        <!-- Content in Grid Layout -->
                        <div class="content">
                            <div class="section">
                                <div class="section-title">Personal Information</div>
                                <div class="field">
                                    <div class="label">Name</div>
                                    <div class="value">{certificate_data.athlete_name}</div>
                                </div>
                                <div class="field">
                                    <div class="label">Date of Birth</div>
                                    <div class="value">{certificate_data.date_of_birth}</div>
                                </div>
                            </div>
                            
                            <div class="section">
                                <div class="section-title">Verification Details</div>
                                <div class="field">
                                    <div class="label">Status</div>
                                    <div class="value">{certificate_data.verification_status["status"]}</div>
                                </div>
                                <div class="field">
                                    <div class="label">Verified By</div>
                                    <div class="value">{certificate_data.verification_status["verified_by"]}</div>
                                </div>
                                <div class="field">
                                    <div class="label">Date</div>
                                    <div class="value">{certificate_data.verification_status["verification_date"]}</div>
                                </div>
                            </div>
                            
                            <div class="section">
                                <div class="section-title">Athlete Details</div>
                                <div class="field">
                                    <div class="label">Blood Group</div>
                                    <div class="value">{certificate_data.athlete_details["blood_group"]}</div>
                                </div>
                                <div class="field">
                                    <div class="label">Height</div>
                                    <div class="value">{certificate_data.athlete_details["height"]}</div>
                                </div>
                                <div class="field">
                                    <div class="label">Weight</div>
                                    <div class="value">{certificate_data.athlete_details["weight"]}</div>
                                </div>
                                <div class="field">
                                    <div class="label">Sport Category</div>
                                    <div class="value">{certificate_data.athlete_details["sport_category"]}</div>
                                </div>
                            </div>
                        </div>
                        
                        <!-- Footer with Signature, Seal and Date -->
                        <div class="footer">
                            <div class="signature">
                                <div class="signature-image"></div>
                                <div class="signature-line"></div>
                                <div class="label">Verification Officer</div>
                                <div class="value">{certificate_data.verification_status["verified_by"]}</div>
                            </div>
                            
                            <div class="seal-container">
                                <div class="seal">
                                    <div class="seal-star"></div>
                                    <div class="seal-text">OFFICIAL</div>
                                </div>
                                <div class="label">Seal of Authority</div>
                            </div>
                            
                            <div class="date">
                                <div class="date-line"></div>
                                <div class="label">Date of Issue</div>
                                <div class="value">{certificate_data.verification_status["verification_date"]}</div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </body>
    </html>
    '''
    return html

@CA_agent.tool_plain
async def generate_certificate(data: Dict[str, Any], output_path: str = None) -> str:
    """Generates a professional athlete verification certificate using HTML"""
    
    try:
        # Always create certificates in the dedicated certificates folder
        current_dir = os.getcwd()
        certificates_dir = os.path.join(current_dir, "certificates")
        
        # Ensure certificates directory exists
        os.makedirs(certificates_dir, exist_ok=True)
        
        # Generate a unique filename based on timestamp and athlete name
        athlete_name = data.get("general_info", {}).get("Full Name", "Unknown")
        sanitized_name = "".join(c if c.isalnum() else "_" for c in athlete_name)
        filename = f"certificate_{sanitized_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        # Create the full output path in the certificates directory
        output_path = os.path.join(certificates_dir, filename)
        
        logfire.info(f"Storing certificate in dedicated directory: {certificates_dir}")
        
        # Transform the input data into certificate format
        certificate_data = transform_data_to_certificate_format(data)
        
        logfire.info(f"Generating certificate for athlete: {certificate_data.athlete_name}")
        logfire.info(f"Output path: {output_path}")
        
        # Create temporary directory for intermediate files
        with tempfile.TemporaryDirectory() as temp_dir:
            # Generate HTML template
            html_content = create_certificate_html(certificate_data)
            html_path = os.path.join(temp_dir, "certificate.html")
            
            with open(html_path, "w", encoding='utf-8') as f:
                f.write(html_content)
            
            # Convert HTML to PNG using async Playwright
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                browser = await p.chromium.launch()
                page = await browser.new_page()
                await page.goto(f"file://{html_path}")
                await page.set_viewport_size({"width": 1200, "height": 800})
                await page.screenshot(path=output_path)
                await browser.close()
            
            logfire.info(f"Certificate generated successfully at: {output_path}")
            return output_path
            
    except Exception as e:
        error_msg = f"Failed to generate certificate: {str(e)}"
        logfire.error(error_msg)
        return f"Error: {error_msg}\nPlease ensure you have write permissions and the output path is valid."
