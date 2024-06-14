import json
from discord.ext import tasks, commands
import discord
import io, base64
from queue_handler import Redis
import requests
import logging


class Text2ImageAPI(commands.Cog):

    def __init__(self, url, api_key, secret_key, queue: Redis):
        self.URL = url
        self.AUTH_HEADERS = {
            'X-Key': f'Key {api_key}',
            'X-Secret': f'Secret {secret_key}',
        }
        self.genDict = dict()
        self.queue = queue
        self.logger = logging.getLogger(__name__)
        self.queue_name = "fusion"

        print('Fusion Brain setup complete:\nUrl - ' + self.URL + '\nHeaders - ' + str(self.AUTH_HEADERS))

    @tasks.loop(seconds=10.0)
    async def tracker(self):
        finishedKeys = list()
        for key in self.queue.scan_iter():
            job = json.loads(await self.queue.get(key))

            if job['queue'] != self.queue_name:
                continue

            result = await self.check_generation(key.decode())

            if result['status'] == 'UNHANDLED_ERROR':
                self.logger.error("Error encountered: " + str(result['data']))

                if result['data'] == 404:
                    finishedKeys.append(key)
                continue

            if result['status'] == 'INITIAL' or result['status'] == 'PROCESSING':
                continue

            channel = await self.bot.fetch_channel(int(job['data']))

            if result['status'] == 'DONE':
                if result['data'] == 'bonk':
                    with open('bonk-meme.jpg', 'rb') as f:
                        picture = discord.File(f)
                        await channel.send(file=picture)
                await channel.send('Generation complete:')
                for image in result['data']:
                    await channel.send(file=discord.File(io.BytesIO(base64.b64decode(image)), 'generated.jpeg'))

            finishedKeys.append(key)

        for item in finishedKeys:
            self.queue.unset(item)

    def start_bot(self, bot: commands.Bot):
        self.bot = bot
        self.tracker.start()

        print('Fusion Brain integration complete')

    def get_model(self):
        response = requests.get(self.URL + 'key/api/v1/models', headers=self.AUTH_HEADERS)
        data = response.json()
        return data[0]['id']

    def generate(self, prompt, model, negative_prompt = None, style = 'DEFAULT', images=1, width=1024, height=1024):
        params = {
            "type": "GENERATE",
            'style': style,
            "numImages": images,
            "width": width,
            "height": height,
            "generateParams": {
                "query": f"{prompt}"
            }
        }

        if negative_prompt is not None and negative_prompt != "":
            params['negativePromptUnclip'] = negative_prompt

        data = {
            'model_id': (None, model),
            'params': (None, json.dumps(params), 'application/json')
        }
        response = requests.post(self.URL + 'key/api/v1/text2image/run', headers=self.AUTH_HEADERS, files=data)
        data = response.json()
        return data['uuid']

    async def check_generation(self, request_id):
        response = requests.get(self.URL + 'key/api/v1/text2image/status/' + str(request_id), headers=self.AUTH_HEADERS)

        if not response.ok:
            return {
                'status': "UNHANDLED_ERROR",
                'data': response.status_code
            }

        data = response.json()
        if data['status'] == 'DONE':
            if data['censored']:
                return {
                    'status': 'DONE',
                    'data': 'bonk',
                }
            return {
                'status': 'DONE',
                'data': data['images']
            }
        elif data['status'] == 'FAIL':
            return {
                'status': 'FAIL',
                'data': data['errorDescription']
            }
        else:
            return {'status': data['status'], 'data': 'empty'}
        
    def styles(self):
        url = "https://cdn.fusionbrain.ai/static/styles/api"
        response = requests.get(url)

        data = response.json()
        result = "Available styles:\n\n"

        for datum in data:
            result += datum['titleEn'] + ": " + datum['name'] + "\n"
        
        return result


# if __name__ == '__main__':
#     api = Text2ImageAPI('https://api-key.fusionbrain.ai/', 'YOUR_API_KEY', 'YOUR_SECRET_KEY')
#     model_id = api.get_model()
#     uuid = api.generate("Sun in sky", model_id)
#     images = api.check_generation(uuid)
#     print(images)