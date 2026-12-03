# Build from the netconf/ folder:
#   docker build -f operator/app/Dockerfile -t lorenzobassi/netconf-operator:2026 .
FROM python:3.12-slim
RUN pip install --no-cache-dir kopf kubernetes ncclient
WORKDIR /app
COPY operator/app/netconf_operator.py .
# YANG modules and startup configs, shared with the netconf-devices chart
COPY helm-netconf-devices/files ./files
CMD ["kopf", "run", "--standalone", "--all-namespaces", "netconf_operator.py"]
