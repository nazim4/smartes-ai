import { CanActivate, ExecutionContext, Injectable, UnauthorizedException } from '@nestjs/common';
import { Request } from 'express';
import * as crypto from 'crypto';

@Injectable()
export class HmacGuard implements CanActivate {
  canActivate(context: ExecutionContext): boolean {
    const req = context.switchToHttp().getRequest<Request>();
    
    // 1. Check the AI Key
    const aiKey = req.headers['x-ai-key'];
    if (aiKey !== process.env.AI_KEY) {
      throw new UnauthorizedException('bad ai key');
    }

    // 2. Verify HMAC signature
    const signature = req.headers['x-ai-signature'] as string;
    if (!signature) {
      throw new UnauthorizedException('missing signature');
    }

    const secret = process.env.HMAC_SECRET || 'dev-secret';
    
    // We need the raw body to calculate the HMAC accurately.
    // This requires enabling rawBody in main.ts (we will do this in Step 5)
    const rawBody = (req as any).rawBody;
    if (!rawBody) {
      throw new UnauthorizedException('raw body not available');
    }

    const expected = crypto
      .createHmac('sha256', secret)
      .update(rawBody)
      .digest('hex');

    // Use timingSafeEqual to prevent timing attacks
    const expectedBuf = Buffer.from(expected);
    const signatureBuf = Buffer.from(signature);
    
    if (expectedBuf.length !== signatureBuf.length || !crypto.timingSafeEqual(expectedBuf, signatureBuf)) {
      throw new UnauthorizedException('bad signature');
    }

    return true;
  }
}