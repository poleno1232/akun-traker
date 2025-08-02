import sys
import asyncio
import traceback

sys.path.append("./../")

import akun_backupper
try:
    from app.queue_handler import Redis
except:
    from queue_handler import Redis

try:
    from app.config import Config
except:
    from config import Config
from app.helpers import *

if __name__ == '__main__':
    async def main(backupper: akun_backupper.AkunBackupper):
        while True:
            try:
                await backupper.backup()
            except Exception as e:
                bot_logger.error({
                    'error': str(e),
                    'traceback': traceback.format_exc()
                })
            time.sleep(5)

    bot_logger = logger_maker()
    queue = initialize_redis()
    config = Config()
    config.initConfig(True)

    asyncio.run(main(akun_backupper.AkunBackupper(queue)))