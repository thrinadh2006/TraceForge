# Stage 1: Build React frontend
FROM node:20-alpine AS frontend-build

WORKDIR /frontend

COPY frontend/package*.json ./

RUN npm ci

COPY frontend/ ./

RUN npm run build


# Stage 2: Production Nginx
FROM nginx:1.28-alpine

ENV TRACEFORGE_BACKEND_HOST=backend:8000

# Substitute only our custom backend hostname.
# Preserve native Nginx variables such as $host and $uri.
ENV NGINX_ENVSUBST_FILTER=^TRACEFORGE_BACKEND_HOST$

COPY nginx/default.conf /etc/nginx/templates/default.conf.template

COPY --from=frontend-build /frontend/dist /usr/share/nginx/html

EXPOSE 80