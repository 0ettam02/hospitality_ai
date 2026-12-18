FROM node:22-bookworm-slim
ENV NEXT_TELEMETRY_DISABLED=1 API_INTERNAL=http://api:8000
WORKDIR /srv
COPY apps/web/package*.json ./
RUN if [ -f package-lock.json ]; then npm ci --no-fund --no-audit; else npm install --no-fund --no-audit; fi
COPY apps/web .
RUN --network=none npm test && npm run check && npm run build
ENV NODE_ENV=production
USER node
CMD ["node","node_modules/next/dist/bin/next","start","--hostname","0.0.0.0"]
