FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Copy dependency list and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy all project files (index.html, style.css, app.js, server.py)
COPY . .

# Expose the WebSocket port (adjust to match your Python code, e.g., 8765 or 8080)
EXPOSE 8000

# Command to run your server
CMD ["python", "server.py"]