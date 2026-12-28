FROM node:22.15.0-alpine AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .
RUN npm run build

FROM nginx:stable-alpine

# API address used by nginx, without a trailing slash.
ENV API_URL=http://host.docker.internal:8000

# On startup, the nginx image replaces the environment variables in this template.
COPY nginx.conf.template /etc/nginx/templates/default.conf.template
COPY --from=build /app/dist /usr/share/nginx/html

EXPOSE 80
