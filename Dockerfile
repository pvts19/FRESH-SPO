FROM python:3.13-slim
WORKDIR /app
COPY server.py auth.py profiles.py manage.py support.py .
COPY static ./static
RUN mkdir -p /data && useradd --uid 10001 --create-home app && chown app:app /data
ENV DATABASE_PATH=/data/orders.db PORT=8080 PYTHONUNBUFFERED=1
USER app
EXPOSE 8080
CMD ["python", "server.py"]
