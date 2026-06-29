# JupyterLab GPU Environment — PyraClaw Sovereign AI Runtime
# Patent: PCT/EP2025/080977 | ORCID: 0009-0001-9561-5483
# MINTED_GREEN | SURGICAL | GPU-Accelerated Notebooks

FROM nvidia/cuda:12.3.1-cudnn9-runtime-ubuntu22.04

LABEL org.opencontainers.image.title="PyraClaw JupyterLab"
LABEL org.opencontainers.image.description="GPU-accelerated JupyterLab for PyraClaw Sovereign AI Runtime"
LABEL org.opencontainers.image.authors="Byron Callaghan <byron@dd7.international>"
LABEL org.opencontainers.image.source="https://github.com/tritathadore/pyraclaw"
LABEL patent="PCT/EP2025/080977"
LABEL orcid="0009-0001-9561-5483"

# Prevent interactive prompts
ENV DEBIAN_FRONTEND=noninteractive
ENV TZ=UTC

# Install system dependencies
RUN apt-get update -qq && \
    apt-get install -y -qq --no-install-recommends \
        python3.11 \
        python3.11-dev \
        python3-pip \
        python3-setuptools \
        git \
        curl \
        wget \
        build-essential \
        libssl-dev \
        libffi-dev \
        ca-certificates && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Create symlinks for python
RUN ln -sf /usr/bin/python3.11 /usr/bin/python && \
    ln -sf /usr/bin/python3.11 /usr/bin/python3

# Upgrade pip
RUN python -m pip install --no-cache-dir --upgrade pip setuptools wheel

# Set working directory
WORKDIR /workspace

# Copy requirements
COPY requirements.txt /tmp/requirements.txt

# Install Python packages
RUN pip install --no-cache-dir -r /tmp/requirements.txt

# Copy startup script
COPY start.sh /usr/local/bin/start.sh
RUN chmod +x /usr/local/bin/start.sh

# Copy PyraClaw source code
COPY ../../lib /workspace/lib
COPY ../../services/security /workspace/services/security
COPY ../../notebooks /workspace/notebooks

# Create Jupyter config directory
RUN mkdir -p /root/.jupyter

# Configure JupyterLab
RUN jupyter lab --generate-config && \
    echo "c.ServerApp.ip = '0.0.0.0'" >> /root/.jupyter/jupyter_lab_config.py && \
    echo "c.ServerApp.port = 8888" >> /root/.jupyter/jupyter_lab_config.py && \
    echo "c.ServerApp.open_browser = False" >> /root/.jupyter/jupyter_lab_config.py && \
    echo "c.ServerApp.allow_root = True" >> /root/.jupyter/jupyter_lab_config.py && \
    echo "c.ServerApp.token = ''" >> /root/.jupyter/jupyter_lab_config.py && \
    echo "c.ServerApp.password = ''" >> /root/.jupyter/jupyter_lab_config.py && \
    echo "c.ServerApp.disable_check_xsrf = True" >> /root/.jupyter/jupyter_lab_config.py

# Set Python path for PyraClaw modules
ENV PYTHONPATH="/workspace:/workspace/lib:/workspace/services/security/src:${PYTHONPATH}"

# GPU environment variables
ENV NVIDIA_VISIBLE_DEVICES=all
ENV NVIDIA_DRIVER_CAPABILITIES=compute,utility

# Expose JupyterLab port
EXPOSE 8888

# Health check
HEALTHCHECK --interval=30s --timeout=10s --retries=3 --start-period=40s \
    CMD curl -f http://localhost:8888/api || exit 1

# Start JupyterLab
CMD ["/usr/local/bin/start.sh"]
