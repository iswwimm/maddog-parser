import asyncio
import sys
import argparse
from app.scraper.spider import MaddogSpider
from app.database.db_manager import db
from app.config.settings import settings
from app.config.logger import setup_logger
from app.database.models import QueueStatus

logger = setup_logger("Main")

stop_event = asyncio.Event()

async def producer_task(spider: MaddogSpider):
    logger.info(" PRODUCER: Starting scan...")
    try:
        categories = await spider.get_categories()
        for cat in categories:
            product_links = await spider.get_category_products(cat['url'])
            await db.add_to_queue(product_links, cat['name'])
    except Exception as e:
        logger.error(f"🏭 PRODUCER Error: {e}")
    logger.info(" PRODUCER: Done.")

async def worker_task(worker_id: int, spider: MaddogSpider):
    logger.info(f" Worker-{worker_id}: Ready.")
    
    while not stop_event.is_set():
        tasks = await db.get_pending_tasks(limit=1)
        
        if not tasks:
            await asyncio.sleep(2)
            continue

        task = tasks[0]
        try:
            product_data = await spider.parse_product(task.url, task.category)
            if product_data:
                await db.upsert_product(product_data)
                await db.mark_task_completed(task.url)
                logger.info(f" Worker-{worker_id}: Success {task.url.split('/')[-1]}")
            else:
                raise Exception("Empty data")
        except Exception as e:
            logger.error(f" Worker-{worker_id}: Failed {task.url}. Error: {e}")
            await db.mark_task_failed(task.url, str(e))
        
        await asyncio.sleep(settings.scraper.delay_min)
    
    logger.info(f" Worker-{worker_id}: Stopping.")

async def monitor_task():
    """Monitors the queue. If everything is clean, stops the script."""
    logger.info(" MONITOR: Started.")
    
    empty_cycles = 0
    
    while True:
        stats = await db.get_queue_stats()
        pending = stats.get(QueueStatus.PENDING, 0)
        processing = stats.get(QueueStatus.PROCESSING, 0)
        failed = stats.get(QueueStatus.FAILED, 0)
        completed = stats.get(QueueStatus.COMPLETED, 0)
        
        total_active = pending + processing
        
        logger.info(f"Stats: Pending={pending} | InProg={processing} | Failed={failed} | Done={completed}")

        if total_active == 0:
            empty_cycles += 1
            # Wait for 2 check cycles (20 sec) to ensure everything is really done
            if empty_cycles >= 2:
                logger.info(" Queue is empty. Shutting down.")
                stop_event.set()
                break
        else:
            empty_cycles = 0
        
        await asyncio.sleep(10)

async def main():
    parser = argparse.ArgumentParser(description="Maddog Parser")
    parser.add_argument("--retry", action="store_true", help="Skip scraping, only retry failed/pending tasks")
    args = parser.parse_args()


    logger.info("🚀 Starting Maddog Parser Engine v3.1")
    await db.connect()
    spider = MaddogSpider()
    
    if args.retry:
        logger.info(" RETRY MODE ACTIVATED")
        logger.info("1. Skipping Producer (Website scan).")
        logger.info("2. Reseting FAILED tasks to PENDING...")
        
        count = await db.retry_failed_tasks(max_attempts=100) 
        logger.info(f" Ready to re-process {count} tasks.")
        
    else:
        # Standard mode
        await producer_task(spider)
    
    # Launch Workers
    num_workers = settings.scraper.concurrency or 3
    logger.info(f" Launching {num_workers} workers...")
    
    tasks = []
    for i in range(num_workers):
        tasks.append(asyncio.create_task(worker_task(i+1, spider)))
    
    monitor = asyncio.create_task(monitor_task())
    
    await asyncio.gather(*tasks, monitor)
    await spider.close()
    logger.info(" Done.")

if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        stop_event.set()
        logger.info("Stopped by user.")