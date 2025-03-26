import logfire
from agents.medical_agent import MVA_agent

logfire.configure(send_to_logfire='if-token-present', scrubbing=False)

report_text = """MEDICAL REPORT VERIFICATION REQUEST
=================================

Report Details:
-------------
Report ID: MRV-{int(time.time())}
Date: {current_date}
Patient Name: John Doe
Patient ID: P123456789
Date of Birth: 1990-05-15
Gender: Male

Report Type: Blood Test Results
Laboratory: HealthCare Diagnostics
Test Date: {current_date}

Test Results:
------------
1. Complete Blood Count (CBC)
   - Hemoglobin: 14.2 g/dL (Normal: 13.5-17.5)
   - White Blood Cells: 7.5 x10^9/L (Normal: 4.5-11.0)
   - Platelets: 250 x10^9/L (Normal: 150-450)

2. Basic Metabolic Panel
   - Sodium: 140 mEq/L (Normal: 135-145)
   - Potassium: 4.0 mEq/L (Normal: 3.5-5.0)
   - Chloride: 102 mEq/L (Normal: 96-106)
   - CO2: 24 mEq/L (Normal: 23-29)

3. Liver Function Tests
   - ALT: 25 U/L (Normal: 7-56)
   - AST: 24 U/L (Normal: 10-40)
   - Alkaline Phosphatase: 70 U/L (Normal: 44-147)

Interpretation:
--------------
All test results are within normal reference ranges. No significant abnormalities detected.

Patient Consent:
--------------
I, John Doe, hereby authorize the verification of this medical report by the healthcare provider.

Signature: _________________

Contact Information:
------------------
For verification queries, please contact our healthcare provider email below:
Email: yathharth.k1708@gmail.com
Phone: (555) 123-4567
"""

result = MVA_agent.run_sync(
    user_prompt=f"Verify the medical report {report_text}"
)
    
logfire.info(f"result.data.verification_status: {result.data.verification_status}")
logfire.info(f"result.data.errors: {result.data.errors}")
