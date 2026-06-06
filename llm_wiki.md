# LearnVis — Developer & LLM Wiki

Welcome! This wiki is a highly dense, comprehensive technical blueprint of the **LearnVis** codebase, designed specifically for future LLMs, AI agents, and engineers. It documents our architecture, database schemas, LangGraph state machines, custom compiler shims, UI workflows, and critical developer guidelines.

---

## 🚀 1. The Core Mission

**LearnVis** is an AI-powered visual learning platform built for **final-year undergraduate engineering students**. 
* **The Problem:** Many engineering students struggle to visualize abstract mathematical concepts, process flows, and system architectures from vague, derivation-heavy textbook definitions.
* **The Solution:** LearnVis extracts information from uploaded engineering PDFs, builds exhaustive, deeply nested mind maps (using React Flow), and generates high-fidelity **Manim (Community Edition)** animations on-the-fly to explain specific concepts visually.

---

## 🏛️ 2. Architectural Blueprint

LearnVis is organized as a decoupled mono-repo:
```
LEARNVIS/
├── backend/                  # FastAPI + Gemini SDK + Manim CE + LangGraph + Supabase
│   ├── app/                  # Modular backend app package
│   │   ├── clients.py        # Lazy-loaded singletons for Gemini & Supabase clients
│   │   ├── config.py         # Centralized configuration & environment variables
│   │   ├── db.py             # Database CRUD (upserts, success/failure nodes logging)
│   │   ├── gemini.py         # Prompts system & model fallback executors
│   │   ├── manim_engine.py   # Manim code execution, sanitization, and shims
│   │   ├── models.py         # Pydantic schemas for request validation
│   │   ├── storage.py        # Supabase Storage helper (uploads/lists)
│   │   └── video_graph.py    # LangGraph State Machine for self-repair pipeline
│   ├── main.py               # Main API router and route wiring
│   ├── mindmap_generator.py  # Syllabus context budget builder & PDF mindmap creator
│   ├── pdf_processor.py      # PyPDF2 extraction, LangChain chunker, Gemini embeddings
│   └── requirements.txt      # Backend Python dependencies
│
└── frontend/                 # Next.js 16 + React Flow + TailwindCSS v4 + Framer Motion
    ├── src/
    │   ├── app/
    │   │   ├── globals.css   # Main Tailwind styling & font settings
    │   │   ├── layout.tsx    # Root layout & page metadata
    │   │   └── page.tsx      # Main application dashboard (PDF upload, chat, mindmap canvas)
    │   ├── components/
    │   │   ├── MindmapCanvas.tsx        # React Flow custom canvas & controls
    │   │   ├── MindmapNodeComponent.tsx # Custom Node Renderer (colors based on generation state)
    │   │   └── ui/                      # shadcn-like modular components
    │   └── lib/              # Client utilities
    └── package.json          # Node dependencies & dev scripts
```

### High-Level Data & Execution Flow
```mermaid
graph TD
    User([User]) -->|Uploads PDF| FE[Next.js Frontend]
    FE -->|POST /upload-pdf| BE[FastAPI Backend]
    BE -->|1. Parse & Chunk| PDF[pdf_processor.py]
    PDF -->|2. Embeddings gemini-embedding-001| GEM[Gemini API]
    PDF -->|3. Store Chunks & Vectors| DB[(Supabase Database)]
    
    FE -->|POST /generate-mindmap| BE
    BE -->|Query Chunks| DB
    BE -->|Context Budget & Prompt| MM[mindmap_generator.py]
    MM -->|Generate JSON gemma-4-31b-it| GEM
    MM -->|Store Structured Mindmap| DB
    DB -->|Return Canvas Data| FE
    
    FE -->|Click Node to Generate Video| BE
    BE -->|POST /generate-node-video-stream| LG[LangGraph Self-Reflection & Repair Loop]
    LG -->|Compile python code| Manim[manim_engine.py]
    Manim -->|Execution failure & error details| LG
    LG -->|Auto-repair attempt| GEM
    Manim -->|Execution success| Bucket[(Supabase Storage Buckets)]
    BE -->|NDJSON Event Stream| FE
```

---

## 💾 3. Database Schema & Storage Buckets

LearnVis integrates with **Supabase** for relational storage (with `pgvector` enabled for chunk retrieval) and file storage.

