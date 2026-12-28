# The website for running EvalForge on your own computer. The live site is built by Vercel.
FROM node:22-slim
WORKDIR /app
# Vite writes small temporary files when it starts, so the unprivileged user owns the folder.
RUN chown node:node /app
USER node
COPY --chown=node:node package.json package-lock.json ./
RUN npm ci
COPY --chown=node:node . .
RUN npm run build
CMD ["npm", "run", "preview", "--", "--host", "0.0.0.0", "--port", "5173", "--strictPort"]
