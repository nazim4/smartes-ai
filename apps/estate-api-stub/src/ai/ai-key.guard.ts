import { CanActivate, ExecutionContext, Injectable, UnauthorizedException } from '@nestjs/common';
import { Request } from 'express';
import * as crypto from 'crypto';

/**
 * Checks the x-ai-key header only. Used on GET endpoints the AI service
 * calls (config, people photos), which have no body to sign.
 * Camera stream URLs and face photos are sensitive - never leave these open.
 */
@Injectable()
export class AiKeyGuard implements CanActivate {
  canActivate(context: ExecutionContext): boolean {
    const req = context.switchToHttp().getRequest<Request>();
    const given = Buffer.from(String(req.headers['x-ai-key'] ?? ''));
    const expected = Buffer.from(process.env.AI_KEY ?? '');

    if (expected.length === 0 || given.length !== expected.length || !crypto.timingSafeEqual(given, expected)) {
      throw new UnauthorizedException('bad ai key');
    }
    return true;
  }
}
