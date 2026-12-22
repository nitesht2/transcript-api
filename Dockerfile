FROM python:3.13-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY pyproject.toml README.md LICENSE ./
COPY transcript_api ./transcript_api
RUN pip install --no-cache-dir .

# The speech model is downloaded on first use and kept in /models.
ENV HF_HOME=/models
RUN useradd --system --create-home app && mkdir /models && chown app /models
USER app
VOLUME /models

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD ["python", "-c", "import urllib.request as r; r.urlopen('http://127.0.0.1:8000/health', timeout=4)"]
CMD ["uvicorn", "--factory", "transcript_api.main:create_app", "--host", "0.0.0.0", "--port", "8000"]
