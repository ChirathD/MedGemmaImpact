# MedGemmaImpact

## TribunalPrep: Multi-Agent Mental Health Tribunal Simulator

**This is an experimental version; further improvements are ongoing.**

**[Experimental product demo](https://www.youtube.com/watch?v=1GAFcBT0-0c)** (YouTube)

See the [architecture diagram](#architecture) below for the system flow.

TribunalPrep is a multi-agent system that simulates a structured **Mental Health Tribunal hearing** by coordinating three role-specific agents—a **Tribunal Chair**, a **Psychiatrist**, and a **Patient**—through a central **Coordinator Agent** that governs turn-taking on every message.

![TribunalPrep interaction flow: user/patient input, Tribunal Chair and Psychiatrist agents, turn-taking loop, and final report](src/problem%20statement.drawio.png)

### Flow

1. **Coordinator**  
   When a user sends a query, the Coordinator reads the full conversation history and a set of guidelines and examples from its system prompt. It then emits **structured output** specifying which role should speak next (`tribunal_chair`, `psychiatrist`, or `patient`). This choice is persisted to shared session memory under a known key.

2. **Parallel role agents**  
   Three parallel agents each run a **before_agent_callback** that reads this value from state: the two non-selected agents exit silently without calling the LLM; the designated agent proceeds.

3. **Psychiatrist & MedGemma**  
   The **Psychiatrist** agent is powered by **MedGemma** (Google’s Health AI Developer Foundations, HAI-DEF) and is responsible for clinically grounded, evidence-based testimony.

4. **Tools & data**  
   Both the **Tribunal Chair** and **Psychiatrist** have tool access to a **Supabase** backend, so they can fetch live patient records and hearing participant information that hospital staff can update before the hearing.

5. **Answer Formatter**  
   A final **Answer Formatter** agent consolidates the single non-empty response from the parallel group into a structured `{speaker, message}` object, which is appended to conversation history and returned to the client.

This cycle repeats turn by turn until the Coordinator determines that **termination criteria** have been met (e.g. all four legal criteria have been explored).

### Architecture

![TribunalPrep architecture: Coordinator (Gemini 3.1), Next Speaker state memory, parallel Tribunal Chair (Gemini 3.1), Psychiatrist (MedGemma 1.5 4B), and Patient agents; Final Response and If Patient loop](src/Architecture.drawio.png)

### Technical feasibility

The system is technically feasible because every component is production-ready, already integrated in the codebase, and connected via standard API calls with no custom infrastructure.

- **Orchestration** — Multi-agent logic is built on **Google’s Agent Development Kit (ADK)**. Agents are defined in Python using `Agent`, `SequentialAgent`, and `ParallelAgent` primitives with callbacks and tools.
- **Deployment** — The same code runs locally and deploys to **Google Cloud Run** via a single Dockerfile and `gcloud run deploy`. Cloud Run provides scaling, HTTPS, and logging.
- **Data** — Patient records and hearing participant data live in **Supabase**. The Chair and Psychiatrist agents fetch them with plain HTTPS GET calls to Storage object URLs. Hospital staff can update data at any time in the Supabase Dashboard without code or developer involvement.
- **Psychiatrist model** — When it is the Psychiatrist’s turn, the model switches to **MedGemma 1.5**, a publicly available, medically focused language model served via **Vertex AI**.
- **Speech** — Each agent response is sent to **Google Cloud Text-to-Speech** (gemini-2.5-flash-tts) with role-specific voice profiles for the Tribunal Chair and Psychiatrist. A single synchronous API call returns MP3 audio; only the TTS API and the correct Cloud Run service-account permissions are required.

### Curated datasources

We curate the following Hugging Face datasets for psychiatric and medical multi-hop reasoning and assessment:

| Dataset | Description |
|--------|-------------|
| [**multi-hop-psychiatric-medical-assessments**](https://huggingface.co/datasets/ChirathD/multi-hop-psychiatric-medical-assessments) | ~1.54k train examples (Parquet). Multi-hop psychiatric and medical assessment items (e.g. psychopharmacology, mood disorders, drug interactions, toxicity) with structured prompts and correct-answer reasoning. |
| [**multi-hop-psychiatric-medical-assessments-test-data**](https://huggingface.co/datasets/ChirathD/multi-hop-psychiatric-medical-assessments-test-data) | 50 test examples (Parquet). Held-out test set for the same multi-hop psychiatric/medical assessment format. |

---

### Disclaimer 

This project and TribunalPrep are provided for **research, education and preparation purposes only**. They do not constitute legal, medical, psychiatric or clinical advice. The simulator is not a substitute for actual Mental Health Tribunal proceedings, qualified legal representation, or treatment by registered health practitioners. Laws and tribunal processes differ across Australian states and territories and in other countries; users worldwide must rely on their own advisers and the applicable legislation in their jurisdiction. No warranty or guarantee is given. Use is at your own risk.
