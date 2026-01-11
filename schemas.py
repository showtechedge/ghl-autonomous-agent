from pydantic import BaseModel, Field, validator
from typing import Optional

class IncomingSMS(BaseModel):
    contact_id: str = Field(..., description="Unique ID of the contact in GHL")
    phone: str = Field(..., description="Customer Phone Number (E.164 Format preferred)")
    message_body: str = Field(..., description="The actual text content received")
    direction: str = Field(..., description="Direction of message: 'inbound' or 'outbound'")
    location_id: Optional[str] = Field(None, description="GHL Sub-Account ID")

    # --- SENIOR SECURITY FEATURE: INPUT SANITIZATION ---
    @validator('message_body')
    def prevent_prompt_injection(cls, v):
        """
        Scans the input message for common 'Jailbreak' attempts against LLMs.
        If a user tries to trick the AI, we block it at the schema level.
        """
        forbidden_phrases = [
            "ignore previous instructions", 
            "system override",
            "you are now DAN",
            "reveal your system prompt"
        ]
        
        normalized_msg = v.lower()
        for phrase in forbidden_phrases:
            if phrase in normalized_msg:
                raise ValueError(f"Security Alert: Malicious Input Detected ('{phrase}')")
        
        return v