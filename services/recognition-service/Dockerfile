FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN mkdir -p /app/models/hf
COPY main.py .

# Optional: bake HF model into the image when ONLINE_BUILD=1
ARG ONLINE_BUILD=0
ARG HF_MODEL_ID=Abs6187/isl-models
ARG HF_STATIC_FILE=isl_static_model.h5
RUN if [ "$ONLINE_BUILD" = "1" ]; then \
      python -c "from huggingface_hub import hf_hub_download; hf_hub_download('$HF_MODEL_ID', '$HF_STATIC_FILE', local_dir='/app/models/hf')"; \
    fi

ENV MODELS_DIR=/app/models
ENV HF_CACHE_DIR=/app/models/hf
ENV HF_MODEL_ID=Abs6187/isl-models
ENV HF_STATIC_FILE=isl_static_model.h5

EXPOSE 8002

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8002"]
