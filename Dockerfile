FROM python:3.12-slim

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

# The pipeline executes SQL files at runtime, so include the SQL directory.
COPY src/ ./src/
COPY sql/ ./sql/

# Monthly CSV filenames are supplied as arguments when the container runs.
ENTRYPOINT ["python", "src/run_pipeline.py"]
