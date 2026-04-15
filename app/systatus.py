import json
from io import BytesIO
from urllib.parse import urlencode

from discord.ext import tasks, commands
from datetime import datetime, timedelta
import requests

from config import Config


class Systatus(commands.Cog):
    def __init__(self, config: Config, bot: commands.Bot):
        self.config = config
        self.bot = bot

    def start_bot(self):
        self.status.start()

    def cog_unload(self):
        self.status.cancel()

    @tasks.loop(hours=24)
    async def status(self):
        result = await self.make_request()

        if result['days_to_block'] <= 30:
            channel = await self.bot.fetch_channel(int(self.config.get('announcement_channel')))
            await channel.send(f"Balance is low!")

    async def request_status(self):
        result = await self.make_request()

        msg = "**Budget Info:**\n"
        msg += f"- Balance: {result['balance']} RUB\n"
        msg += f"- Monthly rate: {result['monthly_rate']} RUB\n"
        msg += f"- Blocked at: {result['blocked_at']}\n"

        msg += "\n**Metrics:**\n"
        msg += f"- Server Uptime: {result['server_uptime']}\n"
        msg += f"- Server Load Average: {result['server_loadaverage']}\n"
        msg += f"- Server CPU: {result['server_cpu_name']}"

        return msg

    async def make_request(self):
        params = urlencode({
            'login': 'polion1232',
            'passwd': self.config.get('beget_api_pass'),
            'output_format': 'json',
        })
        url = f"https://api.beget.com/api/user/getAccountInfo"
        response = requests.get(url, params)

        if response.status_code != 200:
            print(response.url)
            response.raise_for_status()

        data = json.load(BytesIO(response.content))['answer']['result']

        return {
            'monthly_rate': data['user_rate_month'],
            'balance': data['user_balance'],
            'days_to_block': data['user_days_to_block'],
            'blocked_at': (datetime.today() + timedelta(days=int(data['user_days_to_block']))).strftime('%Y-%m-%d'),
            'server_uptime': data['server_uptime'],
            'server_loadaverage': data['server_loadaverage'],
            'server_cpu_name': data['server_cpu_name'],
        }
