FROM python:3.12-slim

# Install system dependencies for weasyprint and other libs
RUN apt-get update && apt-get install -y \
    python3-pip \
    libpangocairo-1.0-0 \
    libpango-1.0-0 \
    libharfbuzz0b \
    libjpeg-dev \
    libpng-dev \
    libffi-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application
COPY . .

# Cloud Run expects the app to listen on the port provided by the PORT env var
# We will override this in the command or use a wrapper.
EXPOSE 8080

CMD ["sh", "-c", "uvicorn main:app --host 0.0.0.0 --port ${PORT:-8080}"]