### A. Database Tables

#### 1. `documents`
Stores metadata of uploaded source files.
* `id` (`UUID` / `TEXT`, Primary Key)
* `filename` (`TEXT`): Original name of the uploaded PDF file.
* `storage_path` (`TEXT`): Key locating the PDF in the `pdfs` Supabase storage bucket.
* `page_count` (`INTEGER`): Total number of pages.
* `total_chunks` (`INTEGER`): Number of split chunks stored in the system.
* `created_at` (`TIMESTAMP WITH TIME ZONE`, Default: `now()`)

#### 2. `document_chunks`
Stores text segments and high-dimensional semantic embeddings.
* `id` (`BIGINT`, Primary Key, Auto-incrementing)
* `document_id` (`UUID` / `TEXT`, Foreign Key pointing to `documents.id`)
* `content` (`TEXT`): The text chunk segment (approx. 1500 characters, built with overlap).
* `chunk_index` (`INTEGER`): Order index within the document.
* `embedding` (`VECTOR(768)`): Semantic vector representation generated via `gemini-embedding-001`.

#### 3. `mindmaps`
Stores structured nested hierarchical topic tree.
* `document_id` (`UUID` / `TEXT`, Primary Key, Foreign Key pointing to `documents.id`)
* `mindmap_data` (`JSON`): Hierarchical tree containing:
  * `title`: Unified topic title.
  * `root`: Root node containing `"id"`, `"label"`, `"description"`, and a nested array of `"children"`.
* `created_at` (`TIMESTAMP WITH TIME ZONE`, Default: `now()`)

#### 4. `node_videos`
Caches the results, generated descriptions, and rendering metadata for each mindmap node.
* `id` (`BIGINT`, Primary Key, Auto-incrementing)
* `mindmap_id` (`TEXT` / `UUID`, Foreign Key pointing to `mindmaps.document_id`)
* `node_id` (`TEXT`): Unique node ID inside the mindmap hierarchy tree (e.g., `b1_2_1`).
* `node_label` (`TEXT`): Short descriptive title of the concept (2-5 words).
* `description` (`TEXT`): Detailed textbook-level explanation. Includes embedded Manim code and rendering metadata inside HTML comment tags:
  * `<!-- MANIM_CODE_START -->...<!-- MANIM_CODE_END -->`
  * `<!-- MANIM_ERROR_START -->...<!-- MANIM_ERROR_END -->` (if rendering failed)
* `video_storage_path` (`TEXT`): Key locating the rendered MP4 file in the `videos` storage bucket.
* `video_url` (`TEXT`): Public access URL for the MP4 video. Set to `NULL` if all repair attempts failed.
* `created_at` (`TIMESTAMP WITH TIME ZONE`, Default: `now()`)

### B. Storage Buckets
* **`pdfs`**: Holds raw user-uploaded PDF files under paths like `uploads/{uuid}_{filename}.pdf`.
* **`videos`**: Holds rendered MP4 animations under two main folders:
  * `chat_videos/`: General prompt-based animations (e.g., `quantum_mechanics_20260531_081937_a4f10a.mp4`).
  * `node_videos/{mindmap_id}/{node_id}_{uuid}.mp4`: Specific mindmap topic nodes.

---

## 🔄 4. LangGraph Self-Reflection & Auto-Repair Pipeline

The video rendering system is built as a **LangGraph State Machine** to prevent bad code generation from throwing server errors. If Manim reports compilation issues (e.g. syntax errors, layout collisions, invalid math strings), the system automatically routes back to a repair node, injecting the CLI traceback as feedback to Gemini.

### Graph Architecture (`backend/app/video_graph.py`)

The graph states and transitions are defined as follows:

```
  (Start)
     │
     ▼
┌──────────────┐
│obtain_details│  --> Loads node label, brief description, and source PDF chunks context.
└──────┬───────┘
       │
       ▼
┌──────────────┐
│  build_code  │  --> Triggers initial Gemini prompt to generate Manim CE Python script.
└──────┬───────┘
       │
       ▼
┌──────────────┐
│ render_code  │  --> Sanitizes generated code and executes Manim CLI in a subprocess.
└──────┬───────┘
       │
       ├─────────── [ok == True] ────────────┐
       │                                     │
   [ok == False]                             │
       │                                     │
       ▼                                     ▼
┌──────────────┐                       ┌───────────┐
│should_repair?│                       │    END    │
└──────┬───────┘                       └───────────┘
       │                                     ▲
       ├───── [attempts >= max_repairs] ─────┤
       │                                     (Failure - Saves details & traceback)
   [attempts < max_repairs]
       │
       ▼
┌──────────────┐
│ repair_code  │  --> Feeds current script and Manim CLI stderr to Gemini for reflection.
└──────┬───────┘
       │
       └─────────────────────────────────────┘
```

