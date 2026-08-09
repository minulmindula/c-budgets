import { NestFactory } from '@nestjs/core';
import { ValidationPipe } from '@nestjs/common';
import { SwaggerModule, DocumentBuilder } from '@nestjs/swagger';
import { AppModule } from './app.module';

async function bootstrap() {
  const app = await NestFactory.create(AppModule);

  // Enable CORS for mobile application requests
  app.enableCors({
    origin: '*',
    methods: 'GET,HEAD,PUT,PATCH,POST,DELETE',
    credentials: true,
  });

  // Global prefix /api
  app.setGlobalPrefix('api');

  // Global Validation Pipe
  app.useGlobalPipes(
    new ValidationPipe({
      whitelist: true,
      transform: true,
    }),
  );

  // Configure OpenAPI / Swagger Documentation
  const config = new DocumentBuilder()
    .setTitle('CBudgets REST API')
    .setDescription('Financial Management & Budgeting Backend API Service')
    .setVersion('1.0')
    .addBearerAuth(
      {
        type: 'http',
        scheme: 'bearer',
        bearerFormat: 'JWT',
        name: 'Authorization',
        description: 'Enter Firebase ID Token or dev token (e.g. dev_token_user123)',
        in: 'header',
      },
      'bearer-auth',
    )
    .addTag('Users', 'User profile management & currency preferences')
    .addTag('Accounts', 'Financial bank, cash, and credit card accounts')
    .addTag('Categories', 'Income & Expense spending categories')
    .addTag('Transactions', 'Financial entries and SQL analytics aggregations')
    .addTag('Budgets', 'Category budget target limits and spending tracking')
    .build();

  const document = SwaggerModule.createDocument(app, config);
  SwaggerModule.setup('docs', app, document, {
    customSiteTitle: 'CBudgets API Documentation',
    customCss: '.swagger-ui .topbar { display: none }',
  });
  SwaggerModule.setup('api/docs', app, document, {
    customSiteTitle: 'CBudgets API Documentation',
    customCss: '.swagger-ui .topbar { display: none }',
  });

  const port = process.env.PORT || 3000;
  await app.listen(port);
  console.log(`🚀 CBudgets Backend running on: http://localhost:${port}/api`);
  console.log(`📚 Swagger OpenAPI Documentation available at: http://localhost:${port}/docs`);
}
bootstrap();
