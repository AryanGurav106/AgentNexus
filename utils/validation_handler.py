from typing import Dict, List, Optional, Tuple
from enum import Enum
import json
import logfire

class ValidationDecision(Enum):
    ACCEPT = "accept"
    PARTIAL_REJECT = "partial_reject"
    COMPLETE_REJECT = "complete_reject"

class VerificationType(Enum):
    GENERAL = "general"
    MEDICAL = "medical"
    BOTH = "both"

class ValidationResult:
    def __init__(
        self,
        decision: ValidationDecision,
        reason: Optional[str] = None,
        additional_info_needed: Optional[List[str]] = None,
        verification_type: Optional[VerificationType] = None
    ):
        self.decision = decision
        self.reason = reason
        self.additional_info_needed = additional_info_needed
        self.verification_type = verification_type

    def to_dict(self) -> Dict:
        return {
            "decision": self.decision.value,
            "reason": self.reason,
            "additional_info_needed": self.additional_info_needed,
            "verification_type": self.verification_type.value if self.verification_type else None
        }

    @classmethod
    def from_dict(cls, data: Dict) -> 'ValidationResult':
        return cls(
            decision=ValidationDecision(data["decision"]),
            reason=data.get("reason"),
            additional_info_needed=data.get("additional_info_needed"),
            verification_type=VerificationType(data["verification_type"]) if data.get("verification_type") else None
        )

class ValidationHandler:
    def __init__(self, use_terminal: bool = True):
        self.use_terminal = use_terminal

    def display_verification_results(
        self,
        general_verification: Dict,
        medical_verification: Dict,
        general_info: Dict,
        medical_info: Dict
    ) -> None:
        """Display verification results in a formatted way"""
        if self.use_terminal:
            print("\n=== Verification Results ===")
            print("\nGeneral Information:")
            print(json.dumps(general_info, indent=2))
            print("\nGeneral Verification:")
            print(json.dumps(general_verification, indent=2))
            print("\nMedical Information:")
            print(json.dumps(medical_info, indent=2))
            print("\nMedical Verification:")
            print(json.dumps(medical_verification, indent=2))
            print("\n=== End of Results ===\n")

    def get_validation_decision(self) -> ValidationResult:
        """Get validation decision from user"""
        if self.use_terminal:
            while True:
                print("\nPlease choose your decision:")
                print("1. Accept and continue")
                print("2. Reject partially and request additional information")
                print("3. Reject completely")
                
                choice = input("\nEnter your choice (1-3): ").strip()
                
                if choice == "1":
                    return ValidationResult(ValidationDecision.ACCEPT)
                
                elif choice == "2":
                    print("\nWhich verification needs to be re-run?")
                    print("1. General verification only")
                    print("2. Medical verification only")
                    print("3. Both verifications")
                    verif_choice = input("\nEnter your choice (1-3): ").strip()
                    
                    verification_type = None
                    if verif_choice == "1":
                        verification_type = VerificationType.GENERAL
                    elif verif_choice == "2":
                        verification_type = VerificationType.MEDICAL
                    elif verif_choice == "3":
                        verification_type = VerificationType.BOTH
                    else:
                        print("Invalid verification type choice. Please try again.")
                        continue
                    
                    print("\nEnter additional information needed (comma-separated):")
                    additional_info = [item.strip() for item in input().split(",")]
                    print("\nEnter reason for partial rejection:")
                    reason = input().strip()
                    return ValidationResult(
                        ValidationDecision.PARTIAL_REJECT,
                        reason=reason,
                        additional_info_needed=additional_info,
                        verification_type=verification_type
                    )
                
                elif choice == "3":
                    print("\nEnter reason for complete rejection:")
                    reason = input().strip()
                    return ValidationResult(
                        ValidationDecision.COMPLETE_REJECT,
                        reason=reason
                    )
                
                else:
                    print("Invalid choice. Please try again.")

    def handle_validation_result(self, result: ValidationResult) -> Tuple[bool, Optional[str], Optional[List[str]], Optional[VerificationType]]:
        """Handle the validation result and return appropriate action"""
        if result.decision == ValidationDecision.ACCEPT:
            logfire.info("Validation accepted. Proceeding to next step.")
            return True, None, None, None
        
        elif result.decision == ValidationDecision.PARTIAL_REJECT:
            logfire.warn(f"Partial rejection: {result.reason}")
            logfire.info(f"Additional information needed: {result.additional_info_needed}")
            logfire.info(f"Verification type: {result.verification_type}")
            return False, result.reason, result.additional_info_needed, result.verification_type
        
        else:  # COMPLETE_REJECT
            logfire.error(f"Complete rejection: {result.reason}")
            return False, result.reason, None, None 