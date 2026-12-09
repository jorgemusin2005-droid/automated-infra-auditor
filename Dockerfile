FROM python:3.11-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY main.py /app/main.py
COPY examples/ /app/examples/
USER 65532:65532
ENTRYPOINT ["python", "/app/main.py"]
