import os
import logging
import asyncio
from google import genai  # <-- NEW 2026 STANDARD SDK
from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential

# Senior Logging
logger = logging.getLogger("AgentBrain")

class AgentBrain:
    def __init__(self):
        self.provider = os.getenv("AI_PROVIDER", "gemini").lower()
        self.client = None
        self.model_name = None
        
        # --- 1. GOOGLE GEMINI CONFIG (NEW SDK) ---
        if self.provider == "gemini":
            api_key = os.getenv("GEMINI_API_KEY")
            if not api_key: raise ValueError("GEMINI_API_KEY missing in .env")
            
            # The new SDK initializes a Client
            self.client = genai.Client(api_key=api_key)
            self.model_name = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
            logger.info(f"🧠 Brain Loaded: Google Gemini ({self.model_name})")

        # --- 2. OPENAI CONFIG ---
        elif self.provider == "openai":
            api_key = os.getenv("OPENAI_API_KEY")
            if not api_key: raise ValueError("OPENAI_API_KEY missing in .env")
            self.client = AsyncOpenAI(api_key=api_key)
            self.model_name = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")
            logger.info(f"🧠 Brain Loaded: OpenAI ({self.model_name})")

        # --- 3. DEEPSEEK / GROQ CONFIG ---
        elif self.provider in ["deepseek", "groq"]:
            api_key = os.getenv("OTHER_API_KEY")
            base_url = os.getenv("OTHER_BASE_URL")
            if not api_key or not base_url: 
                raise ValueError(f"{self.provider.upper()} keys missing in .env")
            
            self.client = AsyncOpenAI(api_key=api_key, base_url=base_url)
            self.model_name = os.getenv("OTHER_MODEL", "deepseek-chat")
            logger.info(f"🧠 Brain Loaded: {self.provider.capitalize()} ({self.model_name})")

        else:
            raise ValueError(f"Unknown AI Provider '{self.provider}'")

    def classify_intent(self, message: str) -> str:
        """Deterministic Classifier (Rule-Based)."""
        msg = message.lower()
        if any(w in msg for w in ["cost", "price", "expensive", "how much", "quote"]):
            return "PRICING_INQUIRY"
        if any(w in msg for w in ["book", "schedule", "time", "calendar", "appointment"]):
            return "BOOKING_INTENT"
        if any(w in msg for w in ["stop", "unsubscribe", "remove", "quit"]):
            return "OPT_OUT"
        if any(w in msg for w in ["refund", "scam", "sue", "complaint", "speak to manager"]):
            return "RISK_ESCALATION"
        return "GENERAL_CONVERSATION"

    def check_guardrails(self, ai_response: str) -> tuple[bool, str]:
        """Safety Layer."""
        lower_resp = ai_response.lower()
        if "refund" in lower_resp or "money back" in lower_resp:
            return False, "I cannot authorize refunds personally, but I can have a manager call you to discuss."
        if len(ai_response) > 400:
            return False, ai_response[:157] + "..."
        return True, ai_response

    # --- RETRY LOGIC (Updated for New SDK) ---
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(min=1, max=10), reraise=True)
    async def call_llm(self, system_prompt: str, user_message: str) -> str:
        """Universal Async Caller."""
        try:
            # A. Gemini Logic (New Syntax: client.aio.models.generate_content)
            if self.provider == "gemini":
                # Note: We do NOT use 'models/' prefix in the call, just the name
                model_id = self.model_name.replace("models/", "")
                
                response = await self.client.aio.models.generate_content(
                    model=model_id,
                    contents=f"SYSTEM: {system_prompt}\n\nUSER: {user_message}"
                )
                return response.text.strip()

            # B. OpenAI Logic
            else:
                response = await self.client.chat.completions.create(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_message}
                    ],
                    max_tokens=150,
                    temperature=0.7
                )
                return response.choices[0].message.content.strip()

        except Exception as e:
            logger.error(f"⚠️ LLM Failure ({self.provider}): {e}")
            raise e

    async def generate_reply(self, message: str, context: dict) -> str:
        # 1. Classify
        intent = self.classify_intent(message)
        logger.info(f"🔍 Intent Detected: {intent}")
        
        # 2. Hard Rules
        if intent == "OPT_OUT":
            return "You have been unsubscribed."
        if intent == "RISK_ESCALATION":
            return "I have flagged this for a Senior Manager."

        # 3. Dynamic Prompt
        business_name = context.get('business_name', 'Showtechedge Agency')
        system_prompt = (
            f"You are helpful support for {business_name}. "
            f"Intent: {intent}. Keep it under 160 chars."
        )

        # 4. Call AI
        try:
            raw_reply = await self.call_llm(system_prompt, message)
        except Exception:
            logger.critical("❌ AI Service Dead after 3 retries.")
            return "I am currently performing a scheduled update. Please try again later."

        # 5. Guardrails
        is_safe, final_reply = self.check_guardrails(raw_reply)
        return final_reply