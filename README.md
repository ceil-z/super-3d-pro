# Super 3D Pro

> **Next-Gen Local 3D Generation Studio** — Turn images and text into high-quality 3D models with GPU-accelerated local inference.

![Super 3D Pro Demo](https://media1.giphy.com/media/v1.Y2lkPTc5MGI3NjExY3MwYm9xcTRjZzc1anEwMTVja2RqZ2U1aGo5Nm5ybThxenhlazNyeCZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/jjl60m5LscUcrt9TcF/giphy.gif)

---

## Features

- **Zero-Cost Local Compute** — Leverage your own GPU for offline 3D inference. No pay-per-use APIs, no VPN required, works 100% offline.
- **PBR Material Optimization** — Built-in UV unwrapping and texture baking. Eliminates the "muddy low-poly" look of traditional LRM models.
- **Industrial LOD Pipeline** — Supports up to 512 grid resolution. Open3D decimation for silky-smooth web previews.
- **Physical Coordinate Alignment** — Exported models work correctly in Blender, Unity, and Unreal Engine out of the box.
- **Hybrid Local/Cloud Architecture** — Not enough VRAM? Seamlessly switch to cloud API mode.
- **Multi-Format Export** — Export as `.glb`, `.obj` (packed with .mtl & textures), and more.
- **Mobile-Responsive WebUI** — Monitor and manage your 3D generation from any device.

---

## Quick Start

### Prerequisites

- **Python 3.10+** and `pip`
- **GPU** with 4GB+ VRAM recommended (CPU mode works but is slower)
- **OS**: Windows, Linux, or macOS

### Windows

```bash
# Double-click or run:
backend\start.bat
```

When prompted, select your network region (1 for Global, 2 for Mainland China mirrors).

### Linux / macOS

```bash
chmod +x backend/setup.sh
./backend/setup.sh
# Or use the root launcher:
chmod +x start.sh
./start.sh
```

### Docker (GPU)

```bash
# Prerequisites: Docker with NVIDIA Container Toolkit
docker compose up -d
# Open http://localhost:8888
```

### Docker (CPU-only)

```bash
# Edit docker-compose.yml, remove the deploy.resources section
docker compose up -d
```

---

## Access

Once running, open your browser to:

```
http://localhost:8888
```

You can also access the WebUI from **other devices on your local network** (mobile, tablet, etc.) by finding your computer's local IP address and using:

```
http://YOUR_LOCAL_IP:8888
```

---

## Usage Guide

### Image Preprocessing (Critical for Best Results)

To achieve professional 3D results, preprocess your images:

1. Use an image-to-image tool (Stable Diffusion, SeaArt, etc.) to transform flat 2D art into a **3D-ready render**
2. Add keywords: `"3d clay style, volumetric lighting, white background, soft shadows"`
3. Ensure images have **pure white or transparent backgrounds** with clear shadow transitions
4. **A-Pose or T-Pose** (limbs spread out) works best

**Avoid:**
- Flat 2D anime/line art (no shadows = AI cannot perceive volume)
- Thick black outlines (recognized as geometric cracks)
- Messy backgrounds or text annotations

### Hardware Requirements

| Mode | Resolution | VRAM Required | Example GPUs |
|------|-----------|--------------|--------------|
| Fast | 256 | 4GB+ | GTX 1650, RTX 3050 |
| Standard | 320 | 6-8GB | RTX 3060, RTX 4060 |
| Extreme | 512 | 12GB+ | RTX 3080, RTX 4070+ |

---

## API Keys

This project uses AI models that may require API keys:

- **Tripo API** (`tsk_` key): Optional. Used for cloud-based 3D generation when local VRAM is insufficient.
- **Agnes API**: Optional. Set via the `AGNES_API_KEY` environment variable or enter in the WebUI.

```bash
# Set API keys as environment variables before starting
export AGNES_API_KEY="your-key-here"
# Or in the WebUI, enter keys in the designated fields
```

---

## Project Structure

```
├── backend/
│   ├── main.py              # FastAPI application & WebUI
│   ├── requirements.txt     # Python dependencies
│   ├── start.bat            # Windows launcher
│   ├── setup.sh             # Linux/macOS setup script
│   ├── torchmcubes.py       # Marching cubes (CPU fallback)
│   ├── tsr/                 # TripoSR core engine
│   │   ├── system.py        # Model inference pipeline
│   │   ├── utils.py         # Helper utilities
│   │   ├── bake_texture.py  # Texture baking
│   │   └── models/          # Neural network modules
│   ├── outputs/             # Generated 3D assets
│   ├── static/              # Static assets
│   └── venv/                # Python virtual environment (created on setup)
├── Dockerfile               # Docker build
├── docker-compose.yml       # Docker Compose (GPU support)
├── start.sh                 # Cross-platform launcher
├── .gitignore
├── LICENSE                  # MIT License
└── README.md
```

---

## Mobile Access

The WebUI is fully responsive and works on mobile devices:

1. Run Super 3D Pro on your desktop/server
2. Find your computer's local IP (`ipconfig` on Windows, `ifconfig` on Linux/macOS)
3. Open `http://YOUR_IP:8888` on your phone/tablet
4. Upload images, trigger generation, and preview 3D models from anywhere on your network

> **Note**: 3D rendering performance on mobile depends on the device's browser capabilities. WebGL 2.0 is required.

---

## Troubleshooting

### "No module named torch"
Install PyTorch separately: `pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121` (CUDA) or `pip install torch torchvision` (CPU).

### "Out of memory" errors
- Start with 256 resolution
- Close other GPU-intensive applications
- Use cloud API mode if your GPU has < 4GB VRAM

### "Connection refused" on mobile
- Ensure firewall allows port 8888
- Use `0.0.0.0:8888` instead of `127.0.0.1:8888` (edit the last line in `main.py`)

---

## License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

## Disclaimer

**Super 3D Pro is provided "as is" without warranty of any kind.** Users are responsible for their hardware health during intensive AI inference. The author is not liable for any hardware damage, data loss, or legal issues arising from use of this software.

## Support

If this tool helps your workflow, consider supporting the project:
- [Buy me a coffee](https://paypal.me/ceil0703)
- Star the repo on GitHub
- Submit issues and feature requests

![Repobeats Analytics](https://repobeats.axiom.co/api/embed/d4a5fddc85ec949b9b20517c09c68209e3d87863.svg "Repobeats 分析图像")
