import logging
import re

import requests

from config import Config
from db import DB
from queue_handler import Redis


class Processor:
    def __init__(self, logger: logging.Logger, config: Config, db: DB, queue: Redis):
        self.logger = logger
        self.config = config
        self.db = db
        self.queue = queue

    async def processRow(self, row, queue_name):
        url = row[1]

        response = requests.get(url, timeout=2.0)

        if response.ok:
            content = response.json()

            if 'isLive' not in content:
                content['isLive'] = False

            name = re.sub('[^a-zA-Z]+', '-', content['t'])
            liveCheck = content['isLive'] is not False and row[3] is False

            changes = await self.processNewUpdateRequest(row, content)

            if liveCheck:
                message = "Quest **" + content['t'] + "** is live! Link:\n" + self.config.get('akun_main_url') + name + '/' +content['_id']
                self.queue.set(row[1], {'message': message}, queue_name)
                # await channel.send(
                #     "Quest **" + content['t'] + "** is live! Link:\n" + self.config.get('akun_main_url') + name + '/' +
                #     content['_id'])

            if len(changes) > 0:
                if 'next_live' in changes:
                    message = "Quest **" + content['t'] + "** scheduled next live! Link to quest:\n" + self.config.get(
                        'akun_main_url') + name + '/' + content['_id']
                    self.queue.set(row[1], {'message': message}, queue_name)

                if 'last_chapter' in changes:
                    message = "Quest **" + content['t'] + "** received new chapter! Link to quest:\n" + self.config.get(
                        'akun_main_url') + name + '/' + content['_id']
                    self.queue.set(row[1], {'message': message}, queue_name)

                if 'last_update' in changes:
                    message = "Quest **" + content['t'] + "** received new update! Link to quest:\n" + self.config.get(
                        'akun_main_url') + name + '/' + content['_id']
                    self.queue.set(row[1], {'message': message}, queue_name)

                await self.db.update('tracked_quests', row[0], changes)
        else:
            changes = {'error': self.handleRequestError(response)}

        response.close()

        return changes

    async def processNewUpdateRequest(self, original, fresh: dict) -> dict:
        lastChapter = list()
        changes = dict()

        for chapter in fresh['bm']:
            if chapter['title'].startswith('#special'):
                break
            lastChapter = chapter

        # Crutch named after Ormos
        if not lastChapter:
            self.logger.warning("No chapter warning. Contact " + fresh['u']['n'] + " to verify")
            return changes

        if original[5] is None or int(original[5]) != int(lastChapter['ct']):
            changes['last_chapter'] = int(lastChapter['ct'])
        if original[3] != fresh['isLive']:
            changes['is_live'] = fresh['isLive']

        name = re.sub('[^a-zA-Z]+', '-', fresh['t'])

        if original[2] != name:
            changes['name'] = name

        if 'nextLive' in fresh and fresh['nextLive'] != False and fresh['nextLive'] != None and (
                not isinstance(original[6], str) or round(int(fresh['nextLive']) / 1000) != int(original[6])):
            changes['next_live'] = str(round(int(fresh['nextLive']) / 1000))

        if 'last_chapter' not in changes:
            response = requests.get(
                self.config.get('chapter_akun_url') + fresh['_id'] + "/" + original[5] + "/9999999999999998")

            if response.ok:
                content = response.json()
                last_update = content[-1]

                if original[4] is None or last_update['_id'] != original[4]:
                    changes['last_update'] = last_update['_id']
            else:
                changes['error'] = self.handleRequestError(response)

        return changes

    def handleRequestError(self, response: requests.Response):
        code = response.status_code
        reason = response.reason

        return "Bot encountered an error during sending request to Kas API. Code " + str(code) + ", Reason: " + reason