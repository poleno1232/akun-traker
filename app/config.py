import dotenv
from os import getenv

class Config:
    def __init__(self):
        self.cachedConfig = None

    def initConfig(self, forced=False):
        dotenv.load_dotenv(dotenv.find_dotenv())

        if self.cachedConfig is None or forced:
            self.cachedConfig = {
                'db_host': getenv('DATABASE_HOST'),
                'db_name': getenv('DATABASE_NAME'),
                'db_user': getenv('DATABASE_USER'),
                'db_password': getenv('DATABASE_PASSWORD'),
                'bot_token': getenv('DISCORD_BOT_TOKEN'),
                'akun_api_url': getenv('AKUN_API_URL'),
                'announcement_channel': getenv('CHANNEL_ANNOUNCEMENT_ID'),
                'akun_main_url': getenv('AKUN_MAIN_URL'),
                'plagg': getenv('PLAGG_ROLE_ID'),
                'tormentor': getenv('TORMENTOR_ROLE_ID'),
                'chapter_akun_url': getenv('AKUN_API_CHAPTERS_URL'),
                'fusion_brain_api_key': getenv('FUSION_BRAIN_API_KEY'),
                'fusion_brain_secret': getenv('FUSION_BRAIN_SECRET'),
                'fusion_brain_api_url': getenv('FUSION_BRAIN_URL'),
                'websocket_connection': getenv('WEBSOCKET_CONNECTION'),
                'beget_api_pass': getenv('BEGET_API_KEY_PASS'),
            }
    
        return self.cachedConfig
    
    def connString(self, forced=False):
        config = self.initConfig(forced)

        return "dbname=" + config['db_name'] + " user=" + config['db_user'] + " password=" + config['db_password'] + " host=" + config['db_host']
    
    def get(self, key=None, default=None):
        config = self.initConfig()

        if key is None:
            return default
        
        return config[key]
    
    def set(self, key, value):
        pass