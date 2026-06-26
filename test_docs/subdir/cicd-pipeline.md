# CI/CD Pipeline Configuration with GitHub Actions

## Introduction

This document describes the continuous integration and continuous deployment (CI/CD) pipeline configured using GitHub Actions. The pipeline automates building, testing, and deploying a microservices application to a Kubernetes cluster.

## Pipeline Triggers

The pipeline is triggered on the following events:

- **Push** to the `main` and `develop` branches
- **Pull Request** opened against the `main` branch
- **Manual trigger** via `workflow_dispatch`

## Workflow Stages

### Stage 1: Code Checkout and Setup

```yaml
name: CI/CD Pipeline
on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main]

jobs:
  build-and-deploy:
    runs-on: ubuntu-latest
    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Setup Node.js
        uses: actions/setup-node@v4
        with:
          node-version: '20'
```

### Stage 2: Static Analysis and Linting

```yaml
      - name: Install dependencies
        run: npm ci

      - name: Run ESLint
        run: npm run lint

      - name: Run TypeScript check
        run: npx tsc --noEmit
```

### Stage 3: Unit and Integration Testing

```yaml
      - name: Run unit tests
        run: npm test -- --coverage

      - name: Upload coverage report
        uses: actions/upload-artifact@v4
        with:
          name: coverage-report
          path: coverage/
```

### Stage 4: Build Docker Image

```yaml
      - name: Build Docker image
        run: |
          docker build -t myapp:${{ github.sha }} \
            --build-arg NODE_ENV=production \
            -f Dockerfile .

      - name: Scan image for vulnerabilities
        uses: aquasecurity/trivy-action@master
        with:
          image-ref: myapp:${{ github.sha }}
          format: table
          exit-code: 1
          severity: CRITICAL,HIGH
```

### Stage 5: Push to Container Registry

```yaml
      - name: Login to Container Registry
        uses: docker/login-action@v3
        with:
          registry: ghcr.io
          username: ${{ github.actor }}
          password: ${{ secrets.GITHUB_TOKEN }}

      - name: Push Docker image
        run: |
          docker tag myapp:${{ github.sha }} ghcr.io/${{ github.repository }}:${{ github.sha }}
          docker push ghcr.io/${{ github.repository }}:${{ github.sha }}
```

### Stage 6: Deploy to Kubernetes

```yaml
      - name: Setup kubectl
        uses: azure/setup-kubectl@v3

      - name: Configure kubeconfig
        run: |
          mkdir -p $HOME/.kube
          echo "${{ secrets.KUBE_CONFIG }}" | base64 -d > $HOME/.kube/config

      - name: Deploy to cluster
        run: |
          kubectl set image deployment/myapp \
            myapp=ghcr.io/${{ github.repository }}:${{ github.sha }} \
            --namespace=production
          
          kubectl rollout status deployment/myapp \
            --namespace=production \
            --timeout=5m
```

## Environment Variables

The following secrets must be configured in the GitHub repository:

| Secret | Description |
|--------|-------------|
| `GITHUB_TOKEN` | Automatically provided by GitHub |
| `KUBE_CONFIG` | Base64-encoded kubeconfig for the target cluster |
| `DOCKER_REGISTRY` | Container registry URL |

## Rollback Strategy

If the deployment fails, the pipeline automatically performs a rollback:

```yaml
      - name: Rollback on failure
        if: failure()
        run: |
          PREVIOUS_IMAGE=$(kubectl get deployment myapp \
            --namespace=production \
            -o jsonpath='{.spec.template.spec.containers[0].image}')
          
          kubectl rollout undo deployment/myapp \
            --namespace=production
```

## Monitoring and Alerts

After deployment, the pipeline waits for the application to become healthy:

```yaml
      - name: Health check
        run: |
          for i in {1..30}; do
            STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
              https://api.example.com/health)
            if [ "$STATUS" = "200" ]; then
              echo "Application is healthy"
              exit 0
            fi
            echo "Waiting for application... ($i/30)"
            sleep 10
          done
          echo "Health check failed"
          exit 1
```

## Best Practices

- Always run linting and tests before building Docker images
- Use **multi-stage builds** to minimize image size
- Scan container images for vulnerabilities before pushing
- Use **semantic versioning** for release tags
- Implement proper **secret management** (never hardcode credentials)
