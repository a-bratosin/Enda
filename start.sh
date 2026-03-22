#!/bin/bash

# Exit immediately if a command exits with a non-zero status
set -e

echo "Starting Python FastAPI backend..."
# Start Python in the background using standard uvicorn/fastapi command
fastapi run model.py --port 8000 &

# Wait a moment to ensure the Python server is up before the gateway starts accepting traffic
sleep 2

echo "Starting Rust Axum gateway..."
# Start the Rust binary in the foreground
./tts-gateway
