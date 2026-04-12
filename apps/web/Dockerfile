FROM node:20-bullseye-slim

WORKDIR /workspace

RUN corepack enable

COPY package.json pnpm-lock.yaml pnpm-workspace.yaml tsconfig.base.json /workspace/
COPY apps/web/package.json /workspace/apps/web/package.json
COPY packages/ui/package.json /workspace/packages/ui/package.json
COPY packages/contracts/package.json /workspace/packages/contracts/package.json
COPY packages/test-utils/package.json /workspace/packages/test-utils/package.json

RUN pnpm install --frozen-lockfile

COPY apps/web /workspace/apps/web
COPY packages/ui /workspace/packages/ui
COPY packages/contracts /workspace/packages/contracts
COPY packages/test-utils /workspace/packages/test-utils

CMD ["pnpm", "--dir", "apps/web", "dev", "--hostname", "0.0.0.0", "--port", "3000"]
