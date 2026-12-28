'''
# Presto hardware wrapper, to enable programs to run on Presto hardware.
# Put this file along with the app in a folder 'libs' on the Presto.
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

import ujson as json

from machine import Timer, reset, I2C
from time import sleep_ms, sleep_us, ticks_diff, ticks_us, sleep
from presto import Presto
from qwstpad import ADDRESSES, QwSTPad
from random import random
from math import cos,log,sqrt


# Setup for the Presto display
presto = Presto(ambient_light=True,full_res=True)
screen = presto.display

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
        return screen.create_pen(r, g, b)

    # Map key constants used for control.
    # Different apps ask for control inputs for different purposes, 
    # so we have duplicate mappings of the badge buttons here to suit
    # multiple apps.
    KEY_A = "A"
    KEY_B = "B"
    KEY_X = "X"
    KEY_Y = "Y"

    KEY_UP = "U"
    KEY_DOWN = "D"
    KEY_LEFT = "L"
    KEY_RIGHT = "R"

    KEY_START = KEY_B
    KEY_FIRE = KEY_A
    KEY_RUN = KEY_X
    KEY_SHIELD = KEY_B

    def __init__(self):

        # Get the width and height from the display
        WIDTH, HEIGHT = screen.get_bounds()

        # General Constants
        I2C_PINS = {"id": 0, "sda": 40, "scl": 41}  # The I2C pins the QwSTPad is connected to
        I2C_ADDRESS = ADDRESSES[0]                  # The I2C address of the connected QwSTPad
        BRIGHTNESS = 1.0                            # The brightness of the LCD backlight (from 0.0 to 1.0)
        
        i2c = I2C(**I2C_PINS)                  # The I2C instance to pass to the QwSTPad
        
        try:
            self.qwstpad = QwSTPad(i2c, I2C_ADDRESS)
        except OSError:
            while True:
                show_message("QwSTPad: Not Found!\n\nConnect a QwSTPad and try again :)")

        print("QwSTPad: Connected ... Starting")

        self.width = WIDTH
        self.height = HEIGHT
        self.circular = False
        self.fontWidth = 12
        self.fontHeight = 18
        self.black = screen.create_pen(0, 0, 0)
        self.white = screen.create_pen(255, 255, 255)
        self.red = screen.create_pen(255, 0, 0)
        self.green = screen.create_pen(0, 255, 0)
        self.blue = screen.create_pen(0, 0, 255)
        self.cyan = screen.create_pen(0, 255, 255)
        self.magenta = screen.create_pen(255, 0, 255)
        self.yellow = screen.create_pen(255, 255, 0)

    def show(self):
        presto.update()

    def fill(self, colour):
        screen.set_pen(colour)
        screen.clear()

    def fill_rect(self, x, y, w, h, colour):
        screen.set_pen(colour)
        screen.rectangle(x, y, w, h)

    def text(self, text, x, y, colour):
        screen.set_pen(colour)
        screen.text(text, x, y)

    def line(self, x1, y1, x2, y2, colour):
        screen.set_pen(colour)
        screen.line(x1, y1, x2, y2, 1)

    def pixel(self, x, y, colour):
        self.fill_rect(x, y, 2, 2, colour)

    def circle(self, x, y, radius, colour, filled=True):
        screen.set_pen(colour)
        screen.circle(int(x), int(y), max(int(radius), 1))
        if filled == False:
            screen.set_pen(self.black)
            screen.circle(int(x), int(y), max(int(radius - 1), 1))

    def is_key_held(self, key):
        # Check if a key is currently being held
        button = self.qwstpad.read_buttons()        
        return button[key]

    def get_held_key(self):
        # Return one currently held key, or None when no key is held
        buttons = self.qwstpad.read_buttons()
        for key in (self.KEY_A, self.KEY_B, self.KEY_X, self.KEY_Y,
                    self.KEY_UP, self.KEY_DOWN, self.KEY_LEFT, self.KEY_RIGHT):
            if buttons[key]:
                return key
        return None

    def create_timer(self):
        return Timer()

    def reset(self):
        reset()

    def load_data(self,filename,id=""):
        # id is not needed here, but some other hardware wrappers require it
        try:
            with open(f"{filename}.json", "r") as f:
                data = json.load(f)

            if isinstance(data, dict):
                return data

        except (OSError, ValueError, TypeError) as e:
            # File not found or invalid JSON
            print(f"Failed to load data from file: {e}")

    def save_data(self,data,filename,id=""):
        # id is not needed here, but some other hardware wrappers require it
        try:
            with open(f"{filename}.json", "w") as f:
                json.dump(data, f)
        except (OSError, ValueError, TypeError) as e:
            print(f"Failed to save data to file: {e}")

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
