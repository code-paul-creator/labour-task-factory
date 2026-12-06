FROM python:3.12-slim

# Baseline of pallets/click used by this task (set with --click-ref when generating).
RUN apt-get update && apt-get install -y --no-install-recommends git \
    && rm -rf /var/lib/apt/lists/*
RUN pip install --no-cache-dir "git+https://github.com/pallets/click.git@8.2.1"

WORKDIR /app
