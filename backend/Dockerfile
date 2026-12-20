FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Download the embedding model at build time, not on the first request
ENV EMBED_CACHE=/app/models
RUN python -c "from embeddings import LightEmbeddings; LightEmbeddings()"

EXPOSE 8000
CMD uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}