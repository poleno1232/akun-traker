import re
import random

from typing import List


class Roller:
    def __init__(self):
        self.error_message = "Invalid roll"
        self.roll_regex = re.compile('[1-9]+[0-9]*d[0-9]+')
        self.mod_regex = re.compile('[+\-][1-9]*[0-9]+')
        self.threshold_regex = re.compile('t[1-9]+[0-9]*')
        random.seed()

    def decipher_string(self, string: str):
        string_list = string.split('|')
        string = string_list[0]
        comment = ''

        if len(string_list) > 1:
            comment = string_list[1].strip(' ') + '\n\n'
        string = string.replace(' ', '')

        roll = self.roll_regex.match(string)
        if roll is None:
            return self.error_message
        string = string.replace(roll[0], '')
        roll_text = roll[0]

        mod = self.mod_regex.search(string)
        if mod:
            if mod.start() != 0:
                return self.error_message
            string = string.replace(mod[0], '')

        threshold = self.threshold_regex.search(string)
        if threshold:
            string = string.replace(threshold[0], '')

        individual = string.find('i')
        if individual > 0:
            return self.error_message
        is_individual = individual == 0
        string = string.replace('i', '')

        if string != '':
            return self.error_message

        rolls = self.calculate_roll(
            roll[0],
            int(mod[0]) if mod else 0,
            is_individual
        )

        result = self.calculate_threshold(rolls, threshold[0] if threshold else None)

        original_rolls = []
        modded_rolls = []

        if threshold:
            successes = 0
            for roll in result['rolls']:
                original_rolls.append(str(roll['result']))
                modded_rolls.append(str(roll['result'] + rolls['mod']))
                successes += int(roll['is_successful'])

            deciphered = ','.join(original_rolls)
            if rolls['mod'] > 0:
                deciphered += " + " + str(rolls['mod'])
            elif rolls['mod'] < 0:
                deciphered += " - " + str(rolls['mod'])[1:]
            deciphered += " = " + ','.join(modded_rolls) + " (" + str(successes) + " successes!)"
        else:
            for roll in result['rolls']:
                original_rolls.append(str(roll['result']))
                modded_rolls.append(str(roll['result'] + rolls['mod']))

            deciphered = ','.join(original_rolls)
            if rolls['mod'] > 0:
                deciphered += " + " + str(rolls['mod'])
            elif rolls['mod'] < 0:
                deciphered += " - " + str(rolls['mod'])[1:]
            deciphered += " = " + ','.join(modded_rolls)

        string = "Dice of " + roll_text
        if mod:
            if rolls['mod'] > 0:
                string += " + " + str(rolls['mod'])
            elif rolls['mod'] < 0:
                string += " - " + str(rolls['mod'])[1:]
        if threshold:
            string += " with threshold " + threshold[0].replace('t', '')

        return comment + string + "\n" + deciphered

    def calculate_roll(self, roll: str, mod: int, is_individual: bool):
        parts = roll.split('d')
        result = dict()

        number = int(parts[0])
        size = int(parts[1])
        result['mod'] = mod
        result['rolls'] = list()

        if is_individual:
            for i in range(number):
                result['rolls'].append({'result': random.randrange(1, size)})
        else:
            roll_result = 0
            for i in range(number):
                roll_result += random.randrange(1, size)
            result['rolls'].append({'result': roll_result}.copy())

        return result

    def calculate_threshold(self, rolls: dict, threshold):
        if threshold is not None:
            threshold_value = int(threshold.replace('t', ''))

            for roll in rolls['rolls']:
                roll['is_successful'] = roll['result'] + rolls['mod'] >= threshold_value

        return rolls
