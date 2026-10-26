const { PrismaClient } = require('@prisma/client');
const { PrismaPg } = require('@prisma/adapter-pg');
require('dotenv').config();

const adapter = new PrismaPg({ connectionString: process.env.DATABASE_URL });
const prisma = new PrismaClient({ adapter });

async function main() {
  const estate = await prisma.estate.create({
    data: { id: 'est_demo', name: 'Demo Estate' },
  });
  await prisma.camera.create({
    data: {
      id: 'cam_demo',
      estateId: 'est_demo',
      name: 'Front Gate',
      streamUrl: 'tests/fixtures/recorded/demo_real_footage.mp4',
      zones: [{ type: 'LOITER', name: 'gate', points: [[0,0],[1,0],[1,1],[0,1]] }],
    },
  });
  console.log('✅ Camera seeded successfully!');
}

main()
  .catch(console.error)
  .finally(() => prisma.$disconnect());