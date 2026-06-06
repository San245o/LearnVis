# Use Manim Community base image (includes LaTeX, ffmpeg, cairo)
FROM manimcommunity/manim:stable

# Set working directory
WORKDIR /app

# Switch to root to install dependencies and run build operations safely
USER root

# Install compiler tools for packages requiring compilation (like pyiceberg)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies as root to avoid permission issues
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code and set ownership to manim user (UID 1000)
COPY --chown=1000:1000 . .

# Switch back to the non-root manim user (UID 1000) for running the application safely
USER 1000

# Expose port (Railway will set $PORT dynamically)
EXPOSE 8000



# Start FastAPI with uvicorn
# Railway provides $PORT environment variable
CMD uvicorn main:app --host 0.0.0.0 --port ${PORT:-8000}
