FROM python:3.12-slim

ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1

WORKDIR /app

# Install yt-dlp from pinned local submodule plus wrapper runtime deps.
COPY third_party/yt-dlp /opt/yt-dlp
RUN pip install --upgrade pip && \
    pip install /opt/yt-dlp fastapi uvicorn

COPY services/ytdlp-wrapper /app

EXPOSE 8090
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8090"]
