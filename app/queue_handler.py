import redis
import json


class Redis:
    def __init__(self):
        self.r = redis.Redis(host="redis")

    async def ping(self):
        result = await self.r.ping()
        print(result)

    def set(self, name: str, value, queue="default"):
        self.r.set(name, json.dumps({
            'data': value,
            'queue': queue
        }))

    def unset(self, name: str):
        self.r.delete(name)

    async def get(self, name: str):
        return self.r.get(name)

    def scan_iter(self):
        return self.r.scan_iter()
