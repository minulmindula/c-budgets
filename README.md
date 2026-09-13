# C-Budgets 💰

A smart personal finance and budget management solution featuring a NestJS backend and a Flutter mobile application with AI-driven financial insights.

## 🚀 Repository Structure

- **[`/backend`](./backend)**: NestJS API server built with Prisma ORM, PostgreSQL database, Firebase Authentication, and AI Financial Advisor integration.
- **[`/mobile`](./mobile)**: Cross-platform Flutter mobile application featuring real-time overview dashboards, budget tracking, transaction management, recurring bill monitoring, and AI financial recommendations.

## 🛠️ Quick Start

### Docker Setup (Recommended)
Run all services (PostgreSQL, NestJS API, and Flutter Web App) via Docker Compose:
```bash
docker compose up --build -d
```
- **NestJS Backend API**: [http://localhost:3000/api](http://localhost:3000/api)
- **Swagger Documentation**: [http://localhost:3000/docs](http://localhost:3000/docs)
- **Flutter Web App**: [http://localhost:8080](http://localhost:8080)

### Local Development Setup

#### Backend Setup
```bash
cd backend
npm install
npx prisma db push
npm run start:dev
```

#### Mobile App Setup
```bash
cd mobile
flutter pub get
flutter run
```

## 📜 License
MIT License