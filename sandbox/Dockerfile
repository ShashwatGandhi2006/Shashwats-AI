
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /sandbox

COPY runner.py /sandbox/runner.py

USER 65534:65534

ENTRYPOINT ["python", "-I", "/sandbox/runner.py"]
