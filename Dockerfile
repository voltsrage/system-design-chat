FROM python:3.11-slim

WORKDIR /app

# Build arg lets you optionally pass the key at build time.
ARG OPENAI_API_KEY

# Runtime env var can be overridden with `docker run -e`.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    GRADIO_SERVER_NAME=0.0.0.0 \
    GRADIO_SERVER_PORT=7860 \
    OPENAI_API_KEY=${OPENAI_API_KEY}

COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 7860

CMD ["python", "app.py"]