### Graph Variables & Configuration
* **State Struct (`VideoState`)**:
  * `client`: lazy-loaded Gemini client context.
  * `model_id`: model selected for rendering.
  * `code`: active Python script.
  * `attempts`: tracking active repairs (limit: `MAX_REPAIR_ATTEMPTS = 2`).
  * `stages`: list of human-readable stages to stream to the UI (e.g., "Rendering the animation engine output").
  * `failed`: boolean flag indicating rendering state.
  * `render_error`: contains raw `stderr` captured from failed compiler runs.
* **Streaming Endpoint (`/generate-node-video-stream`)**:
  Uses a FastAPI `StreamingResponse` to push NDJSON server-sent events (`{"type": "stage", "stage": "..."}` or `{"type": "done", "data": ...}`) as the LangGraph state progresses.

---

## 🛠️ 5. Hallucination Shims & Code Sanitization

AI models frequently hallucinate deprecated or non-standard Manim methods. The module `backend/app/manim_engine.py` dynamically post-processes all code blocks returned by Gemini prior to running the subprocess, injecting polyfills to maintain execution safety:

```python
def sanitize_code(code: str) -> str:
    # Shim 1: Polyfill for non-standard Polyline object
    if "Polyline" in code:
        shim = (
            "\n# Polyfill: Polyline\n"
            "class Polyline(VMobject):\n"
            "    def __init__(self, *points, **kwargs):\n"
            "        super().__init__(**kwargs)\n"
            "        if len(points) >= 2:\n"
            "            import numpy as np\n"
            "            pts = [np.array(p) if not hasattr(p, '__len__') or len(p) != 3 else np.array(p) for p in points]\n"
            "            self.set_points_as_corners(pts)\n"
        )
        code = code.replace("from manim import *", f"from manim import *{shim}")

    # Shim 2: Polyfill for non-standard DashedCircle object
    if "DashedCircle" in code:
        shim = (
            "\n# Polyfill: DashedCircle\n"
            "class DashedCircle(DashedVMobject):\n"
            "    def __init__(self, radius=1.0, num_dashes=15, **kwargs):\n"
            "        super().__init__(Circle(radius=radius), num_dashes=num_dashes, **kwargs)\n"
        )
        code = code.replace("from manim import *", f"from manim import *{shim}")

    # Shim 3: Ensure numpy shorthand "np" is imported if models use it in arrays
    if "np." in code and "import numpy" not in code:
        code = "import numpy as np\n" + code

    return code
```

---

## 🎨 6. Next.js 16 & React Flow Frontend

The frontend uses `@xyflow/react` (React Flow) for displaying the interactive, auto-positioned concept map. 

### Custom Node States (`frontend/src/components/MindmapNodeComponent.tsx`)
Nodes are visual indicators of progress, styled based on their compilation states:
1. **Root Node**: Large, linear-gradient dark theme (`bg-gradient-to-br from-[#4B5563] to-[#1F2937]`), centered text, white lettering with a large brain icon.
2. **Ungenerated Nodes (Red Theme)**: Indicates that no video has been generated for this concept yet. Styled with a light red background (`#FEF2F2`), red border (`#EF4444`), and dark red text (`#B91C1C`).
3. **Generated Nodes (Green Theme)**: Indicates that the video generation is successful and cached. Styled with a light green background (`#F0FDF4`), emerald border (`#10B981`), and dark green text (`#15803D`).
4. **Layout**: Node coordinates are generated on-the-fly via **Dagre** (`dagre` library) utilizing a horizontal, balanced, left-to-right grid algorithm (`rankdir: 'LR'`) to avoid overlapping node boxes.

---

## 🚨 7. CRITICAL GUIDELINES FOR LLMs (Must-Read Gotchas)

