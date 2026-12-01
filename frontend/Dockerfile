# QShield dashboard image (stream S5).
# Build from the REPO ROOT so the Research page can read experiments/*/outputs:
#   docker build -f frontend/Dockerfile -t qshield-frontend .
# Runtime: nginx serves the SPA and proxies /api to $BACKEND_URL (default http://backend:8080).
# Mock-only image (no backend needed): add --build-arg VITE_MOCK=true

FROM node:22-alpine AS build
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
COPY experiments/e1_text/outputs/ /app/experiments/e1_text/outputs/
COPY experiments/e2_url/outputs/ /app/experiments/e2_url/outputs/
COPY experiments/e3_qr/outputs/ /app/experiments/e3_qr/outputs/
COPY experiments/e4_evasion/outputs/ /app/experiments/e4_evasion/outputs/
ARG VITE_MOCK=false
ENV VITE_MOCK=$VITE_MOCK
RUN npm run build

FROM nginx:1.27-alpine
ENV BACKEND_URL=http://backend:8080
COPY frontend/nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/frontend/dist /usr/share/nginx/html
EXPOSE 80
HEALTHCHECK --interval=30s --timeout=3s CMD wget -qO- http://127.0.0.1/ >/dev/null || exit 1
