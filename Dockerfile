FROM python:3.11-slim

WORKDIR /app

# Optional layout-aware document parser. Disabled by default to keep the EC2 image
# small; enable with INSTALL_DOCLING=true after sizing the instance for OCR.
ARG INSTALL_DOCLING=false

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    libgomp1 \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt
RUN if [ "$INSTALL_DOCLING" = "true" ]; then pip install --no-cache-dir docling==2.151.1; fi

# Copy application
COPY . .

# Create uploads directory
RUN mkdir -p data/uploads

# Expose port
EXPOSE 8000

# Run application
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
