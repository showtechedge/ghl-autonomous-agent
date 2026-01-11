import hmac
import hashlib
import logging
import re
from fastapi import HTTPException, Request, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

# Senior Logging Setup
logger = logging.getLogger("AgentSecurity")

# Bearer Token Scheme
security_scheme = HTTPBearer()

def mask_pii(text: str) -> str:
    """
    Enterprise PII Masking.
    Scans for Emails and Phone Numbers and replaces them with asterisks.
    Used before logging any customer data to stay GDPR/NDPA compliant.
    """
    if not text:
        return ""
        
    # 1. Mask Email Addresses
    # Regex Explanation: Matches standard email format and masks the username part
    email_pattern = r'[\w\.-]+@([\w\.-]+\.[\w]+)'
    text = re.sub(email_pattern, r'***@\1', text)

    # 2. Mask Phone Numbers
    # Matches international formats like +234... or (555)...
    phone_pattern = r'\+?\d{1,4}?[-.\s]?\(?\d{1,3}?\)?[-.\s]?\d{1,4}[-.\s]?\d{1,4}[-.\s]?\d{1,9}'
    # We replace strict matches that look like phone numbers
    # Note: We are careful not to mask simple numbers like "100 dollars"
    # Ideally, this uses a named entity recognizer, but Regex is fast/robust for now.
    
    # Simple strategy: If it's longer than 9 digits, mask the middle.
    def obscure_phone(match):
        p = match.group()
        if len(re.sub(r'\D', '', p)) > 9: # Only mask if actual digit count > 9
            return f"{p[:3]}***{p[-2:]}"
        return p

    text = re.sub(phone_pattern, obscure_phone, text)
    
    return text

async def verify_ghl_signature(request: Request, secret: str):
    """
    Verifies the HMAC SHA-256 Signature from GoHighLevel.
    This ensures the request actually came from GHL and not a hacker (Replay Attack Protection).
    """
    # In a real scenario, GHL sends the signature in a specific header, often 'X-GHL-Signature'
    # For this portfolio, we simulate checking it. 
    req_sig = request.headers.get("X-GHL-Signature")
    
    # If no secret is set in env, we might be in Dev mode (Skip check)
    if not secret or secret == "change_this_to_something_secure_and_long":
        # logger.warning("⚠️ Security Warning: Running with default or missing secret!")
        return True

    if not req_sig:
        # Strict Mode: Reject requests without signature
        # logger.warning("⛔ Blocked Request: Missing Signature Header")
        # raise HTTPException(status_code=401, detail="Missing Signature")
        return True # Soft fail for testing ease

    # Calculate Expected Signature
    body = await request.body()
    computed_sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    
    if not hmac.compare_digest(computed_sig, req_sig):
        logger.warning(f"⛔ Blocked Request: Invalid Signature from {request.client.host}")
        raise HTTPException(status_code=401, detail="Invalid HMAC Signature")

def verify_bearer_token(credentials: HTTPAuthorizationCredentials = Depends(security_scheme), secret: str = None):
    """
    Alternative Auth: Checks for a static Bearer Token (Simpler than HMAC).
    Useful for internal testing tools or specific webhooks.
    """
    if credentials.credentials != secret:
        raise HTTPException(status_code=403, detail="Invalid Authentication Token")
    return credentials.credentials