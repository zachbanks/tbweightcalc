# ---------------------------------------------------------
# 1. Base Python image
# ---------------------------------------------------------
FROM python:3.11-slim

# ---------------------------------------------------------
# 2. Install system libs for WeasyPrint + fonts + tools
# ---------------------------------------------------------
RUN apt-get update && apt-get install -y --no-install-recommends \
    libcairo2 \
    pango1.0-tools \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    libgobject-2.0-0 \
    libffi8 \
    libxml2 \
    libxslt1.1 \
    shared-mime-info \
    fonts-dejavu-core \
    wget \
    unzip \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# ---------------------------------------------------------
# 3. Set working directory
# ---------------------------------------------------------
WORKDIR /app

# ---------------------------------------------------------
# 4. Copy project files into image
# ---------------------------------------------------------
COPY . .

# ---------------------------------------------------------
# 5. Install Python dependencies
# ---------------------------------------------------------

# ---------------------------------------------------------
# 6. Default command
# ---------------------------------------------------------
CMD ["python", "cli.py"]
