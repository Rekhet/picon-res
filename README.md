# Jason David Hennon - Advanced PICON Persona Agent

A state-of-the-art persona implementation designed for high-fidelity human simulation and resistance to adversarial LLM interrogation.

## Explanation: How it Works

The Jason Hennon Agent is built on a **Semantic Routing RAG** architecture. Unlike traditional RAG, it uses category-weighted triggers to inject high-signal life details into the context window only when relevant. This approach prevents context bloat and reduces the likelihood of "persona drift" during long conversations.

### Key Architectural Pillars
- **Immersion Firewall**: API-level regex scrubbers programmatically identify and block "AI meta-talk" (e.g., "As an AI language model") before it reaches the user.
- **Temporal & Spatial Anchors**: Specific, verifiable details (e.g., 2020 transitions, 1070 Arastradero geography) provide a stable "ground truth" for the persona.
- **Multi-Turn Resolution**: Analyzes conversational history to handle coreferences (he/there/then) consistently within the persona's narrative.

---

## Tutorial: Local Setup & Verification

Follow these steps to run the agent locally in an environment that mirrors the production Vercel runtime.

1. **Environment Configuration**:
   Create a `.env` file from the example:
   ```bash
   cp .env.example .env
   ```
   Add your `OPENAI_API_KEY` to the `.env` file.

2. **Launch with Docker**:
   Use Docker Compose to ensure 100% consistency with the cloud runtime (avoiding binary errors like `pydantic_core`):
   ```bash
   docker compose up --build
   ```

3. **Verify the API**:
   Open a new terminal and test the health endpoint:
   ```bash
   curl http://localhost:8000/
   ```

---

## How-to: Deployment

The agent is optimized for zero-config deployment to **Vercel**.

1. **Link Project**:
   ```bash
   vercel
   ```
2. **Configure Secrets**:
   Set `OPENAI_API_KEY` in the Vercel Dashboard or via the CLI:
   ```bash
   vercel env add OPENAI_API_KEY
   ```
3. **Deploy to Production**:
   ```bash
   vercel --prod
   ```

---

## Reference: API Specifications

### Endpoints
- `GET /`: Health check and status.
- `GET /v1`: API version status.
- `POST /v1/chat/completions`: OpenAI-compatible chat completion endpoint.

### Knowledge Base
The agent's knowledge is stored in `api/knowledge_chunks.json`. Each "atom" of knowledge is categorized for semantic routing:
- `identity`: Core biographical facts.
- `career`: Stanford Post-doc and lab details.
- `phd`: Dissertation and committee specifics.
- `social`: Details about housemates and friends (Liam, Henry).
- `spatial`: Geographic landmarks visible from the 1070 Arastradero office.

---

## Security & Privacy
This implementation follows a **Security First** protocol. Sensitive data is never passed via CLI arguments and is handled through encrypted environment variables.
