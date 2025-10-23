# Use a lightweight Python image
FROM python:3.9-slim

# Set the working directory
WORKDIR /app

# Install the official MinIO library
RUN pip install minio

# Copy the new sync script into the container
COPY minio_sync.py .

# Command to run when the container starts
CMD ["python", "minio_sync.py"]
