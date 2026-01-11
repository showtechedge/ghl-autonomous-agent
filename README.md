# 🤖 GHL Autonomous Agent (Enterprise Edition)
### Built by Showtechedge

A proprietary **Decision-Making AI Engine** designed to replace static auto-responders. 

Unlike standard chatbots, this system acts as a **24/7 Sales Concierge** that qualifies leads, handles objections, and executes CRM actions autonomously, while adhering to strict **Corporate Policy Guardrails**.

### 🌟 Enterprise Capabilities
* **🧠 Multi-Model Brain:** "Provider Agnostic" architecture allows switching between **Google Gemini (GenAI SDK)**, **OpenAI (GPT-4)**, or **DeepSeek** via simple config changes.
* **🛡️ Zero-Trust Security:** Features **HMAC Signature Verification**, **Prompt Injection blocking**, and **PII Masking** (GDPR Compliant).
* **⚡ Self-Healing Infrastructure:** Implements **Exponential Backoff Retries** (Tenacity) to maintain uptime even during AI provider outages.
* **🛑 Infinite Loop Guard:** Hardcoded logic detects and neutralizes "Bot-vs-Bot" loops, protecting your API credit balance.

---

## ⚙️ How It Works (The "Black Box")

1.  **Ingest & Verify:**
    * The system receives the Webhook from GoHighLevel.
    * It validates the cryptographic signature and scans for **Malicious Prompts**.
    * **Trace IDs** are assigned to every request for full observability.

2.  **The Decision Engine:**
    * **Intent Classifier:** Deterministically identifies intent (e.g., *Pricing, Booking, Risk, Opt-Out*).
    * **Context Builder:** Injects business-specific data (Offer, Tone, Rules) into the prompt.
    * **AI Generation:** Calls the LLM Provider using an async, non-blocking pipeline.

3.  **The Safety Layer:**
    * Before sending, the **Guardrail System** scans the AI's draft.
    * It blocks unauthorized promises (e.g., "Refunds") and ensures professional tone.

4.  **Execution:**
    * The approved message is pushed back to GHL via API.

---

## 🛠 Deployment & Configuration

**1. Environment Variables (.env)**
Select your AI Provider and secure your keys. 
*Note: We use the new Google GenAI SDK.*

```bash
# --- SERVER ---
PORT=8000
WEBHOOK_SECRET=your_secure_secret

# --- AI PROVIDER (gemini, openai, or deepseek) ---
AI_PROVIDER=gemini
GEMINI_API_KEY=AIzaSy...
GEMINI_MODEL=gemini-flash-latest  # <--- CRITICAL: Defines the model version
```

**2. Installation**
```bash
pip install -r requirements.txt
```

**3. Run the Server**
```bash
python main.py
```

**4. Verify Integrity**
Run the included simulator to test Guardrails and Loop Protection:
```bash
python test_agent.py
```

---

**© 2026 Showtechedge. All Rights Reserved.**
