import { Controller, Get, Post, Body, UseGuards } from '@nestjs/common';
import { HmacGuard } from './hmac.guard';
import { PrismaService } from '../prisma/prisma.service';

@Controller('api/ai')
export class AiController {
  constructor(private prisma: PrismaService) {}

  @Get('config')
  async getConfig() {
    // Fetch all estates and their cameras for the AI service
    const estates = await this.prisma.estate.findMany({
      include: { cameras: true },
    });

    return {
      estates: estates.map((e) => ({
        estateId: e.id,
        name: e.name,
        nightHours: { from: e.nightFrom, to: e.nightTo },
        cameras: e.cameras.map((c) => ({
          cameraId: c.id,
          name: c.name,
          streamUrl: c.streamUrl,
          zones: c.zones,
        })),
      })),
    };
  }

  @Post('alerts')
  @UseGuards(HmacGuard)
  async receiveAlert(@Body() body: any) {
    // Save the alert to PostgreSQL
    const alert = await this.prisma.securityAlert.create({
      data: {
        id: body.alertId,
        estateId: body.estateId,
        cameraId: body.cameraId,
        behaviour: body.behaviour,
        severity: body.severity,
        detectedAt: new Date(body.detectedAt),
        description: body.description,
        aiCheckVerdict: body.aiCheck?.verdict,
        aiCheckConfidence: body.aiCheck?.confidence,
        snapshots: body.snapshots || [],
        clip: body.clip,
      },
    });

    console.log(`\n🚨 NEW ALERT SAVED: ${alert.behaviour} (${alert.severity})`);

    return { ok: true, received: alert.id };
  }
}