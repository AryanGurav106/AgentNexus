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
import xml.etree.ElementTree as ET
from xml.dom import minidom
import cairosvg
from datetime import datetime
import tempfile
import shutil

load_dotenv()

class CertificationOutput(BaseModel):
    certificate_path: Optional[str]
    errors: Optional[List[str]]

# System prompt for Certification Agent
CA_SYS_PROMPT = """
<agent_role>
You are an advanced Certification Agent specializing in generating professional medical certificates.
Your task is to create visually appealing and legally valid certificates based on verified medical information.
You are responsible for constructing appropriate XML templates and converting them to professional images.
</agent_role>

<tools>
1. generate_certificate(verified_data: Dict, output_path: str):
   - Purpose: Generate a professional medical certificate
   - Parameters: 
     - verified_data: Dictionary containing verified medical information
     - output_path: Path where the certificate should be saved
   - Returns: Path to the generated certificate
   - Behavior: Creates an XML template, converts to SVG, then to image
</tools>

<processing_stages>
1. Data Validation: 
   - Validate all required fields are present
   - Format dates and names appropriately
   - Ensure all verification statuses are positive

2. Template Generation:
   - Create XML template with professional styling
   - Include all necessary certificate elements
   - Add appropriate medical symbols and watermarks

3. Image Conversion:
   - Convert XML to SVG
   - Apply professional styling and formatting
   - Convert to high-resolution image

4. Quality Assurance:
   - Verify image quality and readability
   - Check for proper formatting
   - Ensure all elements are properly aligned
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
1. Use professional medical terminology
2. Include all verified information clearly
3. Add appropriate medical symbols and seals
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


def create_certificate_xml(verified_data: Dict) -> str:
    """Creates an XML template for the certificate"""
    
    # Create root element
    root = ET.Element("svg", xmlns="http://www.w3.org/2000/svg", width="1200", height="800")
    
    # Add background
    background = ET.SubElement(root, "rect", width="1200", height="800", fill="#f8f9fa")
    
    # Add decorative border
    border = ET.SubElement(root, "rect", x="50", y="50", width="1100", height="700", 
                          fill="none", stroke="#2c3e50", stroke_width="4")
    
    # Add header
    header = ET.SubElement(root, "text", x="600", y="150", 
                          text_anchor="middle", font_size="48", font_family="Arial", 
                          fill="#2c3e50")
    header.text = "Medical Verification Certificate"
    
    # Add certificate content
    content = ET.SubElement(root, "g", transform="translate(100, 200)")
    
    # Add patient information
    patient_info = [
        ("Patient Name:", verified_data.get("patient_name", "N/A")),
        ("Date of Birth:", verified_data.get("date_of_birth", "N/A")),
        ("Verification Date:", datetime.now().strftime("%B %d, %Y")),
        ("Certificate ID:", verified_data.get("certificate_id", "N/A")),
    ]
    
    y_offset = 0
    for label, value in patient_info:
        label_text = ET.SubElement(content, "text", x="0", y=str(y_offset),
                                 font_size="24", font_family="Arial", fill="#2c3e50")
        label_text.text = f"{label} {value}"
        y_offset += 40
    
    # Add verification details
    verification_section = ET.SubElement(content, "g", transform=f"translate(0, {y_offset + 40})")
    verification_header = ET.SubElement(verification_section, "text", x="0", y="0",
                                      font_size="28", font_family="Arial", fill="#2c3e50")
    verification_header.text = "Verification Details:"
    
    y_offset += 80
    for key, value in verified_data.get("verification_status", {}).items():
        detail = ET.SubElement(content, "text", x="0", y=str(y_offset),
                             font_size="20", font_family="Arial", fill="#2c3e50")
        detail.text = f"{key}: {value}"
        y_offset += 30
    
    # Add footer with signatures
    footer = ET.SubElement(root, "g", transform="translate(100, 700)")
    
    # Add verification officer signature
    officer = ET.SubElement(footer, "text", x="0", y="0",
                           font_size="20", font_family="Arial", fill="#2c3e50")
    officer.text = "Verification Officer: _________________"
    
    # Add date
    date = ET.SubElement(footer, "text", x="0", y="30",
                        font_size="20", font_family="Arial", fill="#2c3e50")
    date.text = f"Date: {datetime.now().strftime('%B %d, %Y')}"
    
    # Convert to string with pretty printing
    xmlstr = minidom.parseString(ET.tostring(root)).toprettyxml(indent="   ")
    return xmlstr

@CA_agent.tool_plain
async def generate_certificate(verified_data: Dict, output_path: str) -> str:
    """Generates a professional medical certificate
    
    Args:
        verified_data: Dictionary containing verified medical information
        output_path: Path where the certificate should be saved
    """
    
    logfire.info(f"Generating certificate for patient: {verified_data.get('patient_name', 'Unknown')}")
    
    try:
        # Create certificates directory if it doesn't exist
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # Create temporary directory for intermediate files
        with tempfile.TemporaryDirectory() as temp_dir:
            # Generate XML template
            xml_content = create_certificate_xml(verified_data)
            xml_path = os.path.join(temp_dir, "certificate.xml")
            
            with open(xml_path, "w") as f:
                f.write(xml_content)
            
            # Convert XML to SVG
            svg_path = os.path.join(temp_dir, "certificate.svg")
            # Note: In a real implementation, you would use a proper XML to SVG converter
            # For now, we'll just copy the XML content
            shutil.copy2(xml_path, svg_path)
            
            # Convert SVG to PNG using cairosvg
            png_path = os.path.join(temp_dir, "certificate.png")
            cairosvg.svg2png(url=svg_path, write_to=png_path, output_width=1200, output_height=800)
            
            # Copy final certificate to output path
            shutil.copy2(png_path, output_path)
            
            logfire.info(f"Certificate generated successfully at: {output_path}")
            return output_path
            
    except Exception as e:
        logfire.error(f"Failed to generate certificate: {str(e)}")
        return f"Error: {str(e)}"
