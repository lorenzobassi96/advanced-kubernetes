# NETCONF client used by the students (netconf-console2).
# Everything is installed at build time with fixed versions, so the pod
# starts without downloading anything from PyPI.
#
# Build and push from the netconf/client folder:
#   docker build -t lorenzobassi/netconf-client:2026 -t lorenzobassi/netconf-client:latest .
#   docker push lorenzobassi/netconf-client:2026
#   docker push lorenzobassi/netconf-client:latest
FROM python:3.12-slim
RUN pip install --no-cache-dir --root-user-action=ignore \
      netconf-console2==3.0.1 \
      ncclient==0.7.1 \
      paramiko==5.1.0 \
      lxml==6.2.0 \
      six==1.17.0
# Network consistency checker, available as the `network-check` command
COPY network_check.py /usr/local/bin/network-check
RUN chmod +x /usr/local/bin/network-check
# Keep the container running: students use it with `kubectl exec`.
CMD ["sleep", "infinity"]
