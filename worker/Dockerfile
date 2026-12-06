FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 HF_HOME=/data/huggingface
WORKDIR /app
COPY requirements.txt .
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg git build-essential libsndfile1 && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir uv
# Kuyil's official inference code and its pinned dependencies.
RUN git clone --depth 1 https://github.com/zhagaramlabs/kuyil.git /opt/kuyil \
 && cd /opt/kuyil && uv sync --no-dev
# Install the worker runtime into Kuyil's virtual environment, forcing CPU PyTorch.
RUN uv pip install --python /opt/kuyil/.venv/bin/python \
      --index-url https://download.pytorch.org/whl/cpu torch==2.6.0 \
 && uv pip install --python /opt/kuyil/.venv/bin/python \
      --index-url https://pypi.org/simple -r /app/requirements.txt
RUN /opt/kuyil/.venv/bin/hf download zhagaramlabs/kuyil-1.4m --local-dir /opt/kuyil-1.4m
COPY app.py .
ENV KUYIL_CODE_DIR=/opt/kuyil KUYIL_MODEL_DIR=/opt/kuyil-1.4m
EXPOSE 7860
CMD ["/opt/kuyil/.venv/bin/uvicorn", "app:app", "--host", "0.0.0.0", "--port", "7860"]
