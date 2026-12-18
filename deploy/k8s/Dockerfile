# Copy of ../docker/Dockerfile for the k8s folder. Build from the repo root: docker build -f deploy/k8s/Dockerfile .
FROM node:24-alpine AS test
WORKDIR /usr/app
COPY package*.json ./
RUN npm ci
COPY src/ ./src/
RUN node --test

FROM node:24-alpine
WORKDIR /usr/app
COPY package*.json ./
RUN npm ci --omit=dev
# Copying src from the test stage makes the test stage run on every build
COPY --from=test /usr/app/src ./src
USER node
EXPOSE 4444
CMD ["node","src/index.js"]
