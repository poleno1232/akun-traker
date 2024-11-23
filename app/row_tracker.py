import asyncio

from db import DB
from processor import Processor
from helpers import *

if __name__ != "__main__":
    exit()

async def main():
    processor = Processor(bot_logger, config, db, queue)

    print("Begin tracking sequence...")

    while True:
        result = await db.all('tracked_quests')

        for row in result:
            try:
                await processor.processRow(row, queue_name)
            except Exception as e:
                e.add_note("Error occurred on " + row[1])
                bot_logger.exception(e)

        await asyncio.sleep(1800)


bot_logger = logger_maker()
queue = initialize_redis()
queue_name = "quests"
config = Config()
config.initConfig(True)
db = DB(config)

loop = asyncio.new_event_loop()
asyncio.set_event_loop(loop)
try:
    loop.run_until_complete(main())
finally:
    loop.run_until_complete(loop.shutdown_asyncgens())
    loop.close()