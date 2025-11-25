import asyncio, uuid
from app.core.db import async_session
from app.models import Tenant

async def main():
    async with async_session() as s:
        if not (await s.execute(Tenant.__table__.select())).first():
            t = Tenant(name="Demo Hospital", slug="demo-hospital")
            s.add(t)
            await s.commit()
            print("Seeded tenant:", t.id)
        else:
            print("Tenant(s) already present")

asyncio.run(main())
