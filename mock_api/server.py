from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Dict, Optional
import uvicorn
from datetime import datetime

app = FastAPI()

class VerificationRequest(BaseModel):
    info: Dict[str, str]

@app.post("/api/gov/verify")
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

@app.post("/api/digilocker/verify")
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

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000) 