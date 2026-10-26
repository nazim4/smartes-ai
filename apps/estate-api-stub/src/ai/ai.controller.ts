import { Controller, Get, Post, Body, UseGuards, Param } from '@nestjs/common';
import { HmacGuard } from './hmac.guard';
import { AiKeyGuard } from './ai-key.guard';
import { PrismaService } from '../prisma/prisma.service';

@Controller('api/ai')
export class AiController {
  constructor(private prisma: PrismaService) {}

  @Get('config')
  @UseGuards(AiKeyGuard)
  async getConfig() {
    const estates = await this.prisma.estate.findMany({
      include: { cameras: true, people: true },
    });

    return {
      estates: estates.map((e) => ({
        estateId: e.id,
        name: e.name,
        nightHours: { from: e.nightFrom, to: e.nightTo },
        people: e.people.map((p) => ({
          personId: p.id,
          name: p.name,
          category: p.category,
          photoUrls: p.photoUrls,
        })),
        cameras: e.cameras.map((c) => ({
          cameraId: c.id,
          name: c.name,
          streamUrl: c.streamUrl,
          faceRecognition: c.faceRecognition,
          zones: c.zones,
        })),
      })),
    };
  }

  @Post('alerts')
  @UseGuards(HmacGuard)
  async receiveAlert(@Body() body: any) {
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
        personCategory: body.person?.category,
        personId: body.person?.personId,
      },
    });

    console.log(`\n🚨 NEW ALERT SAVED: ${alert.behaviour} (${alert.severity}) person=${alert.personCategory ?? '-'}`);
    return { ok: true, received: alert.id };
  }

  @Get('alerts')
  async getAlerts() {
    return this.prisma.securityAlert.findMany({
      orderBy: { createdAt: 'desc' },
    });
  }

  @Post('alerts/:id/status')
  async updateAlertStatus(
    @Param('id') id: string,
    @Body('status') status: string,
  ) {
    const updated = await this.prisma.securityAlert.update({
      where: { id },
      data: { status },
    });
    console.log(`\n🛡️ ALERT ${id} MARKED AS ${status}`);
    return updated;
  }
}