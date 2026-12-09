FROM gcr.io/distroless/python3-debian13:nonroot
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY main.py /app/main.py
COPY examples/ /app/examples/
USER 65532:65532
ENTRYPOINT ["/usr/bin/python3", "/app/main.py"]
