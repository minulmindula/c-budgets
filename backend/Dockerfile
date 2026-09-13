# Stage 1: Build stage
FROM node:20-alpine AS builder

WORKDIR /app

# Install openssl for Prisma
RUN apk add --no-cache openssl

# Copy package descriptors
COPY package*.json ./
COPY prisma ./prisma/

# Install all dependencies (including devDependencies for NestJS build)
RUN npm ci --legacy-peer-deps

# Copy rest of application code
COPY . .

# Generate Prisma Client using installed Prisma CLI
RUN npx prisma generate

# Build application
RUN npm run build

# Stage 2: Production runtime stage
FROM node:20-alpine AS runner

WORKDIR /app

# Install openssl for Prisma runtime
RUN apk add --no-cache openssl

ENV NODE_ENV=production
ENV PORT=3000

# Copy package descriptors and prisma schema
COPY package*.json ./
COPY prisma ./prisma/

# Copy node_modules with pre-generated Prisma Client from builder stage
COPY --from=builder /app/node_modules ./node_modules

# Copy compiled dist and entrypoint script
COPY --from=builder /app/dist ./dist
COPY docker-entrypoint.sh ./

RUN chmod +x docker-entrypoint.sh

EXPOSE 3000

ENTRYPOINT ["/app/docker-entrypoint.sh"]
CMD ["node", "dist/main"]
