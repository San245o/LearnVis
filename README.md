# LEARNVIS (LearnVis)

LearnVis is a full-stack application designed for engineering students who struggle to visualize complex mathematical and engineering concepts from dense textbook definitions. By combining **Retrieval-Augmented Generation (RAG)**, **Agentic Code Generation**, and the **Manim** animation library, LearnVis automatically transforms static PDF textbooks into deeply nested, interactive mind maps and self-generating video animations.

- **Backend (`backend/`)**: FastAPI server that coordinates document processing, RAG pipelines, and a LangGraph-based agentic pipeline for generating and repairing Manim code using Google's Gemini models.
- **Frontend (`frontend/`)**: Next.js UI for uploading documents, exploring generated mind maps, entering custom prompts, and previewing rendered educational videos.

output:
<img width="1310" height="670" alt="image" src="https://github.com/user-attachments/assets/046c6836-f4a4-440f-a3e2-49965b1b10d3" />

<img width="850" height="651" alt="image" src="https://github.com/user-attachments/assets/c542cb7d-cbef-43b0-9877-4e78fe85d565" />

<img width="1305" height="657" alt="image" src="https://github.com/user-attachments/assets/017ca8fc-5e81-42e9-93ae-508637be4e88" />

https://github.com/user-attachments/assets/8a1d2b03-558b-4248-bfd9-bf5c2c80e43c

---

## 🧠 Architecture Overview

LearnVis goes beyond simple Q&A by implementing a robust RAG and agentic video generation pipeline, heavily powered by the Gemini API.

### 🤖 How the Gemini API is Used
LearnVis leverages multiple distinct Gemini models for specialized tasks to balance performance, cost, and coding capabilities:
1. **Vector Embeddings (`gemini-embedding-001`)**: Used during PDF ingestion to convert document chunks into 768-dimensional vectors for Supabase `pgvector` semantic search.
2. **Mind Map Schema & RAG (`gemma-4-31b-it` or `gemma-4-31b`)**: Large-context models are used to ingest the entire chunked textbook and dynamically generate an exhaustive, deeply nested JSON schema (the mind map). It's also used to write textbook-level descriptions and LaTeX formulas for each node by grounding itself in retrieved RAG context.
3. **Agentic Code Generation (`gemini-2.5-flash` / `gemini-2.0-flash/` / `gemini-3-flash` / `gemini-3.5-flash`)**: Fast, high-reasoning models are used in the LangGraph pipeline to translate the node's RAG context into valid Manim Python code. If the code fails to run, these models analyze the error trace and rewrite the script.

### 1. RAG (Retrieval-Augmented Generation) Pipeline
When a user uploads a PDF textbook:
* **Extraction & Chunking**: The text is extracted via `PyPDF2` and chunked semantically using LangChain's `RecursiveCharacterTextSplitter`.
* **Embedding**: Chunks are passed through the Gemini Embeddings API and stored in Supabase.
* **Deep Mind Map Generation**: A Gemini model evaluates the entire document structure to produce an exhaustive, multi-level JSON mind map (often 5+ levels deep) representing all key concepts, formulas, and definitions.
* **Contextual Explanations**: When a user selects a node, pgvector similarity search retrieves the most relevant textbook chunks to ground the Gemini-generated explanations, ensuring hallucination-free, textbook-accurate definitions.

### 2. Agentic Video Generation Pipeline
LearnVis uses a **LangGraph-based self-healing agentic pipeline** (`video_graph.py`) to ensure Gemini-generated Manim scripts actually render:
1. **Context Gathering**: Gathers the RAG-generated node description, specific LaTeX formulas, and visual layout instructions.
2. **Code Generation**: Gemini is prompted to write Manim Python code to animate the concept.
3. **Execution & Rendering**: The backend executes the untrusted Python code in a controlled local environment.
4. **Agentic Self-Repair**: If Manim encounters a compilation or rendering error (e.g., a syntax error or a missing animation property), the error trace (`stderr`) is captured and fed back into Gemini. The agent attempts to fix its own code and re-render. This loop repeats until successful or a max attempt limit is reached.
5. **Streaming**: Real-time progress updates (e.g., "Building code", "Rendering", "Repairing code") are streamed to the frontend via NDJSON.

---

## 🛠 Prerequisites

- **Python 3** (for backend & Manim)
- **Node.js + npm** (for frontend)
- **A Gemini API key** (set in `GEMINI_API_KEY`)
- **Supabase Project** (for Postgres + pgvector + storage)
- **Manim System Dependencies**: Required to actually render the videos locally. On Linux, this typically requires Cairo/Pango (e.g. `pangocairo`) to be available via your OS package manager.

---
