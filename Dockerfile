# Deep-Sea eDNA Analysis Pipeline - Production Dockerfile
# This multi-stage Docker build creates an optimized container for the
# Deep-Sea eDNA pipeline with both CNN and Transformer model support

# Build stage - for compiling dependencies and building the environment
FROM python:3.9-slim as builder

# Set build arguments
ARG ENABLE_GPU=false
ARG TORCH_VERSION=2.1.0
ARG TRANSFORMERS_VERSION=4.35.0

# Set environment variables for build
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV PIP_NO_CACHE_DIR=1
ENV PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies required for building Python packages
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    g++ \
    git \
    wget \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Upgrade pip and install wheel for faster builds
RUN pip install --upgrade pip setuptools wheel

# Copy requirements first for better caching
COPY requirements.txt /tmp/requirements.txt

# Install Python dependencies with conditional GPU support
RUN if [ "$ENABLE_GPU" = "true" ]; then \
        pip install torch==$TORCH_VERSION torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118; \
    else \
        pip install torch==$TORCH_VERSION torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu; \
    fi

# Install other dependencies
RUN pip install \
    transformers==$TRANSFORMERS_VERSION \
    tensorflow==2.19.0 \
    numpy==1.26.4 \
    scikit-learn==1.6.1 \
    matplotlib==3.8.0 \
    seaborn==0.13.0 \
    pandas==2.1.0 \
    biopython==1.84 \
    scipy==1.11.0 \
    psutil==5.9.0 \
    tqdm==4.66.0 \
    pyyaml==6.0.1 \
    click==8.1.7 \
    requests==2.31.0 \
    joblib==1.3.2

# Install any additional requirements from requirements.txt
RUN if [ -f /tmp/requirements.txt ]; then \
        pip install -r /tmp/requirements.txt; \
    fi

# Production stage - minimal image with only runtime dependencies
FROM python:3.9-slim as production

# Set production environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV DEBIAN_FRONTEND=noninteractive
ENV PIPELINE_HOME="/app"
ENV DATA_DIR="/data"
ENV MODELS_DIR="/models"
ENV OUTPUT_DIR="/output"

# Install only runtime system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libgomp1 \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgl1-mesa-glx \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Create non-root user for security
RUN groupadd -r pipeline && useradd -r -g pipeline -s /bin/bash pipeline

# Copy virtual environment from builder stage
COPY --from=builder /opt/venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Create necessary directories with proper permissions
RUN mkdir -p $PIPELINE_HOME $DATA_DIR $MODELS_DIR $OUTPUT_DIR && \
    chown -R pipeline:pipeline $PIPELINE_HOME $DATA_DIR $MODELS_DIR $OUTPUT_DIR

# Set working directory
WORKDIR $PIPELINE_HOME

# Copy application code
COPY --chown=pipeline:pipeline . $PIPELINE_HOME/

# Copy container entry scripts
COPY --chown=pipeline:pipeline docker/entrypoint.sh /usr/local/bin/entrypoint.sh
COPY --chown=pipeline:pipeline docker/pipeline-cli.py /usr/local/bin/pipeline-cli
RUN chmod +x /usr/local/bin/entrypoint.sh /usr/local/bin/pipeline-cli

# Switch to non-root user
USER pipeline

# Create Python path
ENV PYTHONPATH="$PIPELINE_HOME:$PYTHONPATH"

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=60s --retries=3 \
    CMD python -c "import sys; sys.path.append('/app'); \
                   from src.models.cnn_classifier import create_cnn_model; \
                   print('Health check passed')" || exit 1

# Default command
ENTRYPOINT ["/usr/local/bin/entrypoint.sh"]
CMD ["help"]

# Labels for metadata
LABEL maintainer="Deep-Sea eDNA Pipeline Team"
LABEL version="1.0.0"
LABEL description="Deep-Sea eDNA Analysis Pipeline with CNN and Transformer models"
LABEL org.label-schema.name="deep-sea-edna-pipeline"
LABEL org.label-schema.description="Containerized pipeline for novel species discovery from deep-sea environmental DNA"
LABEL org.label-schema.version="1.0.0"
LABEL org.label-schema.schema-version="1.0"