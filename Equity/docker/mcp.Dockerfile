FROM python:3.12-slim
WORKDIR /app
COPY requirements-mcp.txt .
RUN pip install --no-cache-dir -r requirements-mcp.txt
COPY src/__init__.py src/__init__.py
COPY src/mcp_server/ src/mcp_server/
CMD ["python", "-m", "src.mcp_server.server"]