# GitOps on Kubernetes with Argo CD, Prometheus and Grafana

A small Flask API deployed to Kubernetes using **GitOps**: Git is the single source of truth, and **Argo CD** keeps the cluster in sync with it.
The app exposes **Prometheus metrics**, and a full monitoring stack (Prometheus + Grafana) is installed through Git as well, with a ready-made dashboard and alert rules.

## Architecture

```mermaid
flowchart LR
    Dev[Developer] -->|git push| GH[GitHub repo]
    GH --> CI[GitHub Actions: test + pip-audit]
    CI -->|build and push image| GHCR[(GHCR registry)]
    CI -->|commit new image tag| GH
    Argo[Argo CD in cluster] -->|pulls and syncs| GH
    Argo --> App[demo-app: 2 pods]
    Argo --> Mon[Prometheus + Grafana]
    GHCR -->|image pull| App
    Mon -->|scrapes /metrics| App
```

## What this project demonstrates

| Area | Implementation |
|---|---|
| GitOps | Argo CD with automated sync, pruning and self-healing; no `kubectl apply` for deployments |
| CI | GitHub Actions: unit tests, `pip-audit`, Docker build check, then image push to GHCR |
| Kubernetes | Deployment (2 replicas), Service, readiness/liveness probes, resource requests and limits, hardened `securityContext` (non-root, read-only filesystem, no capabilities) |
| Config management | Kustomize; the CI pipeline updates the image tag to the commit SHA |
| Observability | App instrumented with a request counter and latency histogram; `ServiceMonitor`, `PrometheusRule` alerts (error rate, latency, down) and a Grafana dashboard as code |
| Package management | kube-prometheus-stack installed with Helm, driven by Argo CD |
| Supply-chain hygiene | Actions pinned to commit SHAs, pinned chart and Argo CD versions, Dependabot |

## Repository structure

```
app/                    Flask app with /metrics + tests
Dockerfile              Non-root container image
k8s/base/               Kubernetes manifests (Kustomize)
argocd/                 Argo CD Application definitions (app + monitoring stack)
.github/workflows/      CI pipeline that builds the image and updates the manifest
scripts/                configure.sh (set your username), generate-traffic.sh (demo load)
```

## Getting started (runs on your laptop, no cloud costs)

**Prerequisites:** Docker Desktop (about 4 GB RAM available to Docker), [kubectl](https://kubernetes.io/docs/tasks/tools/), [kind](https://kind.sigs.k8s.io/), Git, a GitHub account.

1. **Create a PUBLIC repo** named `k8s-gitops-observability` on GitHub (Argo CD and the cluster read it without credentials). Then:
   ```bash
   ./scripts/configure.sh sarumathi2026
   git init && git add . && git commit -m "Initial commit"
   git branch -M main
   git remote add origin https://github.com/sarumathi2026/k8s-gitops-observability.git
   git push -u origin main
   ```
2. **Wait for the GitHub Actions run to finish.** It publishes the image and commits the new image tag. Then make the image public: GitHub profile -> *Packages* -> `k8s-gitops-observability` -> *Package settings* -> *Change visibility* -> Public. Run `git pull` locally to fetch the pipeline's commit.
3. **Create a local cluster and install Argo CD:**
   ```bash
   kind create cluster --name gitops-demo
   kubectl create namespace argocd
   kubectl apply -n argocd --server-side --force-conflicts \
     -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.2/manifests/install.yaml
   kubectl -n argocd rollout status deploy/argocd-server
   ```
4. **Let Argo CD deploy everything from Git:**
   ```bash
   kubectl apply -f argocd/monitoring-app.yaml -f argocd/demo-app.yaml
   kubectl get applications -n argocd -w     # wait for Synced / Healthy
   ```
   The first sync of `demo-app` may retry a few times until the monitoring CRDs exist. That is expected.
5. **Open the tools** (each in its own terminal):
   ```bash
   kubectl port-forward svc/demo-app -n demo 8080:80                 # app:        http://localhost:8080
   kubectl port-forward svc/kps-grafana -n monitoring 3000:80        # Grafana:    http://localhost:3000  (admin / prom-operator)
   kubectl port-forward svc/kps-prometheus -n monitoring 9090:9090   # Prometheus: http://localhost:9090
   kubectl port-forward svc/argocd-server -n argocd 8081:443         # Argo CD:    https://localhost:8081  (user: admin)
   kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d
   ```
   (Check service names with `kubectl get svc -n monitoring` if a port-forward fails.)
6. **Generate traffic and watch the dashboard** (*Dashboards -> Demo App Overview*):
   ```bash
   ./scripts/generate-traffic.sh http://localhost:8080 errors
   ```
   After 2 to 3 minutes the `DemoAppHighErrorRate` alert turns **Firing** on the Prometheus *Alerts* page.
7. **See GitOps in action:** edit the message in `app/main.py` and push. The pipeline builds a new image and commits its tag; Argo CD notices (within about 3 minutes, or press *Refresh*) and rolls out the new pods. `curl localhost:8080/` shows the new commit SHA.
   Also try `kubectl scale deploy demo-app -n demo --replicas=5` and watch Argo CD **self-heal** it back to 2.
8. **Clean up:** `kind delete cluster --name gitops-demo`

Run the tests locally:
```bash
pip install -r app/requirements.txt -r app/requirements-dev.txt
pytest app/tests -v
```

## Design decisions

- **GitOps (pull) instead of the pipeline running `kubectl apply`:** the cluster never needs to be reachable from CI, there is no cluster credential in GitHub, and Git history becomes the audit log.
- **One gunicorn worker with threads:** Prometheus metrics are kept in memory per process, so several workers would each report different numbers.
- **Route patterns as metric labels** (not raw URLs): keeps the number of time series small.
- **Commit-SHA image tags:** every running pod can be traced to the exact commit; rollback is a `git revert`.
- **Pinned versions** for Actions, the Helm chart and Argo CD for reproducible builds.

## Possible improvements

- Ingress with a real hostname and TLS (cert-manager)
- Horizontal Pod Autoscaler driven by Prometheus metrics
- Alertmanager with Slack or email notifications
- Separate dev and prod overlays with Kustomize
- Image signing and vulnerability scanning in the pipeline
- Deploy the same manifests to a managed cluster (EKS)

<!-- Add screenshots after your first run:
     1. Argo CD showing both apps Synced and Healthy
     2. Grafana "Demo App Overview" dashboard
     3. Prometheus Alerts page with an alert firing -->
