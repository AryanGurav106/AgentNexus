import asyncio
import logfire
from pydantic_ai import Agent
from pydantic import BaseModel, Field
from pydantic_ai.settings import ModelSettings
import os
from dotenv import load_dotenv
from src.core.utils.openai_client import get_client
from pydantic_ai.models.openai import OpenAIModel
from typing import Dict, List, Optional, Any
import xml.etree.ElementTree as ET
from xml.dom import minidom
import cairosvg
from datetime import datetime
import tempfile
import shutil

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
        
        # Extract personal info from medical_info
        personal_info = medical_info.get('personal_info', '')
        personal_info_dict = {}
        for item in personal_info.split(', '):
            if ':' in item:
                key, value = item.split(': ', 1)
                personal_info_dict[key] = value
        
        # Extract healthcare providers
        healthcare_providers = medical_info.get('healthcare_providers', '')
        primary_doctor = None
        for provider in healthcare_providers.split('; '):
            if 'Is Primary Care: true' in provider:
                primary_doctor = provider.split(', ')[0].split(': ')[1]
                break
        
        # Generate certificate ID
        certificate_id = f"ATH-{datetime.now().strftime('%Y%m%d')}-{general_info.get('Aadhar Card Number', '')[:4]}"
        
        # Create verification status
        verification_status = {
            "status": "Verified",
            "verified_by": primary_doctor or "Sports Medicine Authority",
            "verification_date": datetime.now().strftime("%d %B %Y")
        }
        
        # Create athlete details
        athlete_details = {
            "blood_group": personal_info_dict.get('Blood Group', 'Not Specified'),
            "height": personal_info_dict.get('Height', 'Not Specified'),
            "weight": personal_info_dict.get('Weight', 'Not Specified'),
            "sport_category": "Sports Medicine"  # Default category
        }
        
        # Create CertificateData object
        return CertificateData(
            athlete_name=general_info.get('Full Name', ''),
            date_of_birth=general_info.get('Date of Birth', ''),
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
           "personal_info": "Full Name: X, Date of Birth: Y, Blood Group: Z, ...",
           "healthcare_providers": "Name: Dr. X, Specialty: Y, Is Primary Care: true/false; ...",
           ...
       }
   }
   
   The agent will automatically transform this data into the required certificate format.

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
CA_model = OpenAIModel(model_name=os.getenv("OPENAI_MODEL_NAME"), openai_client=CA_client)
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
    """Creates an HTML template for the certificate using a simple table structure"""
    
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
                font-family: Arial, sans-serif;
                background: white;
                width: 1200px;
                height: 800px;
                display: flex;
                justify-content: center;
                align-items: center;
            }}
            .certificate {{
                width: 1100px;
                height: 700px;
                position: relative;
                background: linear-gradient(to bottom right, #ffffff, #f8f9fa);
            }}
            .border-decoration {{
                position: absolute;
                top: 0;
                left: 0;
                right: 0;
                bottom: 0;
                border: 2px solid #3498db;
                border-radius: 10px;
                background: linear-gradient(135deg, rgba(52, 152, 219, 0.1) 0%, rgba(255, 255, 255, 0) 50%);
            }}
            .inner-border {{
                position: absolute;
                top: 20px;
                left: 20px;
                right: 20px;
                bottom: 20px;
                border: 1px solid #bdc3c7;
                border-radius: 8px;
                padding: 40px;
            }}
            .header {{
                text-align: center;
                margin-bottom: 40px;
                position: relative;
                padding-bottom: 30px;
                background: linear-gradient(to right, transparent, rgba(52, 152, 219, 0.1), transparent);
                border-radius: 8px;
            }}
            .header:after {{
                content: '';
                position: absolute;
                bottom: 0;
                left: 50%;
                transform: translateX(-50%);
                width: 60%;
                height: 3px;
                background: linear-gradient(to right, transparent, #3498db, transparent);
            }}
            .title {{
                font-size: 42px;
                color: #2c3e50;
                margin-bottom: 15px;
                font-weight: bold;
                text-transform: uppercase;
                letter-spacing: 2px;
                text-shadow: 1px 1px 2px rgba(0,0,0,0.1);
            }}
            .certificate-id {{
                font-size: 16px;
                color: #666;
                letter-spacing: 1px;
            }}
            .content {{
                display: flex;
                justify-content: space-between;
                margin: 0;
                gap: 40px;
                height: 450px;
                position: relative;
                z-index: 1;
            }}
            .section {{
                flex: 1;
                background: white;
                padding: 25px;
                border-radius: 8px;
                border: 1px solid #3498db;
                display: flex;
                flex-direction: column;
            }}
            .section-title {{
                font-size: 22px;
                color: #2c3e50;
                padding-bottom: 12px;
                margin-bottom: 25px;
                border-bottom: 2px solid #3498db;
                font-weight: bold;
                background: linear-gradient(to right, #2c3e50, #3498db);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }}
            .field {{
                margin-bottom: 25px;
                padding: 0 15px;
            }}
            .field:last-child {{
                margin-bottom: 0;
            }}
            .label {{
                font-size: 14px;
                color: #666;
                margin-bottom: 10px;
                text-transform: uppercase;
                letter-spacing: 1px;
            }}
            .value {{
                font-size: 17px;
                color: #2c3e50;
                font-weight: bold;
                padding: 5px 0;
            }}
            .footer {{
                position: absolute;
                bottom: 60px;
                left: 60px;
                right: 60px;
                display: flex;
                justify-content: space-between;
                align-items: flex-end;
            }}
            .signature {{
                text-align: left;
                min-width: 200px;
                border-top: 1px solid #3498db;
                padding-top: 10px;
            }}
            .seal {{
                position: relative;
                width: 100px;
                height: 100px;
                margin-bottom: 20px;
            }}
            .seal::before {{
                content: '';
                position: absolute;
                top: 0;
                left: 0;
                right: 0;
                bottom: 0;
                border: 2px solid #3498db;
                border-radius: 50%;
            }}
            .seal::after {{
                content: '';
                position: absolute;
                top: 5px;
                left: 5px;
                right: 5px;
                bottom: 5px;
                border: 1px solid #3498db;
                border-radius: 50%;
            }}
            .seal-text {{
                position: absolute;
                top: 50%;
                left: 50%;
                transform: translate(-50%, -50%);
                color: #3498db;
                font-weight: bold;
                font-size: 14px;
                text-align: center;
                width: 100%;
            }}
            .date {{
                text-align: right;
                min-width: 200px;
                border-top: 1px solid #3498db;
                padding-top: 10px;
            }}
        </style>
    </head>
    <body>
        <div class="certificate">
            <div class="border-decoration"></div>
            <div class="inner-border">
                <div class="header">
                    <div class="title">Athlete Verification Certificate</div>
                    <div class="certificate-id">Certificate ID: {certificate_data.certificate_id}</div>
                </div>
                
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
                
                <div class="footer">
                    <div class="signature">
                        <div class="label">Verification Officer</div>
                        <div class="value">{certificate_data.verification_status["verified_by"]}</div>
                    </div>
                    <div class="seal">
                        <div class="seal-text">OFFICIAL SEAL</div>
                    </div>
                    <div class="date">
                        <div class="value">Date: {certificate_data.verification_status["verification_date"]}</div>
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
