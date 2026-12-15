
FROM node:22-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends python3 && \
    rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /sandbox

COPY runner.py /sandbox/runner.py

USER 65534:65534

ENTRYPOINT ["python3", "-I", "/sandbox/runner.py"]
