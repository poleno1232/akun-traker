from contextlib import asynccontextmanager
from aiobotocore import session
from os import getenv
import dotenv


class S3Client:
    def __init__(
            self,
    ):
        dotenv.load_dotenv(dotenv.find_dotenv(raise_error_if_not_found=True))
        self.config = {
            "aws_access_key_id": getenv("AWS_ACCESS_KEY_ID"),
            "aws_secret_access_key": getenv("AWS_SECRET_ACCESS_KEY"),
            "endpoint_url": getenv("S3_ENDPOINT_URL"),
            "region_name": 'ru1',
        }
        self.bucket_name = getenv("S3_BUCKET_NAME")
        self.session = session.get_session()

    @asynccontextmanager
    async def get_client(self):
        async with self.session.create_client("s3", **self.config) as client:
            yield client

    async def get_file_url(self, filename:str) -> str:
        async with self.get_client() as client:
            return await client.generate_presigned_url(
                ClientMethod='get_object',
                Params={'Bucket': self.bucket_name, 'Key': filename},
                ExpiresIn=3600
            )

    async def upload_file(
            self,
            filename: str,
    ):
        resp = None
        async with self.get_client() as client:
            with open(filename, "rb") as file:
                resp = await client.put_object(
                    Bucket=self.bucket_name,
                    Key=filename,
                    Body=file,
                )
        return resp