# DevOps Practices

## Rules

- Define infrastructure as code, version it, review it, and prefer immutable infrastructure.
- Build small container images with multi-stage builds, run as a non-root user, and pin base image versions.
- Log structured JSON with a correlation ID, expose metrics, and implement liveness and readiness endpoints.
- Alert on user-visible symptoms and keep runbooks for incidents.
- Manage secrets in a secret manager, never in images or repositories.

## Infrastructure as Code

A private, versioned bucket in Terraform:

```hcl
resource "aws_s3_bucket" "app" {
  bucket = "example-app-assets"
}

resource "aws_s3_bucket_public_access_block" "app" {
  bucket                  = aws_s3_bucket.app.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_versioning" "app" {
  bucket = aws_s3_bucket.app.id
  versioning_configuration {
    status = "Enabled"
  }
}
```

## Containerization

A Node.js service. Add an image digest to each `FROM` line when builds must be exactly repeatable.

```dockerfile
# Build stage: has the build tools and development dependencies
FROM node:24-slim AS build
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
RUN npm run build && npm prune --omit=dev

# Runtime stage: only what the service needs, as a non-root user
FROM node:24-slim
ENV NODE_ENV=production
WORKDIR /app
COPY --from=build /app/package.json ./
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/dist ./dist
USER node
EXPOSE 8080
CMD ["node", "dist/server.js"]
```

## Observability

### Logging
```json
{
  "level": "info",
  "message": "Order created",
  "correlationId": "req_789",
  "orderId": "ord_123",
  "customerId": "cust_456",
  "total": 99.99,
  "timestamp": "2023-10-27T10:00:00Z"
}
```

### Metrics
```text
orders_created_total                counter
order_value_euros                   histogram
order_processing_duration_seconds   histogram
```

### Health Checks
```text
GET /livez    200 while the process can serve requests; checks no dependencies
GET /readyz   200 when required dependencies are reachable, otherwise 503
```

## Best Practices

- Version control all infrastructure
- Use immutable infrastructure
- Implement proper secret management
- Set up alerting for critical metrics
- Use structured logging (JSON)
- Include correlation IDs for tracing
- Document runbooks for incidents
