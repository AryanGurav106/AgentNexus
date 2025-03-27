import datetime
import logfire
import asyncio
from core.agents.data_collection_agent import DCA_agent, fetch_document_paths
from core.agents.general_verification_agent import GVA_agent
from core.agents.medical_agent import MVA_agent
from core.agents.certification_agent import CA_agent
from core.utils.validation_handler import ValidationHandler, VerificationType
from typing import List, Tuple, Dict, Optional

logfire.configure(send_to_logfire='if-token-present', scrubbing=False)


class Orchestrator:
    def __init__(self):
        """
        Initialize the Orchestrator with critique mode configuration
        """
        logfire.info(f"Initialized Orchestrator")
        self.validation_handler = ValidationHandler(use_terminal=True)
        self.general_info = None
        self.medical_info = None
    
    async def collect_and_verify_data(
        self, 
        additional_info_needed: List[str] = None,
        verification_type: Optional[VerificationType] = None
    ) -> Tuple[Dict, Dict, Dict, Dict]:
        """Collect and verify data, optionally with specific additional information needed and verification type"""
        current_date = datetime.datetime.now().strftime("%B %d, %Y")
        
        # Get document paths
        document_paths_response = fetch_document_paths()
        document_paths = document_paths_response['paths']
        errors = document_paths_response['errors']
        
        if errors:
            logfire.error(f"Errors occurred while fetching document paths: {errors}")
            raise Exception(f"Failed to fetch document paths: {errors}")
        
        logfire.info(f"Fetched document paths: {document_paths}")
        
        # Only collect data if needed
        if verification_type is None or verification_type == VerificationType.BOTH:
            # Prepare prompt with additional info if needed
            dca_prompt = f"""Please provide the following information for the patient on {current_date}:\n
            Document Paths: {document_paths}"""
            
            if additional_info_needed:
                dca_prompt += f"\n\nAdditional Information Required:\n" + "\n".join(f"- {info}" for info in additional_info_needed)
            
            # Run data collection
            data_collection_response = await DCA_agent.run(
                user_prompt=dca_prompt
            )
            self.general_info = data_collection_response.data.general_info
            self.medical_info = data_collection_response.data.medical_details
            logfire.info(f"Data Collection Agent completed successfully")
            logfire.info(f"Data Collection Agent General Info: {self.general_info}")
            logfire.info(f"Data Collection Agent Medical: {self.medical_info}")

        # Run verifications based on type
        verification_response = None
        medical_verification_response = None

        if verification_type is None or verification_type in [VerificationType.GENERAL, VerificationType.BOTH]:
            general_verification_prompt = f"""Please verify the following information:
            General Info: {self.general_info}
            """
            verification_response = await GVA_agent.run(user_prompt=general_verification_prompt)
            logfire.info(f"General Verification completed successfully")
            logfire.info(f"General Verification Status: {verification_response.data.verification_status}")
            if verification_response.data.errors:
                logfire.error(f"General Verification Errors: {verification_response.data.errors}")

        if verification_type is None or verification_type in [VerificationType.MEDICAL, VerificationType.BOTH]:
            medical_verification_prompt = f"""Please verify the following information:
            Medical Info: {self.medical_info}
            """
            medical_verification_response = await MVA_agent.run(user_prompt=medical_verification_prompt)
            logfire.info(f"Medical Verification completed successfully")
            logfire.info(f"Medical Verification Status: {medical_verification_response.data.verification_status}")
            if medical_verification_response.data.errors:
                logfire.error(f"Medical Verification Errors: {medical_verification_response.data.errors}")

        return (
            self.general_info, 
            self.medical_info, 
            verification_response.data.verification_status if verification_response else None,
            medical_verification_response.data.verification_status if medical_verification_response else None
        )

    async def run(self):
        try:
            logfire.info(f"Running Orchestrator")
            additional_info_needed = None
            verification_type = None
            validation_passed = False

            while not validation_passed:
                # Collect and verify data
                general_info, medical_info, general_verification, medical_verification = await self.collect_and_verify_data(
                    additional_info_needed=additional_info_needed,
                    verification_type=verification_type
                )

                # Display results to human for validation
                self.validation_handler.display_verification_results(
                    general_verification=general_verification or {},
                    medical_verification=medical_verification or {},
                    general_info=self.general_info,
                    medical_info=self.medical_info
                )

                # Get human validation
                validation_result = self.validation_handler.get_validation_decision()
                should_continue, reason, additional_info, verif_type = self.validation_handler.handle_validation_result(validation_result)

                if should_continue:
                    validation_passed = True
                    logfire.info("Validation passed. Proceeding to next steps...")
                    # Add your next agent or processing steps here
                else:
                    if additional_info:
                        logfire.info(f"Additional information needed: {additional_info}")
                        additional_info_needed = additional_info
                        verification_type = verif_type
                    else:
                        logfire.error(f"Process terminated: {reason}")
                        return f"Process terminated: {reason}"
            
            verified_data = {
                "general_info": self.general_info,
                "medical_info": self.medical_info
            }
            
            certificate_output = await CA_agent.run(
                user_prompt=f"Generate certificate with verified data: {verified_data}"
            )
            logfire.info(f"Certificate saved at path:{certificate_output.data.certificate_path}")
            logfire.info(f"Certificate generated successfully")
        except Exception as e:
            logfire.error(f"Error in orchestrator: {str(e)}")
            return e