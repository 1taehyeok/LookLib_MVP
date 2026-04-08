FROM node:20-bullseye

WORKDIR /workspace

RUN corepack enable

CMD ["bash", "-lc", "pnpm install && pnpm --dir apps/web dev --hostname 0.0.0.0 --port 3000"]
