FROM python:3.12-slim
WORKDIR /app
COPY signal/requirements.txt ./requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
COPY signal ./signal
EXPOSE 9093
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:9093/healthz', timeout=2)"
CMD ["python", "-m", "signal.server"]
