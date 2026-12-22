FROM python:3.12-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir \
    fastapi==0.135.1 \
    uvicorn[standard]==0.41.0 \
    python-multipart==0.0.22 \
    pydantic==2.12.5 \
    pillow==12.1.1 \
    opencv-python-headless==4.13.0.92 \
    numpy==2.4.2 \
    --extra-index-url https://download.pytorch.org/whl/cpu \
    torch \
    torchvision \
    ultralytics==8.4.23

COPY backend /app/backend
COPY frontend /app/frontend
COPY models /app/models

WORKDIR /app/backend

ENV DETECTOR=yolo
ENV YOLO_MODEL_PATH=/app/models/best.pt

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
