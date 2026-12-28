# Stage 1: Build React frontend

FROM node:20-alpine AS frontend-build

WORKDIR /frontend

COPY frontend/package*.json ./

RUN npm ci

COPY frontend/ ./

RUN npm run build


# Stage 2: Nginx production server

FROM nginx:1.28-alpine

COPY nginx/default.conf /etc/nginx/conf.d/default.conf

COPY --from=frontend-build /frontend/dist /usr/share/nginx/html

EXPOSE 80