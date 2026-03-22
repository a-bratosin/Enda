# Stage 1: Build the Rust Axum Server
FROM rust:slim AS builder

WORKDIR /build

# Install OpenSSL development dependencies
RUN apt-get update && apt-get install -y pkg-config libssl-dev
# Copy the Rust project
COPY axum-frontend ./axum-frontend/

# Build the release binary
WORKDIR /build/axum-frontend
RUN cargo build --release

# Stage 2: Setup Python 3.12 and the Runtime Environment
FROM python:3.12-slim

WORKDIR /app

# Install Python dependencies first to leverage Docker layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the Python code
COPY model.py .

# Create the output directory to prevent permission/missing folder errors
RUN mkdir -p out

# Copy the compiled Rust binary from Stage 1
# (Assuming the name in your axum-frontend/Cargo.toml is "tts-gateway")
COPY --from=builder /build/axum-frontend/target/release/tts-gateway .

# Copy the startup script
COPY start.sh .
RUN chmod +x start.sh

# Expose the Axum port
EXPOSE 3000

# Run the startup script
CMD ["./start.sh"]
