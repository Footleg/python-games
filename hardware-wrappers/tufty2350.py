'''
# Tufty hardware wrapper, to enable programs to run on Tufty2350 badgeware.
# Put this file in the assets folder on the Badge OS file system.
# The Hardware_Wrapper class is passed into the constructor of your app so
# all hardware interaction (e.g. graphics drawing, button or key presses) is
# done through this hardware abstraction layer. This way the app does not need
# any hardware dependencies in the code and can run on any hardware that you
# write a suitable hardware wrapper for.
#
# Copyright (c) 2026 Paul Fretwell - aka 'Footleg'
#
# This code is released under the [MIT License](http://opensource.org/licenses/MIT).
#
# Note: The hardware abstraction framework is provided under the MIT license, but
# individual apps in this repo are licensed under GNU GENERAL PUBLIC LICENSE v3
'''

from machine import Timer, reset
from time import sleep_ms, sleep_us, ticks_diff, ticks_us, sleep
import ujson as json
from random import random
from math import cos,log,sqrt

class Hardware_Wrapper:
    # Methods to wrap timing functions. Just return MicroPython utime methods
    @staticmethod
    def sleep(seconds):
        """Sleep for the given number of seconds."""
        sleep(seconds)

    @staticmethod
    def sleep_ms(milliseconds):
        """Sleep for the given number of milliseconds."""
        sleep_ms(milliseconds)

    @staticmethod
    def sleep_us(microseconds):
        """Sleep for the given number of microseconds."""
        sleep_us(microseconds)

    @staticmethod
    def ticks_ms():
        """Return the current ticks elapsed in milliseconds."""
        return ticks_us() // 1000

    @staticmethod
    def ticks_us():
        """Return the current ticks elapsed in microseconds."""
        return ticks_us()

    @staticmethod
    def ticks_diff(ticks1, ticks2):
        """Calculate the difference between two ticks values."""
        return ticks_diff(ticks1, ticks2)

    @staticmethod
    def color_from_rgb(r, g, b):
        """ Convert RGB values to a color object of the correct type for this hardware"""
        return color.rgb(r, g, b)

    # Map key constants used for control.
    # Different apps ask for control inputs for different purposes, 
    # so we have duplicate mappings of the badge buttons here to suit
    # multiple apps.
    KEY_A = BUTTON_A
    KEY_B = BUTTON_B
    KEY_C = BUTTON_C

    KEY_UP = BUTTON_UP
    KEY_DOWN = BUTTON_DOWN
    KEY_LEFT = BUTTON_DOWN
    KEY_RIGHT = BUTTON_UP

    KEY_START = KEY_B
    KEY_FIRE = KEY_A
    KEY_RUN = KEY_C
    KEY_SHIELD = KEY_B

    def __init__(self):
        self.width = screen.width
        self.height = screen.height
        self.circular = False
        self.fontWidth = 14
        self.fontHeight = 20
        self.black = color.rgb(0, 0, 0)
        self.white = color.rgb(255, 255, 255)
        self.red = color.rgb(255, 0, 0)
        self.green = color.rgb(0, 255, 0)
        self.blue = color.rgb(0, 0, 255)
        self.cyan = color.rgb(0, 255, 255)
        self.magenta = color.rgb(255, 0, 255)
        self.yellow = color.rgb(255, 255, 0)

    def show(self):
        pass

    def fill(self, colour):
        screen.pen = colour
        screen.clear()

    def fill_rect(self, x, y, w, h, colour):
        screen.pen = colour
        screen.shape(shape.rectangle(x, y, w, h))

    def text(self, text, x, y, colour):
        screen.pen = colour
        screen.text(text, x, y)

    def line(self, x1, y1, x2, y2, colour):
        screen.pen = colour
        screen.shape(shape.line(x1, y1, x2, y2, 1))

    def pixel(self, x, y, colour):
        self.fill_rect(x, y, 2, 2, colour)

    def circle(self, x, y, radius, colour, filled=True):
        screen.pen = colour
        screen.shape(shape.circle(int(x), int(y), max(int(radius), 1)))
        if filled == False:
            screen.pen = self.black
            screen.shape(shape.circle(int(x), int(y), max(int(radius - 1), 1), 1))

    def is_key_held(self, key):
        # Check if a key is currently being held
        return badge.held(key) 

    def get_held_key(self):
        # Return one currently held key, or None when no key is held
        for key in (self.KEY_A, self.KEY_B, self.KEY_C,
                    self.KEY_UP, self.KEY_DOWN, self.KEY_LEFT, self.KEY_RIGHT):
            if badge.held(key):
                return key
        return None

    def create_timer(self):
        return Timer()

    def reset(self):
        reset()

    def load_data(self, filename, id_str):
        """Load scores from JSON file."""
        state = {}
        State.load(filename, state)

        # Convert state data format into scores dictionary
        scorer_names = []
        high_scores = []
        for key, value in sorted(state.items()):
            scorer_names.append(key[1:])
            high_scores.append(value)

        data = {}
        data[id_str] = [
            {"score": score, "name": name}
            for score, name in zip(high_scores, scorer_names)
        ]

        if isinstance(data, dict):
            return data

    def save_data(self, data, filename, id_str):
        """Save data to a JSON file."""
        score_data = data.get(id_str)
        scorer_names = []
        high_scores = []
        idx = 1
        for entry in score_data:
            score = entry.get("score")
            name_txt = entry.get("name")
            scorer_names.append(f"{idx}{name_txt}")
            high_scores.append(score)
            idx += 1
        state = {name: val for name, val in zip(scorer_names, high_scores)}

        State.save(filename, state)

    def _gamma_unit(self, shape):
        """Sample from Gamma(shape, 1.0) for shape > 0."""
        if shape < 1.0:
            # Boost shape to >= 1 using Johnk-style scaling
            u = random()
            return self._gamma_unit(shape + 1.0) * (u ** (1.0 / shape))

        d = shape - 1.0 / 3.0
        c = 1.0 / sqrt(9.0 * d)

        while True:
            # Box-Muller normal draw (MicroPython-safe)
            u1 = max(random(), 1e-12)
            u2 = random()
            z = sqrt(-2.0 * log(u1)) * cos(6.283185307179586 * u2)

            v = 1.0 + c * z
            if v <= 0.0:
                continue
            v = v * v * v

            u = random()
            if u < 1.0 - 0.0331 * (z * z) * (z * z):
                return d * v
            if log(u) < 0.5 * z * z + d * (1.0 - v + log(v)):
                return d * v
            
    def betavariate(self, alpha, beta):
        """Replacement for random.betavariate, which is not available in MicroPython."""
        if alpha <= 0.0 or beta <= 0.0:
            raise ValueError("alpha and beta must be > 0")

        if alpha == 1.0 and beta == 1.0:
            return random()
        if beta == 1.0:
            return random() ** (1.0 / alpha)
        if alpha == 1.0:
            return 1.0 - (random() ** (1.0 / beta))

        x = self._gamma_unit(alpha)
        y = self._gamma_unit(beta)
        total = x + y
        return 0.0 if total == 0.0 else x / total
    
    def hypot(self, x, y):
        """Replacement for math.hypot, which is not available in MicroPython."""
        return sqrt(x**2 + y**2)
