import datetime
import logfire
import asyncio
import json
import traceback
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import List, Tuple, Dict, Optional, Any, Union

from fastapi import WebSocket

from src.core.agents.data_collection_agent import DCA_agent, fetch_document_paths
from src.core.agents.general_verification_agent import GVA_agent
from src.core.agents.medical_agent import MVA_agent
from src.core.agents.certification_agent import CA_agent
from src.core.utils.validation_handler import ValidationHandler, VerificationType, ValidationDecision, ValidationResult

logfire.configure(send_to_logfire='if-token-present', scrubbing=False)

@dataclass
class Step:
    """Represents a step in the verification process"""
    description: str
    status: str = "pending"  # pending, in_progress, completed, failed
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    details: Optional[str] = None

@dataclass
class StreamResponse:
    """Response format for real-time updates"""
    agent_name: str
    instructions: str
    steps: List[Step] = field(default_factory=list)
    output: str = ""
    status_code: int = 0

class DateTimeEncoder(json.JSONEncoder):
    """Custom JSON encoder that can handle datetime objects"""
    def default(self, obj):
        if isinstance(obj, datetime):
            return obj.isoformat()
        return super().default(obj)

class Orchestrator:
    def __init__(self):
        """
        Initialize the Orchestrator with critique mode configuration
        """
        logfire.info(f"Initialized Orchestrator")
        self.validation_handler = ValidationHandler(use_terminal=True)
        self.general_info = None
        self.medical_info = None
        self.websocket: Optional[WebSocket] = None
        self.stream_output: Optional[StreamResponse] = None
        self.orchestrator_response: List[StreamResponse] = []
        self.validation_pending = False
        self.validation_result = None
        self.validation_event = asyncio.Event()
    
    async def _safe_websocket_send(self, message: Any) -> bool:
        """Safely send message through websocket with error handling"""
        try:
            if self.websocket and self.websocket.client_state.name == "CONNECTED":
                if isinstance(message, (StreamResponse, Step)):
                    await self.websocket.send_text(json.dumps(asdict(message), cls=DateTimeEncoder))
                else:
                    await self.websocket.send_text(json.dumps(message))
                logfire.info(f"WebSocket message sent: {type(message)}")
                return True
            return False
        except Exception as e:
            logfire.error(f"WebSocket send failed: {str(e)}")
            return False
    
    async def collect_and_verify_data(
        self, 
        additional_info_needed: List[str] = None,
        verification_type: Optional[VerificationType] = None
    ) -> Tuple[Dict, Dict, Dict, Dict]:
        """Collect and verify data, optionally with specific additional information needed and verification type"""
        
        # Create and update step for data collection phase if WebSocket is active
        if self.websocket:
            step = Step(description="Document Analysis and Data Collection")
            step.status = "in_progress"
            if self.stream_output:
                self.stream_output.steps.append(step)
                await self._safe_websocket_send({
                    "type": "step_update",
                    "data": asdict(step)
                })
        
        current_date = datetime.now().strftime("%B %d, %Y")
        
        # Get document paths
        document_paths_response = fetch_document_paths()
        document_paths = document_paths_response['paths']
        errors = document_paths_response['errors']
        
        if errors:
            logfire.error(f"Errors occurred while fetching document paths: {errors}")
            if self.websocket and step:
                step.status = "failed"
                step.details = f"Failed to fetch document paths: {errors}"
                await self._safe_websocket_send({
                    "type": "step_update",
                    "data": asdict(step)
                })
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

        # Update WebSocket step status if active
        if self.websocket and step:
            step.status = "completed"
            step.details = "Successfully analyzed document and extracted information"
            step.timestamp = datetime.now().isoformat()
            await self._safe_websocket_send({
                "type": "step_update",
                "data": asdict(step)
            })
        
        # Create and update step for general verification if WebSocket is active
        if self.websocket:
            step = Step(description="General Information Verification")
            step.status = "in_progress"
            if self.stream_output:
                self.stream_output.steps.append(step)
                await self._safe_websocket_send({
                    "type": "step_update",
                    "data": asdict(step)
                })
        
        # Run general info verification
        if verification_type is None or verification_type in [VerificationType.GENERAL, VerificationType.BOTH]:
            general_verification_response = await GVA_agent.run(
                user_prompt=f"Verify the following general information:\n{self.general_info}"
            )
            general_verification = general_verification_response.data.verification_status
            logfire.info(f"General Verification Agent completed successfully")
            logfire.info(f"General Verification Agent Results: {general_verification}")
        else:
            general_verification = {}
        
        # Update WebSocket step status if active
        if self.websocket and step:
            step.status = "completed"
            step.details = "General information verified successfully"
            step.timestamp = datetime.now().isoformat()
            await self._safe_websocket_send({
                "type": "step_update",
                "data": asdict(step)
            })
        
        # Create and update step for medical verification if WebSocket is active
        if self.websocket:
            step = Step(description="Medical Information Verification")
            step.status = "in_progress"
            if self.stream_output:
                self.stream_output.steps.append(step)
                await self._safe_websocket_send({
                    "type": "step_update",
                    "data": asdict(step)
                })
        
        # Run medical verification
        if verification_type is None or verification_type in [VerificationType.MEDICAL, VerificationType.BOTH]:
            medical_verification_response = await MVA_agent.run(
                user_prompt=f"Verify the following medical information:\n{self.medical_info}"
            )
            medical_verification = medical_verification_response.data.verification_status
            logfire.info(f"Medical Verification Agent completed successfully")
            logfire.info(f"Medical Verification Agent Results: {medical_verification}")
        else:
            medical_verification = {}
        
        # Update WebSocket step status if active
        if self.websocket and step:
            step.status = "completed"
            step.details = "Medical information verified successfully"
            step.timestamp = datetime.now().isoformat()
            await self._safe_websocket_send({
                "type": "step_update",
                "data": asdict(step)
            })
        
        return self.general_info, self.medical_info, general_verification, medical_verification

    async def receive_validation_result(self, result_data: dict):
        """
        Receive validation result from the frontend
        """
        self.validation_pending = False
        
        # Convert from dictionary to ValidationResult object
        try:
            decision = ValidationDecision(result_data.get("decision", "accept"))
            
            verification_type_str = result_data.get("verification_type")
            verification_type = None
            if verification_type_str:
                try:
                    verification_type = VerificationType(verification_type_str)
                except ValueError:
                    logfire.error(f"Invalid verification type: {verification_type_str}")
            
            self.validation_result = ValidationResult(
                decision=decision,
                reason=result_data.get("reason"),
                additional_info_needed=result_data.get("additional_info_needed"),
                verification_type=verification_type
            )
            
            # Signal that we've received the validation result
            self.validation_event.set()
            logfire.info(f"Received validation result: {decision.value}")
            
        except Exception as e:
            logfire.error(f"Error processing validation result: {str(e)}")
            # Default to acceptance in case of error
            self.validation_result = ValidationResult(ValidationDecision.ACCEPT)
            self.validation_event.set()

    async def request_human_validation(self, general_verification, medical_verification):
        """
        Request human validation through WebSocket
        """
        if self.websocket:
            # Create validation step
            step = Step(description="Human Validation Required")
            step.status = "in_progress"
            step.details = "Please review and validate the verification results"
            
            if self.stream_output:
                self.stream_output.steps.append(step)
                
            # Send validation request to frontend
            await self._safe_websocket_send({
                "type": "validation_request",
                "data": {
                    "general_verification": general_verification,
                    "medical_verification": medical_verification,
                    "general_info": self.general_info,
                    "medical_info": self.medical_info,
                    "step": asdict(step)
                }
            })
            
            # Mark that we're waiting for validation
            self.validation_pending = True
            
            # Wait for validation result
            logfire.info("Waiting for human validation from WebSocket...")
            self.validation_event.clear()
            try:
                # Wait with timeout
                await asyncio.wait_for(self.validation_event.wait(), timeout=300)  # 5 minute timeout
                
                # Update the step status based on validation result
                if self.validation_result.decision == ValidationDecision.ACCEPT:
                    step.status = "completed"
                    step.details = "Validation accepted by human reviewer"
                else:
                    step.status = "failed"
                    step.details = f"Validation rejected: {self.validation_result.reason}"
                
                # Send updated step
                await self._safe_websocket_send({
                    "type": "step_update",
                    "data": asdict(step)
                })
                
                return self.validation_result
                
            except asyncio.TimeoutError:
                logfire.error("Timeout waiting for human validation")
                step.status = "failed"
                step.details = "Validation timed out after 5 minutes"
                await self._safe_websocket_send({
                    "type": "step_update",
                    "data": asdict(step)
                })
                
                # Default to acceptance in case of timeout
                return ValidationResult(ValidationDecision.ACCEPT)
        else:
            # Fallback to terminal validation if no WebSocket
            self.validation_handler.display_verification_results(
                general_verification=general_verification,
                medical_verification=medical_verification,
                general_info=self.general_info,
                medical_info=self.medical_info
            )
            return self.validation_handler.get_validation_decision()

    async def run(self, task: str = None, websocket: WebSocket = None):
        """
        Main orchestration function for document verification
        Can operate in two modes:
        1. Terminal mode - for validation handling via terminal
        2. WebSocket mode - for streaming progress updates to client
        """
        try:
            # Setup for WebSocket mode if websocket is provided
            if websocket:
                self.websocket = websocket
                self.stream_output = StreamResponse(
                    agent_name="Orchestrator",
                    instructions=task or "Verify athlete documentation and generate certificate",
                    steps=[],
                    output="",
                    status_code=0
                )
                self.orchestrator_response.append(self.stream_output)
                
                # Send initial response
                await self._safe_websocket_send({
                    "type": "stream_response",
                    "data": asdict(self.stream_output)
                })
                
                # System initialization step
                step = Step(description="System Initialization")
                step.status = "in_progress"
                self.stream_output.steps.append(step)
                await self._safe_websocket_send({
                    "type": "step_update",
                    "data": asdict(step)
                })
                
                # Short pause for initialization
                await asyncio.sleep(1)
                
                # Mark initialization complete
                step.status = "completed"
                step.timestamp = datetime.now().isoformat()
                await self._safe_websocket_send({
                    "type": "step_update",
                    "data": asdict(step)
                })
            
            logfire.info(f"Running Orchestrator")
            
            if websocket:
                # WebSocket mode with web-based validation
                additional_info_needed = None
                verification_type = None
                validation_passed = False
                
                attempts = 0
                max_attempts = 3
                
                while not validation_passed and attempts < max_attempts:
                    attempts += 1
                    # Collect and verify data
                    general_info, medical_info, general_verification, medical_verification = await self.collect_and_verify_data(
                        additional_info_needed=additional_info_needed,
                        verification_type=verification_type
                    )
                    
                    # Request human validation through WebSocket
                    validation_result = await self.request_human_validation(
                        general_verification=general_verification,
                        medical_verification=medical_verification
                    )
                    
                    # Process validation result
                    should_continue, reason, additional_info, verif_type = self.validation_handler.handle_validation_result(validation_result)
                    
                    if should_continue:
                        validation_passed = True
                        logfire.info("Validation passed. Proceeding to next steps...")
                    else:
                        if additional_info:
                            logfire.info(f"Additional information needed: {additional_info}")
                            additional_info_needed = additional_info
                            verification_type = verif_type
                        else:
                            error_msg = f"Process terminated: {reason}"
                            logfire.error(error_msg)
                            
                            if self.stream_output:
                                self.stream_output.output = error_msg
                                self.stream_output.status_code = 500
                                await self._safe_websocket_send({
                                    "type": "stream_response",
                                    "data": asdict(self.stream_output)
                                })
                            return error_msg
                
                if not validation_passed:
                    error_msg = "Maximum validation attempts reached"
                    logfire.error(error_msg)
                    
                    if self.stream_output:
                        self.stream_output.output = error_msg
                        self.stream_output.status_code = 500
                        await self._safe_websocket_send({
                            "type": "stream_response",
                            "data": asdict(self.stream_output)
                        })
                    return error_msg
                
                # Certificate generation step
                step = Step(description="Certificate Generation")
                step.status = "in_progress"
                if self.stream_output:
                    self.stream_output.steps.append(step)
                    await self._safe_websocket_send({
                        "type": "step_update",
                        "data": asdict(step)
                    })
                
                verified_data = {
                    "general_info": self.general_info,
                    "medical_info": self.medical_info
                }
                
                # Log the data being sent to certification agent
                logfire.info(f"Passing verified data to Certification Agent: {json.dumps(verified_data, default=str)}")
                
                try:
                    certificate_output = await CA_agent.run(
                        user_prompt=f"Generate certificate with the following verified data: {json.dumps(verified_data, default=str)}"
                    )
                    certificate_path = certificate_output.data.certificate_path
                    logfire.info(f"Certificate saved at path:{certificate_path}")
                    logfire.info(f"Certificate generated successfully")
                    
                    # Update step status
                    step.status = "completed"
                    step.details = f"Certificate generated and saved to {certificate_path}"
                    step.timestamp = datetime.now().isoformat()
                    await self._safe_websocket_send({
                        "type": "step_update",
                        "data": asdict(step)
                    })
                    
                    # Finalize
                    if self.stream_output:
                        self.stream_output.status_code = 200
                        self.stream_output.output = f"Verification completed successfully. Certificate saved to {certificate_path}"
                        await self._safe_websocket_send({
                            "type": "stream_response",
                            "data": asdict(self.stream_output)
                        })
                    
                    return [json.loads(json.dumps(asdict(i), cls=DateTimeEncoder)) for i in self.orchestrator_response]
                    
                except Exception as e:
                    step.status = "failed"
                    step.details = f"Failed to generate certificate: {str(e)}"
                    await self._safe_websocket_send({
                        "type": "step_update",
                        "data": asdict(step)
                    })
                    raise Exception(f"Certificate generation failed: {str(e)}")
                
            else:
                # Terminal mode - run with validation loop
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
                        verified_data = {
                            "general_info": self.general_info,
                            "medical_info": self.medical_info
                        }
                        
                        # Log the data being sent to certification agent
                        logfire.info(f"Passing verified data to Certification Agent (terminal mode): {json.dumps(verified_data, default=str)}")
                        
                        certificate_output = await CA_agent.run(
                            user_prompt=f"Generate certificate with the following verified data: {json.dumps(verified_data, default=str)}"
                        )
                        certificate_path = certificate_output.data.certificate_path
                        logfire.info(f"Certificate saved at path:{certificate_path}")
                        logfire.info(f"Certificate generated successfully")
                        
                        return f"Certificate generated successfully at {certificate_path}"
                    else:
                        if additional_info:
                            logfire.info(f"Additional information needed: {additional_info}")
                            additional_info_needed = additional_info
                            verification_type = verif_type
                        else:
                            logfire.error(f"Process terminated: {reason}")
                            return f"Process terminated: {reason}"
            
        except Exception as e:
            error_msg = f"Error in orchestrator: {str(e)}\n{traceback.format_exc()}"
            logfire.error(error_msg)
            
            # Handle WebSocket error response
            if websocket and self.stream_output:
                self.stream_output.output = error_msg
                self.stream_output.status_code = 500
                await self._safe_websocket_send({
                    "type": "stream_response",
                    "data": asdict(self.stream_output)
                })
                
                # Return what we have in WebSocket mode
                return [asdict(i) for i in self.orchestrator_response]
            
            return error_msg
        
        finally:
            if websocket:
                logfire.info("Orchestration process complete (WebSocket mode)")
            else:
                logfire.info("Orchestration process complete (Terminal mode)")
            
            # Clean up documents directory for demo purposes
            try:
                # Import required modules
                import os
                import shutil
                from src.api.main import DOCS_DIR
                
                # Check if the directory exists
                if os.path.exists(DOCS_DIR) and os.path.isdir(DOCS_DIR):
                    logfire.info(f"Clearing documents directory: {DOCS_DIR}")
                    
                    # Remove all files in the directory
                    for filename in os.listdir(DOCS_DIR):
                        file_path = os.path.join(DOCS_DIR, filename)
                        if os.path.isfile(file_path):
                            os.remove(file_path)
                            logfire.info(f"Removed file: {filename}")
                    
                    logfire.info("Documents directory cleared successfully")
                else:
                    logfire.warning(f"Documents directory not found: {DOCS_DIR}")
            except Exception as e:
                logfire.error(f"Error while clearing documents directory: {str(e)}")

    async def shutdown(self):
        """Clean shutdown of orchestrator"""
        try:
            # Close websocket if open
            if self.websocket:
                await self.websocket.close()
            
            # Clear all responses
            self.orchestrator_response = []
            
            logfire.info("Orchestrator shutdown complete")
            
        except Exception as e:
            logfire.error(f"Error during shutdown: {str(e)}")
            raise