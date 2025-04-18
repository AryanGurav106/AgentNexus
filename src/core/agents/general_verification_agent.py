import asyncio
import logfire
from pydantic_ai import Agent
from pydantic import BaseModel
from pydantic_ai.settings import ModelSettings
import os
from dotenv import load_dotenv
from src.core.utils.anthropic_client import get_client
from pydantic_ai.models.anthropic import AnthropicModel
from typing import Dict, List, Optional
import httpx
import json

load_dotenv()

class VerificationOutput(BaseModel):
    verification_status: Optional[Dict[str, str]]
    errors: Optional[List[str]]

# System prompt for General Verification Agent
GVA_SYS_PROMPT = """
<agent_role>
You are an advanced General Verification Agent specializing in verifying information using government APIs and DigiLocker API.
Your task is to systematically verify the provided information and return the verification status.
</agent_role>

<tools>
1. verify_with_gov_api(info: Dict[str, str]):
   - Purpose: Verify information using government API
   - Parameters: 
     - info: Dictionary containing information to be verified
   - Returns: verification status
   - Behavior: Supports verification of personal identifiers, government-issued IDs, etc.

2. verify_with_digilocker(info: Dict[str, str]):
   - Purpose: Verify information using DigiLocker API
   - Parameters: 
     - info: Dictionary containing information to be verified
   - Returns: verification status
   - Behavior: Supports verification of documents stored in DigiLocker
</tools>

<processing_stages>
1. Information Collection: 
   - Collect information to be verified
   - Validate the format and completeness of the information

2. Verification with Government API: 
   - Call verify_with_gov_api() with the collected information
   - Handle errors and collect verification status

3. Verification with DigiLocker API:
   - Call verify_with_digilocker() with the collected information
   - Handle errors and collect verification status

4. Aggregation of Results:
   - Aggregate verification statuses from both APIs
   - Collect metadata from failed attempts

5. Validation & Error Handling:
   - Cross-verify between APIs
   - Flag conflicting information
   - Maintain error log with source references
</processing_stages>

<output_specification>
1. Final Output Structure:
   - verification_status: Dict[str, str]
     - Normalized verification status for each piece of information
     - Contextual source references
</output_specification>
"""

GVA_client = get_client()
GVA_model = AnthropicModel(model_name=os.getenv("ANTHROPIC_MODEL_NAME"), anthropic_client=GVA_client)
GVA_agent = Agent(
    model=GVA_model,
    name="General Verification Agent",
    system_prompt=GVA_SYS_PROMPT,
    result_type=VerificationOutput,
    retries=7,
    model_settings=ModelSettings(
        temperature=0.1,
    ),
)

@GVA_agent.tool_plain
async def verify_with_gov_api(info: Dict[str, str]) -> str:
    """Verifies information using government API"""
    logfire.info(f"Verifying information with government API: {info}")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:8000/api/gov/verify",
                json={"info": info},
                timeout=10.0
            )
            response.raise_for_status()
            verification_status = response.json()
            logfire.info(f"Verification status: {verification_status}")
            return json.dumps(verification_status)
    except Exception as e:
        logfire.error(f"Failed to verify information with government API: {str(e)}")
        return ""

@GVA_agent.tool_plain
async def verify_with_digilocker(info: Dict[str, str]) -> str:
    """Verifies information using DigiLocker API"""
    logfire.info(f"Verifying information with DigiLocker API: {info}")
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                "http://localhost:8000/api/digilocker/verify",
                json={"info": info},
                timeout=10.0
            )
            response.raise_for_status()
            verification_status = response.json()
            logfire.info(f"Verification status: {verification_status}")
            return json.dumps(verification_status)
    except Exception as e:
        logfire.error(f"Failed to verify information with DigiLocker API: {str(e)}")
        return ""