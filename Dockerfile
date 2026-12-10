# syntax=docker/dockerfile:1
#
# One image with both halves of the app: the FastAPI backend on loopback and the
# Next.js frontend on the port the host gives us. The browser only ever talks to
# the frontend, so the two halves share an origin and no CORS or cookie domain
# setup is needed.

# ---------- frontend build ----------
FROM node:22-bookworm-slim AS frontend-build
WORKDIR /app/frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./

# Next inlines NEXT_PUBLIC_* into the client bundle at build time, so the values
# have to be here while the bundle is built, not only when the container runs.
# Failing the build beats shipping a login screen that says it is not configured.
ARG NEXT_PUBLIC_SUPABASE_URL
ARG NEXT_PUBLIC_SUPABASE_ANON_KEY
ENV NEXT_PUBLIC_SUPABASE_URL=${NEXT_PUBLIC_SUPABASE_URL} \
    NEXT_PUBLIC_SUPABASE_ANON_KEY=${NEXT_PUBLIC_SUPABASE_ANON_KEY} \
    NEXT_TELEMETRY_DISABLED=1
RUN test -n "${NEXT_PUBLIC_SUPABASE_URL}" && test -n "${NEXT_PUBLIC_SUPABASE_ANON_KEY}" \
    || (echo "build args NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY are required" >&2; exit 1)
RUN npm run build

# ---------- backend dependencies ----------
FROM python:3.12-slim AS backend-deps
WORKDIR /app/backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ---------- runtime ----------
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 \
    NODE_ENV=production \
    NEXT_TELEMETRY_DISABLED=1 \
    BACKEND_URL=http://127.0.0.1:8000 \
    PORT=3000

# node runs the built frontend; the app itself needs nothing else from the base image.
COPY --from=node:22-bookworm-slim /usr/local/bin/node /usr/local/bin/node
COPY --from=backend-deps /install /usr/local

WORKDIR /app
COPY backend/ /app/backend/
COPY --from=frontend-build /app/frontend/.next /app/frontend/.next
COPY --from=frontend-build /app/frontend/public /app/frontend/public
COPY --from=frontend-build /app/frontend/node_modules /app/frontend/node_modules
COPY --from=frontend-build /app/frontend/package.json /app/frontend/package.json
COPY --from=frontend-build /app/frontend/next.config.ts /app/frontend/next.config.ts
COPY docker/entrypoint.sh /app/entrypoint.sh
RUN chmod +x /app/entrypoint.sh

EXPOSE 3000
CMD ["/app/entrypoint.sh"]
