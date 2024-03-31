import psycopg
import psycopg_binary
from config import Config

class DB:
    def __init__(self, config: Config) -> None:
        self.config = config

        self.dbInit()
        pass

    def insert(self, table: str, attributes: dict):
        with psycopg.connect(self.config.connString()) as conn:
            keys = ', '.join(key for key, value in attributes.items())
            values = ', '.join("'" + str(value) + "'" for key, value in attributes.items())

            with conn.cursor() as cur:
                cur.execute("INSERT INTO " + table + " (" + keys + ") VALUES (" + values +")")
            
            conn.commit()

        return True
    
    def update(self, table, id: int, attributes: dict):
        with psycopg.connect(self.config.connString()) as conn:
            items = ', '.join(key + " = '" + str(value) + "'" for key, value in attributes.items())

            with conn.cursor() as cur:
                cur.execute("UPDATE " + table + " SET " + items + " WHERE id = " + str(id))
            
            conn.commit()

        return True

    def all(self, table: str, fields=None):
        result = list()
        with psycopg.connect(self.config.connString()) as conn:
            with conn.cursor() as cur:
                if fields is None:
                    cur.execute("SELECT * FROM " + table + " ORDER BY id")
                    result = cur.fetchall()
                elif isinstance(fields, str):
                    cur.execute("SELECT " + fields + " FROM " + table + " ORDER BY id")
                    result = cur.fetchall()
                elif isinstance(fields, list):
                    cur.execute("SELECT " + ', '.join(fields) + " FROM " + table + " ORDER BY id")
                    result = cur.fetchall()
                else:
                    raise TypeError("Variable fields is not None, str or list, " + type(fields) + " given")
        
        return result
    
    def get(self, table: str, where={}, fields=None):
        if len(where) < 1:
            return self.all(table, fields)
        
        result = list()
        with psycopg.connect(self.config.connString()) as conn:
            with conn.cursor() as cur:
                pass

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