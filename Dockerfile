FROM python:3.15.3-slim AS builder
WORKDIR /app
COPY requirements.txt .
RUN python -m venv /opt/venv/ && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.15.3-slim
WORKDIR /app
RUN useradd -m --uid 10001 appuser
COPY --from=builder /opt/venv/ /opt/venv/
ENV PATH=/opt/venv/bin:${PATH}
COPY . .
USER 10001
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
  CMD [ "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:5000/health')"]
CMD [ "gunicorn", "-w", "2", "-b", "0.0.0.0:5000", "app:app"]