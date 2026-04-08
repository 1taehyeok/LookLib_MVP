FROM node:20-bullseye-slim

WORKDIR /workspace

COPY package.json pnpm-workspace.yaml tsconfig.base.json /workspace/
COPY apps/web /workspace/apps/web
COPY packages/ui /workspace/packages/ui
COPY packages/contracts /workspace/packages/contracts
COPY packages/test-utils /workspace/packages/test-utils

RUN npm exec --yes pnpm@9.15.4 -- install

CMD ["npm", "exec", "--yes", "pnpm@9.15.4", "--", "--dir", "apps/web", "dev", "--hostname", "0.0.0.0", "--port", "3000"]
