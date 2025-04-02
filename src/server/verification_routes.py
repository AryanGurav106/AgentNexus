from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import Dict, Optional
from datetime import datetime

router = APIRouter(prefix="/api")

class VerificationRequest(BaseModel):
    info: Dict[str, str]

@router.post("/gov/verify")
async def verify_gov(request: VerificationRequest):
    # Simulate government API verification
    return {
        "status": "success",
        "confidence": "high",
        "timestamp": datetime.utcnow().isoformat(),
        "details": {
            "match_score": 0.95,
            "verification_method": "government_database",
            "last_updated": datetime.utcnow().strftime("%Y-%m-%d")
        }
    }

@router.post("/digilocker/verify")
async def verify_digilocker(request: VerificationRequest):
    # Simulate DigiLocker API verification
    return {
        "status": "success",
        "confidence": "high",
        "timestamp": datetime.utcnow().isoformat(),
        "details": {
            "document_type": "Aadhaar",
            "verification_status": "verified",
            "last_verified": datetime.utcnow().strftime("%Y-%m-%d"),
            "issuer": "UIDAI"
        }
    } 