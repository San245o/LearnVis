# LEARNVIS (LearnVis)

Full-stack app that generates short Manim animations from a text prompt meant for engineering students who cant visualise maths concepts from just vague textbook definitions. Manim library helps visualising such concepts, generates a video which is available to the user.

- `backend/`: FastAPI API that calls Gemini (via `google-genai`) to generate Manim code, renders it with Manim, then serves the resulting `.mp4`.
- `frontend/`: Next.js UI for entering prompts, selecting a model, and previewing the generated video.
output:
<img width="1310" height="670" alt="image" src="https://github.com/user-attachments/assets/046c6836-f4a4-440f-a3e2-49965b1b10d3" />

<img width="850" height="651" alt="image" src="https://github.com/user-attachments/assets/c542cb7d-cbef-43b0-9877-4e78fe85d565" />

<img width="1305" height="657" alt="image" src="https://github.com/user-attachments/assets/017ca8fc-5e81-42e9-93ae-508637be4e88" />

https://github.com/user-attachments/assets/8a1d2b03-558b-4248-bfd9-bf5c2c80e43c

## Prerequisites

- Python 3
- Node.js + npm
- A Gemini API key in `GEMINI_API_KEY`
- Manim system dependencies (only needed to actually render videos). On Linux, Manim typically requires Cairo/Pango (e.g. `pangocairo`) to be available via your OS package manager.

## Quick Start

### 1) Backend (FastAPI)

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

Create `backend/.env`:

```bash
GEMINI_API_KEY=your_key_here
```

Run the API:

```bash
python main.py
```

Backend URLs:
- API: `http://localhost:8000`
- Swagger UI: `http://localhost:8000/docs`
- ReDoc: `http://localhost:8000/redoc`

### 2) Frontend (Next.js)

```bash
cd frontend
npm ci
npm run dev
```

Open `http://localhost:3000`.

Note: the frontend currently calls the backend at `http://localhost:8000` (hardcoded in `frontend/src/app/page.tsx`).

## API Overview

- `GET /models`: available Gemini model IDs and the default model.
- `POST /generate`: `{ "prompt": "...", "model": "optional-model-id" }` → `{ "video_url": "http://localhost:8000/videos/output.mp4" }`
- `GET /videos/{filename}`: serves generated videos from `backend/public_videos/`.

## Development

- Backend tests: `cd backend && python -m pytest`
- Frontend lint: `cd frontend && npm run lint`
- Frontend build: `cd frontend && npm run build`

## More Docs

- Backend details: `backend/README.md`
- Frontend details: `frontend/README.md`


output:
<img width="737" height="433" alt="image" src="https://github.com/user-attachments/assets/00b55760-51fc-4aca-ac3e-a487e97debc4" />


