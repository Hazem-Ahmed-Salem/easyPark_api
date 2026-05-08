# Python 3.11 base image
FROM python:3.11-slim

# Install uv
RUN pip install uv

# Improve Python performance in containers
ENV PYTHONUNBUFFERED=1
ENV UV_COMPILE_BYTECODE=1
ENV PYTHONPATH=/src

# Set working directory
WORKDIR /app

# Copy dependency files first (Docker cache optimization)
COPY pyproject.toml uv.lock ./

# Install dependencies
RUN uv sync --no-dev

# Copy application source code
COPY . .

# Expose API port
EXPOSE 8000

# Run FastAPI
CMD ["uv", "run", "uvicorn", "src.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload","--proxy-headers","--forwarded-allow-ips=*"]