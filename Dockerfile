FROM python:3.12-slim
WORKDIR /app
COPY . /app
RUN pip install --no-cache-dir -r backend/requirements.txt
ENV PORT=5000
EXPOSE 5000
CMD ["sh","-c","gunicorn --chdir backend wsgi:app --bind 0.0.0.0:${PORT:-5000}"]
