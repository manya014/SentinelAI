# Use official Python lightweight image
FROM python:3.10-slim

# Set environment variables for memory optimization
# OMP_NUM_THREADS and MKL_NUM_THREADS reduce memory usage for CPU inference
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    ENVIRONMENT=production \
    OMP_NUM_THREADS=1 \
    MKL_NUM_THREADS=1 \
    SENTENCE_TRANSFORMERS_HOME=/app/data/models

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Explicitly install PyTorch CPU version first to prevent pulling heavy CUDA libraries
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu

# Install other python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY . .

# Cache the embedding model during build time so it doesn't download at runtime and spike memory
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('BAAI/bge-small-en-v1.5', device='cpu')"

# Expose port
EXPOSE 8000

# Start command
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
