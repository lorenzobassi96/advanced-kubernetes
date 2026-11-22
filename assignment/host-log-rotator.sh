#!/bin/sh
# Assignment - Part 1: log rotation with Linux cron.
#
# This script runs on YOUR machine (WSL / VM), outside Kubernetes. cron starts
# it on a schedule. It finds the pods of the website and empties their access
# log, exactly like the Kubernetes CronJob of Part 2 will do.

# cron starts programs with an almost empty environment: no /usr/local/bin in
# the PATH (where kubectl is) and no KUBECONFIG. Set them explicitly.
export PATH=/usr/local/bin:/usr/bin:/bin
export KUBECONFIG="$HOME/.kube/config"

NAMESPACE=website-operator
SELECTOR="app=website,website=demo"

echo "$(date '+%Y-%m-%d %H:%M:%S') host cron: log rotation started"
for pod in $(kubectl get pods -n "$NAMESPACE" -l "$SELECTOR" -o name); do
  echo "Rotating logs on $pod..."
  kubectl exec -n "$NAMESPACE" "$pod" -c nginx -- sh -c ': > /var/log/nginx/access.log'
done
