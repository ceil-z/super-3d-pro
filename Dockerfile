# =============================================
#  Super 3D Pro - Dockerfile
#  Supports CUDA GPU acceleration
# =============================================
FROM nvidia/cuda:12.1.0-runtime-ubuntu22.04

LABEL description="Super 3D Pro - Next-Gen Local 3D Generation Studio"

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive
ENV PYTHONUNBUFFERED=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    python3.10 \
    python3-pip \
    python3.10-venv \
    git \
    wget \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy backend files
COPY backend/ /app/backend/
WORKDIR /app/backend

# Create virtual environment and install dependencies
RUN python3 -m venv venv && \
    . venv/bin/activate && \
    pip install --upgrade pip && \
    pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121 && \
    pip install -r requirements.txt

# Expose port
EXPOSE 8888

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD python3 -c "import http.client; conn = http.client.HTTPConnection('localhost:8888'); conn.request('GET', '/'); resp = conn.getresponse(); exit(0 if resp.status == 200 else 1)"

# Start the application
CMD . venv/bin/activate && python3 main.py