If you are a model working on this codebase, you **MUST** adhere to the following rigid rules. Neglecting these will break animations or cause server crashes.

### A. LaTeX Math String Safety
Manim Community Edition relies on LaTeX to parse mathematical notation. Models frequently output invalid escape sequences in Python.
1. **Always use raw strings** for math strings (e.g., `MathTex(r"\alpha + \beta = \gamma")` or `Tex(r"The field $\vec{B}$")`).
2. **NEVER use Python line escapes (`\n`)** inside LaTeX equations or text blocks. For multiline equations or text linebreaks, always use the double backslash `\\` (e.g., `MathTex(r"A = B \\ C = D")`).
3. Keep mathematical notation textbook-level. Do not use advanced PhD derivations; final-year undergrads value clarity over long algebraic manipulation.

### B. Mobject Alignment and Layout Safety
By default, all objects placed on a Manim Scene (e.g. `Circle`, `Rectangle`, `Text`, `MathTex`) are drawn exactly at the center `(0, 0)`.
1. **NEVER let elements default-stack.** Multiple objects will overlay and become completely illegible.
2. **Always position objects explicitly** using `.shift()`, `.to_edge()`, or `.next_to()`.
3. For collections of text or equations, group them into a `VGroup` and align them vertically:
   ```python
   text_group = VGroup(line1, line2, line3).arrange(DOWN, aligned_edge=LEFT, buff=0.4)
   ```
4. Place axes/coordinate systems on one half of the viewport and text/formulas on the other half to avoid collisions.

### C. Gemini Model Fallback Pattern (`app/gemini.py`)
Gemini API calls are susceptible to occasional `503 UNAVAILABLE` errors.
1. **Never make bare Gemini calls** inside routes or processors.
2. Always import and call `call_with_fallback(client, model_id, contents, system_instruction)` or `_run_graph_with_fallback(...)`.
3. This utility will automatically fall back sequentially through the `MODEL_CATALOG` (`gemma-4-31b-it`, `gemini-3.5-flash`, `gemini-3-flash-preview`, `gemini-3.1-flash-lite`, `gemini-2.5-flash`) if a service disruption occurs.

### D. Single-Source Database Logic
1. Avoid writing raw Supabase client code across different files.
2. All database queries, insertions, node logs, and file path mappings **MUST** be placed or imported from `backend/app/db.py`.

### E. Environment Variable Rule
1. Do not use `os.getenv` directly in operational submodules.
2. **Always** import variables (`SUPABASE_URL`, `SUPABASE_ANON_KEY`, `GEMINI_API_KEY`, etc.) from `backend/app/config.py` to ensure correct loading of dotenv and unified defaults.

---

## 🛠️ 8. How to Spin Up & Develop

### Prerequisites
* Python 3.10+
* Node.js 18+
* System Dependencies: **Manim** CE. On Linux systems, install Cairo, Pango, and FFmpeg (e.g. `sudo apt install libcairo2-dev libpango1.0-dev ffmpeg`).

### 1. Run the FastAPI Backend
```bash
cd backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```
Ensure your `backend/.env` has:
```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_ANON_KEY=your-anon-key
GEMINI_API_KEY=AIzaSy...
```
Then launch:
```bash
python main.py
```
* **Swagger Documentation:** `http://localhost:8000/docs`

### 2. Run the Next.js Frontend
```bash
cd frontend
npm ci
npm run dev
```
Open `http://localhost:3000` in your web browser.

---

## 📝 9. Summary of Key Files to Modify for Common Tasks

* **Adding a new LLM model to the catalog?** Modify `MODEL_CATALOG` in `backend/app/config.py`.
* **Fixing video rendering issues or adding a new Manim shim?** Update `sanitize_code()` in `backend/app/manim_engine.py`.
* **Modifying the auto-repair loop prompt?** Edit `build_repair_prompt()` in `backend/app/gemini.py`.
* **Adjusting mindmap density or level rules?** Modify `MINDMAP_SYSTEM_PROMPT` in `backend/mindmap_generator.py`.
* **Tweaking React Flow node appearance or handles?** Modify `MindmapNodeComponent` in `frontend/src/components/MindmapNodeComponent.tsx`.

---
*Wiki maintained by LearnVis Core Team. Read, respect, and build visual-first learning experiences!*
