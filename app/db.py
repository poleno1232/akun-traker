import psycopg
import psycopg_binary
from config import Config


class DB:
    def __init__(self, config: Config) -> None:
        self.config = config

        self.dbInit()
        pass

    async def insert(self, table: str, attributes: dict):
        async with await psycopg.AsyncConnection.connect(self.config.connString()) as conn:
            keys = ', '.join(key for key, value in attributes.items())
            values = ', '.join("'" + str(value) + "'" for key, value in attributes.items())

            async with conn.cursor() as cur:
                await cur.execute("INSERT INTO " + table + " (" + keys + ") VALUES (" + values + ")")

            result = await conn.commit()

        return result is not None

    async def update(self, table, id: int, attributes: dict):
        async with await psycopg.AsyncConnection.connect(self.config.connString()) as conn:
            items = ', '.join(key + " = '" + str(value) + "'" for key, value in attributes.items())

            async with conn.cursor() as cur:
                await cur.execute("UPDATE " + table + " SET " + items + " WHERE id = " + str(id))

            result = await conn.commit()

        return result is not None

    async def all(self, table: str, fields=None):
        result = list()
        async with await psycopg.AsyncConnection.connect(self.config.connString()) as conn:
            async with conn.cursor() as cur:
                if fields is None:
                    await cur.execute("SELECT * FROM " + table + " ORDER BY id")
                    result = await cur.fetchall()
                elif isinstance(fields, str):
                    await cur.execute("SELECT " + fields + " FROM " + table + " ORDER BY id")
                    result = await cur.fetchall()
                elif isinstance(fields, list):
                    await cur.execute("SELECT " + ', '.join(fields) + " FROM " + table + " ORDER BY id")
                    result = await cur.fetchall()
                else:
                    raise TypeError("Variable fields is not None, str or list, " + type(fields) + " given")

        return result

    async def get(self, table: str, where=None, fields=None):
        if where is None:
            where = {}
        if len(where) < 1:
            return await self.all(table, fields)

        result = list()
        async with await psycopg.AsyncConnection.connect(self.config.connString()) as conn:
            with conn.cursor() as cur:
                where_list = list()
                for key, value in where.items():
                    where_list.append(key + " = '" + str(value))
                where_str = ' AND '.join(where_list)
                await cur.execute("SELECT * FROM " + table + " WHERE " + where_str + " ORDER BY id")
                result = await cur.fetchall()

        return result

    def dbInit(self):
        conn = psycopg.connect(self.config.connString())
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS tracked_quests (
                        id serial PRIMARY KEY,
                        url varchar not null,
                        name varchar not null,
                        is_live boolean not null default false,
                        CONSTRAINT url_unique UNIQUE(url)
                    )
                """)
            cur.execute("""
                ALTER TABLE tracked_quests ADD COLUMN IF NOT EXISTS last_update varchar,
                        ADD COLUMN IF NOT EXISTS last_chapter varchar,
                        ADD COLUMN IF NOT EXISTS next_live varchar
            """)
        conn.commit()
        conn.close()
