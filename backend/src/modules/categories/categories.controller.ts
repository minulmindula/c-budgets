import { Controller, Get, Post, Body, UseGuards, Req } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth } from '@nestjs/swagger';
import { CategoriesService } from './categories.service';
import { FirebaseAuthGuard } from '../../common/guards/firebase-auth.guard';
import { TransactionType } from '@prisma/client';

@ApiTags('Categories')
@ApiBearerAuth('bearer-auth')
@Controller('categories')
@UseGuards(FirebaseAuthGuard)
export class CategoriesController {
  constructor(private readonly categoriesService: CategoriesService) {}

  @Get()
  @ApiOperation({ summary: 'Get global default categories and user custom categories' })
  @ApiResponse({ status: 200, description: 'List of categories returned successfully.' })
  async getCategories(@Req() req) {
    return this.categoriesService.getCategories(req.user.id);
  }

  @Post()
  @ApiOperation({ summary: 'Create a custom category for logged-in user' })
  @ApiResponse({ status: 201, description: 'Category created successfully.' })
  async createCategory(
    @Req() req,
    @Body() body: { name: string; icon?: string; color?: string; type?: TransactionType },
  ) {
    return this.categoriesService.createCategory(req.user.id, body);
  }
}
