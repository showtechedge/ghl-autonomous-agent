import os
import sys
import logging
import uuid
import json
import asyncio
from contextvars import ContextVar
from fastapi import FastAPI, Request, BackgroundTasks, Depends
from dotenv import load_dotenv
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address

# Custom Modules
from brain import AgentBrain
from schemas import IncomingSMS
from security import verify_ghl_signature, mask_pii

# --- SETUP & CONFIG ---
load_dotenv()

# Windows Console Encoding Fix
if sys.platform.startswith('win'):
    try: sys.stdout.reconfigure(encoding='utf-8')
    except: pass

# --- SENIOR OBSERVABILITY (Crash-Proof) ---
# Context Variable to hold the Trace ID
trace_id_var = ContextVar("trace_id", default="SYSTEM")

class TraceFilter(logging.Filter):
    """
    Ensures every log record has a 'trace_id' attribute.
    If none exists in the context, it defaults to 'SYSTEM'.
    """
    def filter(self, record):
        # This is the fix: Safely get the ID, or default to SYSTEM
        record.trace_id = trace_id_var.get("SYSTEM")
        return True

# 1. Create the Console Handler (The thing that prints to screen)
console_handler = logging.StreamHandler(sys.stdout)
# 2. Attach the Filter to the Handler (So IT applies to EVERYTHING, not just our code)
console_handler.addFilter(TraceFilter())
# 3. Set the Format that expects the trace_id
formatter = logging.Formatter('%(asctime)s - [%(levelname)s] - [Trace: %(trace_id)s] - %(message)s')
console_handler.setFormatter(formatter)

# 4. Configure the Root Logger to use our safe handler
root_logger = logging.getLogger()
root_logger.setLevel(logging.INFO)
# Clear existing handlers to prevent duplicates/crashes
if root_logger.handlers:
    root_logger.handlers = []
root_logger.addHandler(console_handler)

logger = logging.getLogger("Orchestrator")

# --- APP INITIALIZATION ---
app = FastAPI(title="GHL Enterprise Autonomous Agent", version="2.5.0")
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter

# Fail Fast: If Brain Config is bad, crash immediately so we know
try:
    brain = AgentBrain()
except Exception as e:
    logger.critical(f"🔥 FATAL: Brain Init Failed: {e}")
    sys.exit(1)

# --- MOCK GHL ADAPTER ---
def mock_ghl_update(contact_id: str, message: str):
    """
    Simulates the API call to GoHighLevel to send the SMS reply.
    In Production, this uses 'requests.post' with the Location & API Keys.
    """
    payload = {
        "type": "SMS",
        "contactId": contact_id,
        "message": message,
        "locationId": os.getenv("GHL_LOCATION_ID", "loc_mock_123")
    }
    
    print("\n" + "="*50)
    print(f"🚀 [MOCK] OUTBOUND API REQUEST TO GHL:")
    print(f"🔗 URL: https://services.leadconnectorhq.com/conversations/messages")
    print(f"🔑 Auth: Bearer {os.getenv('GHL_API_KEY', 'ghl_mock_key')[:5]}***")
    print(f"📦 Payload: {json.dumps(payload, indent=2)}")
    print("="*50 + "\n")
    
    logger.info(f"✅ GHL API: Reply sent to {contact_id}")

# --- BACKGROUND WORKER ---
async def process_conversation(payload: IncomingSMS, trace_id: str):
    # Set the Trace ID for this thread context
    trace_id_var.set(trace_id)
    
    masked_msg = mask_pii(payload.message_body)
    logger.info(f"📩 Processing SMS from {payload.contact_id}: '{masked_msg}'")
    
    # Context Mock (In prod, fetch from GHL)
    context = {"business_name": "Showtechedge Agency"}
    
    # Think (Brain)
    reply = await brain.generate_reply(payload.message_body, context)
    
    # Act (Mock Adapter)
    mock_ghl_update(payload.contact_id, reply)

# --- API ENDPOINTS ---
@app.post("/webhook/incoming")
@limiter.limit("60/minute")
async def handle_webhook(
    request: Request, 
    payload: IncomingSMS, 
    background_tasks: BackgroundTasks
):
    # 1. Generate Request ID
    req_id = str(uuid.uuid4())[:8]
    trace_id_var.set(req_id) 

    # 2. Loop Protection
    if payload.direction == "outbound":
        logger.info("🛑 Loop Protection: Ignoring outbound message.")
        return {"status": "ignored", "reason": "outbound_message"}

    # 3. Queue Background Task
    background_tasks.add_task(process_conversation, payload, req_id)
    
    logger.info("✅ Webhook Accepted. Queued for processing.")
    return {"status": "queued", "trace_id": req_id}

# --- ENTRY POINT ---
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 8000))
    print(f"🤖 Enterprise Agent Online on Port {port}")
    print(f"🔧 Active Provider: {os.getenv('AI_PROVIDER', 'Unknown').upper()}")
    uvicorn.run(app, host="0.0.0.0", port=port)