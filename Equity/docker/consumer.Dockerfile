FROM python:3.12-slim
WORKDIR /app
COPY requirements-consumer.txt .
RUN pip install --no-cache-dir -r requirements-consumer.txt
COPY src/streaming/ src/streaming/
CMD ["python", "src/streaming/consumer.py", "--forever"]