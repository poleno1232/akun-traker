import os

import weasyprint
import requests

import html_template
from html_template import get_css, extract_image_base64, extract_images, parse_articles
from s3 import S3Client

class Quest:
    def __init__(self, id: str, url: str, title: str, thumbnail: str, quest_data: dict):
        self.story_id = id
        self.url = url
        self.title = title
        self.thumbnail = thumbnail
        self.quest_data = quest_data
        self.chapters_files = list()
        self.appendices_data = dict()
        pass

    def prepare_chapters(self):
        data = self.quest_data['bm']

        head_thumbnail = html_template.head_image_template.replace('{{ --REPLACE-THUMBNAIL-IMAGE-- }}', self.thumbnail)

        for key, chapter in enumerate(data):
            if '#special' in data[key]['title']:
                break

            filename = data[key]['title'] + '.txt'
            self.chapters_files.append(filename)
            chapter_id = chapter['ct']
            additional_ct = 9999999999999998

            if 'isFirst' in chapter and chapter['isFirst']:
                chapter_id = 0

            if key + 1 in data and '#special' not in data[key + 1]['title']:
                additional_ct = data[key + 1]['ct'] - 1

            chapter_response = requests.get(
                'https://fiction.live/api/anonkun/chapters/' + str(self.story_id) + '/' + str(chapter_id) + '/' + str(additional_ct)
            )

            if chapter_response.status_code != 200:
                chapter_response.raise_for_status()

            updates = chapter_response.json()
            text  = ""
            for update in updates:
                result = parse_articles(update)
                if result is not None:
                    if 't' in update and '#special' in update['t']:
                        self.appendices_data[update['t'].replace('#special', '')] = result
                    else:
                        text += extract_images(result)

            body = html_template.header_template.replace('{{ --REPLACE-TITLE-- }}', data[key]['title'])
            body = body.replace('{{ --REPLACE-THUMBNAIL-- }}', head_thumbnail)
            head_thumbnail = ""
            text = body.replace('{{ --REPLACE-POSTS-- }}', text).replace('“', '"').replace('”', '"').replace('…', "...").replace("’", "'")
            with open(filename, 'w') as file:
                file.write(text)
            print('Chapter ' + data[key]['title'] + ' processed')

    def make_html(self):
        with open(self.title + '.html', 'w') as quest:
            quest.write(
                html_template
                .upper_template.replace('{{ --REPLACE-TITLE-- }}', self.title)
            )

            for value in self.chapters_files:
                with open(value, 'r') as file:
                    quest.write(file.read())

                os.remove(value)
            quest.write(html_template.lower_template.replace('{{ --REPLACE-THUMBNAIL-- }}', self.thumbnail))
        return self.title + '.html'

    async def prepare_pdf(self):
        s3 = S3Client()
        self.prepare_chapters()

        result = self.make_html()
        print('Preparing css')
        with open('styles.css', 'w') as file:
            file.write(get_css())
        weasyprint.HTML(filename=result).write_pdf(self.title + '.pdf', stylesheet=[weasyprint.CSS(filename='styles.css')])
        # pdfkit.from_file(result, self.title + '.pdf', css='styles.css')
        os.remove(result)
        os.remove('styles.css')
        await s3.upload_file(self.title + '.pdf')

        os.remove(self.title + '.pdf')
        print('Backup finished')

        return await s3.get_file_url(self.title + '.pdf')