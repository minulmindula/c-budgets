import { Controller, Get, Query, UseGuards, Req } from '@nestjs/common';
import { ApiTags, ApiOperation, ApiResponse, ApiBearerAuth, ApiQuery } from '@nestjs/swagger';
import { AiAdvisorService } from './ai-advisor.service';
import { FirebaseAuthGuard } from '../../common/guards/firebase-auth.guard';

@ApiTags('Gemini AI Advisor & Savings Forecast')
@ApiBearerAuth('bearer-auth')
@Controller('ai-advisor')
@UseGuards(FirebaseAuthGuard)
export class AiAdvisorController {
  constructor(private readonly aiAdvisorService: AiAdvisorService) {}

  @Get('monthly-plan')
  @ApiOperation({
    summary: 'Generate Month-Ahead AI Budget Plan, Cashflow Timeline, and Projected Savings Forecast',
  })
  @ApiQuery({ name: 'year', required: false, example: '2026' })
  @ApiQuery({ name: 'month', required: false, example: '8' })
  @ApiResponse({ status: 200, description: 'AI Month-Ahead Forecast returned.' })
  async getMonthlyPlan(
    @Req() req,
    @Query('year') year?: string,
    @Query('month') month?: string,
  ) {
    const now = new Date();
    const y = year ? parseInt(year, 10) : now.getFullYear();
    const m = month ? parseInt(month, 10) : now.getMonth() + 1;
    return this.aiAdvisorService.generateMonthlyPlanAndForecast(req.user.id, y, m);
  }
}
