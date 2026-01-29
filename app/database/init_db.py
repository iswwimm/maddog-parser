import asyncio
from app.database.db_manager import db

async def init_db():
    print("Initializing Database via ORM...")
    try:
        await db.connect()
        print("Database tables checked/created successfully!")
    except Exception as e:
        print(f"Initialization failed: {e}")

if __name__ == "__main__":
    asyncio.run(init_db())