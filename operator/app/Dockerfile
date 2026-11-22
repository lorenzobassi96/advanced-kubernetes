FROM python:3.12-slim
WORKDIR /app
RUN pip install --no-cache-dir kopf kubernetes
COPY website_operator.py .
CMD ["kopf", "run", "--standalone", "--all-namespaces", "website_operator.py"]
