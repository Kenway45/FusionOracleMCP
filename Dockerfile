FROM python:3.11-slim

# Create a non-root user for security (best practice for production/OCI/Render)
RUN useradd -m -u 1000 mcpuser
RUN mkdir -p /app && chown mcpuser:mcpuser /app

WORKDIR /app

# Install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir mcp httpx pandas uvicorn starlette

# Copy data and source code
COPY oracle_endpoints*.csv /app/
COPY mcp_server.py /app/

# Change ownership of copied files
RUN chown -R mcpuser:mcpuser /app

# Run as non-root user
USER mcpuser

# Tell mcp_server.py to run in web server mode and listen on exactly 8000
ENV MCP_TRANSPORT=sse
ENV PORT=8000

EXPOSE 8000

# Run the server
CMD ["python", "mcp_server.py"]
