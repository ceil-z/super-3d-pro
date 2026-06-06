# Super 3D Pro — Backend

This is the core backend for Super 3D Pro, providing a FastAPI web server with GPU-accelerated 3D model generation.

## Tech Stack

- **Framework**: FastAPI (Python)
- **3D Engine**: TripoSR (Transformer-based LRM)
- **Rendering**: Three.js (WebGL) + PyTor3D
- **Mesh Processing**: trimesh, Open3D, xatlas

## Local Development

```bash
cd backend
python -m venv venv
# Windows: venv\Scripts\activate
# Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
python main.py
```

## API Endpoints

- `GET /` — WebUI
- `POST /generate/combined` — Submit generation task
- `GET /status/{task_id}` — Poll task status
- `POST /rate_task` — Rate a generated model
- `GET /files/{path}` — Serve generated assets

## Environment Variables

| Variable | Description |
|----------|-------------|
| `AGNES_API_KEY` | API key for Agnes services (optional) |
