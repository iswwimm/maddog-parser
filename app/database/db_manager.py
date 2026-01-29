from typing import Dict, Any, List
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.future import select
from sqlalchemy import text, update
from app.config.settings import settings
from app.database.models import Base, Product, ScrapeQueue, QueueStatus
from app.config.logger import setup_logger
from sqlalchemy import func

logger = setup_logger("DB_Manager")

class DatabaseManager:
    def __init__(self):
        self.engine = create_async_engine(
            settings.database.url,
            pool_size=settings.database.pool_size,
            pool_pre_ping=True,
            echo=False
        )
        self.session_factory = async_sessionmaker(self.engine, expire_on_commit=False)

    async def connect(self):
        try:
            async with self.engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            logger.info("Database tables synced.")
        except Exception as e:
            logger.error(f"DB Connection failed: {e}")
            raise

    
    async def add_to_queue(self, urls: List[str], category: str):
        if not urls: return
        async with self.session_factory() as session:
            stmt = select(ScrapeQueue.url).where(ScrapeQueue.url.in_(urls))
            result = await session.execute(stmt)
            existing_urls = set(result.scalars().all())
            
            new_tasks = []
            for url in urls:
                if url not in existing_urls:
                    new_tasks.append(ScrapeQueue(url=url, category=category))
            
            if new_tasks:
                session.add_all(new_tasks)
                await session.commit()
                logger.info(f"Queue: Added {len(new_tasks)} new tasks.")

    async def get_pending_tasks(self, limit: int = 10) -> List[ScrapeQueue]:
        async with self.session_factory() as session:
            async with session.begin():
                stmt = select(ScrapeQueue).where(
                    ScrapeQueue.status == QueueStatus.PENDING
                ).limit(limit).with_for_update(skip_locked=True)
                result = await session.execute(stmt)
                tasks = result.scalars().all()
                for task in tasks:
                    task.status = QueueStatus.PROCESSING
                return tasks

    async def mark_task_completed(self, url: str):
        async with self.session_factory() as session:
            stmt = update(ScrapeQueue).where(ScrapeQueue.url == url).values(status=QueueStatus.COMPLETED)
            await session.execute(stmt)
            await session.commit()

    async def mark_task_failed(self, url: str, error: str):
        async with self.session_factory() as session:
            stmt = update(ScrapeQueue).where(ScrapeQueue.url == url).values(
                status=QueueStatus.FAILED, error_message=str(error), attempts=ScrapeQueue.attempts + 1
            )
            await session.execute(stmt)
            await session.commit()

    # --- UPDATED SAVE METHOD ---
    async def upsert_product(self, data: Dict[str, Any]):
        async with self.session_factory() as session:
            try:
                stmt = select(Product).where(Product.model == data["model"])
                result = await session.execute(stmt)
                product = result.scalar_one_or_none()

                if product:
                    # Update existing
                    product.name = data["name"]
                    product.specification = data["specification"]
                    product.foto = data["foto"]
                    product.url = data["url"] # Update URL
                else:
                    # Create new
                    product = Product(
                        model=data["model"],
                        name=data["name"],
                        category=data["category"],
                        specification=data["specification"],
                        foto=data["foto"],
                        url=data["url"]
                    )
                    session.add(product)
                
                await session.commit()
                
            except Exception as e:
                await session.rollback()
                logger.error(f"❌ DB Error saving product: {e}")
                raise

    async def get_queue_stats(self) -> Dict[str, int]:
        """Returns statistics: how many tasks are in each status"""
        async with self.session_factory() as session:
            stmt = select(ScrapeQueue.status, func.count(ScrapeQueue.status)).group_by(ScrapeQueue.status)
            result = await session.execute(stmt)
            
            stats = {
                QueueStatus.PENDING: 0,
                QueueStatus.PROCESSING: 0,
                QueueStatus.COMPLETED: 0,
                QueueStatus.FAILED: 0
            }
            
            for status, count in result.all():
                stats[status] = count
                
            return stats

    async def retry_failed_tasks(self, max_attempts: int = 3):
        """Resets FAILED -> PENDING status if attempt count is below limit"""
        async with self.session_factory() as session:
            # Update tasks where status is FAILED and attempts are below limit
            stmt = update(ScrapeQueue).where(
                ScrapeQueue.status == QueueStatus.FAILED,
                ScrapeQueue.attempts < max_attempts
            ).values(
                status=QueueStatus.PENDING,
                error_message=None
            )
            result = await session.execute(stmt)
            await session.commit()
            
            count = result.rowcount
            if count > 0:
                logger.info(f"RETRY: Rescheduled {count} failed tasks for retry.")
            else:
                logger.info("RETRY: No failed tasks eligible for retry (max attempts reached).")
            return count

db = DatabaseManager()