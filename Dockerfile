FROM python:3.14-slim

ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=/app/src ANONYMIZED_TELEMETRY=False GIT_PYTHON_REFRESH=quiet
WORKDIR /app

# Libraries first: this layer is only rebuilt when requirements.txt changes.
COPY requirements.txt .
RUN pip install --no-cache-dir uv==0.14.0 \
 && uv pip install --system --no-cache --only-binary :all: -r requirements.txt

# Download the small search model now, so the app starts without internet access to it.
RUN python -c "from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2 as E; E()(['warm up'])"

COPY . .
CMD ["uvicorn", "support_agents.api:app", "--host", "0.0.0.0", "--port", "8000"]
