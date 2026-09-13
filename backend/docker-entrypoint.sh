#!/bin/sh
set -e

echo "⏳ Waiting for PostgreSQL database connection..."
until npx prisma db push --skip-generate; do
  echo "DATABASE NOT READY YET - RETRYING IN 2 SECONDS..."
  sleep 2
done

echo "✅ Database schema synchronized successfully!"
echo "🚀 Starting NestJS application..."
exec "$@"
