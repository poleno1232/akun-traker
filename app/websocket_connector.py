from helpers import *
from db import DB
import asyncio
import websocket
import json

if __name__ == "__main__":
    bot_logger = logger_maker()
    queue = initialize_redis()
    queue_name = "quests"
    config = Config()
    config.initConfig(True)
    db = DB(config)

    def on_message(ws, message):
        if message == '#1':
            ws.send('#2')

            return

        result = json.loads(message)
        quests = asyncio.run(db.all('tracked_quests'))

        if 'event' in result and result['event'] == '#publish':
            print('Received a publish event.')
            data = result['data']
            channel_data = data['channel']

            death_signal = True
            target = None
            target_name = ''
            for quest_search in quests:
                quest_name = str.split(quest_search[1], '/')[-1]
                if quest_name in str.split(channel_data, '-'):
                    death_signal = False
                    target = quest_search
                    target_name = quest_name

            if death_signal:
                print('Death signal received. Quest not found.')
                ws.close()
                return

            data = data['data']
            if data['event'] == 'changed':
                msg = data['message']
                changes = dict()

                if msg['isLive'] != target[3]:
                    changes['is_live'] = msg['isLive']
                if str(msg['nextLive']) != target[6]:
                    if msg['nextLive'] == False and target[6] is not None:
                        changes['next_live'] = None
                    else:
                        changes['next_live'] = msg['nextLive']

                if len(changes) > 0:
                    asyncio.run(db.update('tracked_quests', target[0], changes))
                    if 'next_live' in changes and changes['next_live'] is not None:
                        message = "Quest **" + target[2] + "** scheduled next live! Link to quest:\n" + config.get(
                            'akun_main_url') + target[2] + '/' + target_name
                        queue.set(target[1], {'message': message}, queue_name)

                    if 'is_live' in changes:
                        message = "Quest **" + target[2] + "** is live! Link to quest:\n" + config.get(
                            'akun_main_url') + target[2] + '/' + target_name
                        queue.set(target[1], {'message': message}, queue_name)


    def on_error(ws, error):
        print(error)

    def on_open(ws: websocket.WebSocket):
        ws.send('{"event":"#handshake","data":{"authToken":null},"cid":1}')

        sid = 2
        for socket in ws.active_quests:
            ws.send('{"event":"#subscribe","data":{"channel":"node-' + socket + '"},"cid":'+ str(sid) + '}')
            sid += 1
            ws.send('{"event":"#subscribe","data":{"channel":"presence-chat-' + socket + '-latest"},"cid":'+ str(sid) + '}')
            sid += 1
            print('Connection to ' + socket + ' successful')

    def on_close(ws, close_status_code, close_msg):
        print("### closed ###")

    # websocket.enableTrace(True)
    wsapp = websocket.WebSocketApp(
        config.get('websocket_connection'),
        on_open=on_open,
        on_message=on_message,
        on_error=on_error,
        on_close=on_close
    )

    all_quests = asyncio.run(db.all('tracked_quests'))
    wsapp.active_quests = list()

    for quest in all_quests:
        wsapp.active_quests.append(str.split(quest[1], '/')[-1])

    wsapp.run_forever()