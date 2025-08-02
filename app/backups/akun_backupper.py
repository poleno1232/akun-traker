import sys
import traceback

import requests

sys.path.append("./../")

try:
    from app.queue_handler import Redis
except:
    from queue_handler import Redis
import logging
try:
    from quest import Quest
except:
    from backups.quest import Quest
import json
import random, string

try:
    from html_template import extract_image_base64
except:
    from backups.html_template import extract_image_base64


class AkunBackupper:
    def __init__(self, queue: Redis):
        self.queue = queue
        self.logger = logging.getLogger(__name__)
        self.queue_name = "backup"

    async def backup(self):
        finished_keys = list()
        for key in self.queue.scan_iter():
            job = json.loads(await self.queue.get(key))

            if job['queue'] != self.queue_name:
                continue

            try:
                await self.load_data(job['data']['url'], job['data']['story_id'], job['data']['channel'])
            except Exception as e:
                print('Exception detected')
                self.logger.error({
                    'error': str(e),
                    'traceback': traceback.format_exc()
                })
            finally:
                finished_keys.append(key)

        for item in finished_keys:
            self.queue.unset(item)

    async def load_data(self, url: str, quest_id: str, channel_id: str):
        print('Starting backup')
        response = requests.get(url)

        if response.status_code != 200:
            response.raise_for_status()

        quest = Quest(
            quest_id,
            url,
            response.json()['t'],
            extract_image_base64(response.json()['i'][0]),
            response.json()
        )

        url = await quest.prepare_pdf()
        data = {
            'channel_id': channel_id,
            'msg': 'Quest backup: ' + url.split('?')[0]
        }

        self.queue.set(
            ''.join(random.choice(string.ascii_uppercase) for i in range(12)),
            data,
            "backup_finish"
        )