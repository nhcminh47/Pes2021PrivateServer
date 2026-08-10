FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .

ENV PYTHONUNBUFFERED=1 DB_PATH=/data/pes2021.db
VOLUME ["/data"]
CMD ["python", "-m", "server_tcp.main"]
