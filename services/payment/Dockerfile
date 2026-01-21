FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

EXPOSE 8000

# Gunicorn: servidor WSGI (simples e bom para demonstrar workers)
CMD ["gunicorn", "-w", "2", "-b", "0.0.0.0:8000", "app:app"]