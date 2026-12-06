# Byte Bistro Recipe Database web app
FROM python:3.12-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Render sets PORT automatically; 8000 is used when running locally
ENV PORT=8000
EXPOSE 8000

CMD gunicorn --preload --bind 0.0.0.0:$PORT --workers 2 app:app
