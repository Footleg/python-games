'''
# Pygame virtual hardware wrapper, to enable programs to be developed, tested 
# and run on a computer.
# 
# App runners import this directly from the repo, so it does not need deploying
# beyond just cloning the code from github.
# 
# The Hardware_Wrapper class is passed into the constructor of your app so
# all hardware interaction (e.g. graphics drawing, button or key presses) is
# done through this hardware abstraction layer. This way the app does not need
# any hardware dependencies in the code and can run on any hardware that you
# write a suitable hardware wrapper for. This module also provides a Python 
# implementation of the Timer class found in MicroPython, so that apps which use
# a timer to trigger a callback function can run on a computer. 
#
# Copyright (c) 2026 Paul Fretwell - aka 'Footleg'
#
# This code is released under the [MIT License](http://opensource.org/licenses/MIT).
#
# Note: The hardware abstraction framework is provided under the MIT license, but
# individual apps in this repo are licensed under GNU GENERAL PUBLIC LICENSE v3
'''

import pygame
import pygame.freetype
from time import sleep, time
import threading
import json
from random import betavariate
from math import hypot

class Hardware_Wrapper:
    # Methods to wrap timing functions to implement equivalent to MicroPython utime methods
    @staticmethod
    def sleep(seconds):
        """Sleep for the given number of seconds."""
        sleep(seconds)

    @staticmethod
    def sleep_ms(milliseconds):
        """Sleep for the given number of milliseconds."""
        sleep(milliseconds / 1000.0)

    @staticmethod
    def sleep_us(microseconds):
        """Sleep for the given number of microseconds."""
        sleep(microseconds / 1000000.0)

    @staticmethod
    def ticks_ms():
        """Return the current time in milliseconds."""
        return int(time() * 1000)

    @staticmethod
    def ticks_us():
        """Return the current time in microseconds."""
        return int(time() * 1000000)

    @staticmethod
    def ticks_diff(ticks1, ticks2):
        """Calculate the difference between two ticks values."""
        return ticks1 - ticks2

    @staticmethod
    def color_from_rgb(r, g, b):
        """ Convert RGB values to a color object of the correct type for this hardware"""
        return [r, g, b]


    # Map key constants used for control. You can map as many as your hardware
    # provides here, but apps will only use the ones they reference in their code.
    KEY_A = pygame.K_a
    KEY_B = pygame.K_b
    KEY_C = pygame.K_c
    KEY_D = pygame.K_d
    KEY_E = pygame.K_e
    KEY_F = pygame.K_f
    KEY_G = pygame.K_g
    KEY_H = pygame.K_h
    KEY_I = pygame.K_i
    KEY_J = pygame.K_j
    KEY_K = pygame.K_k
    KEY_L = pygame.K_l
    KEY_M = pygame.K_m
    KEY_N = pygame.K_n
    KEY_O = pygame.K_o
    KEY_P = pygame.K_p
    KEY_Q = pygame.K_q
    KEY_R = pygame.K_r
    KEY_S = pygame.K_s
    KEY_T = pygame.K_t
    KEY_U = pygame.K_u
    KEY_V = pygame.K_v
    KEY_W = pygame.K_w
    KEY_X = pygame.K_x
    KEY_Y = pygame.K_y
    KEY_Z = pygame.K_z
    KEY_0 = pygame.K_0
    KEY_1 = pygame.K_1
    KEY_2 = pygame.K_2
    KEY_3 = pygame.K_3
    KEY_4 = pygame.K_4
    KEY_5 = pygame.K_5
    KEY_6 = pygame.K_6
    KEY_7 = pygame.K_7
    KEY_8 = pygame.K_8
    KEY_9 = pygame.K_9
    KEY_LEFT = pygame.K_LEFT
    KEY_RIGHT = pygame.K_RIGHT
    KEY_UP = pygame.K_UP
    KEY_DOWN = pygame.K_DOWN

    # Additional purpose focused key aliases
    KEY_START = pygame.K_RETURN
    KEY_FIRE = pygame.K_SPACE
    KEY_RUN = pygame.K_RCTRL
    KEY_SHIELD = pygame.K_LCTRL

    def __init__(self, w, h, circular=False):
        pygame.init()
        self.width = w
        self.height = h
        self.circular = circular
        self.screen = pygame.display.set_mode((self.width, self.height))
        pygame.display.set_caption("Asteroids with Physics")
        self.font = pygame.freetype.SysFont('Arial', 12)
        self.fontWidth = 8
        self.fontHeight = 14
        self.black = [0, 0, 0]
        self.white = [255, 255, 255]
        self.red = [255, 0, 0]
        self.green = [0, 255, 0]
        self.blue = [0, 0, 255]
        self.cyan = [0, 255, 255]
        self.magenta = [255, 0, 255]
        self.yellow = [255, 255, 0]
        
        self.keys_held = {}  # Track keys being held
        self.should_quit = False

    def set_font(self, name, size):
        self.font = pygame.freetype.SysFont(name, size)
        self.fontWidth = size * 50 // 100
        self.fontHeight = size * 80 // 100

    def fill(self, color):
        self.screen.fill(color)

    def text(self, text, x, y, color):
        self.font.render_to(self.screen, (x, y), text, color)

    def line(self, x1, y1, x2, y2, color):
        pygame.draw.line(self.screen, color, (x1, y1), (x2, y2))

    def fill_rect(self, x, y, width, height, color):
        pygame.draw.rect(self.screen, color, (x, y, width, height))

    def pixel(self, x, y, color):
        self.screen.set_at((int(x), int(y)), color)

    def circle(self, x, y, radius, color, filled=True):
        if filled:
            pygame.draw.circle(self.screen, color, (int(x), int(y)), max(int(radius), 1))
        else:
            pygame.draw.circle(self.screen, color, (int(x), int(y)), max(int(radius), 1), width=1)

    def show(self):
        if self.circular:
            self.circle(self.width//2, self.height//2, self.width//2, self.yellow, False)
        pygame.display.flip()
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.should_quit = True
            elif event.type == pygame.KEYDOWN:
                self.keys_held[event.key] = True
            elif event.type == pygame.KEYUP:
                self.keys_held[event.key] = False

    def quit_requested(self):
        return self.should_quit

    def is_key_held(self, key):
        # Check if a key is currently being held
        return self.keys_held.get(key, False)

    def get_held_key(self):
        # Return one currently held key, or None when no key is held
        for key, held in self.keys_held.items():
            if held:
                return key
        return None

    def reset(self):
        self.fill(self.black)

    def create_timer(self):
        return TIMER()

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

    def save_data(self, data, filename,id=""):
        # id is not needed here, but some other hardware wrappers require it
        try:
            with open(f"{filename}.json", "w") as f:
                json.dump(data, f, indent=2)
        except (OSError, ValueError, TypeError) as e:
            print(f"Failed to save data to file: {e}")

    def betavariate(self, alpha, beta):
        """Wrap random.betavariate, which is not available in MicroPython so requires a hardware abstraction"""
        return betavariate(alpha, beta)
    
    def hypot(self, x, y):
        """Wrap math.hypot, which is not available in MicroPython so requires a hardware abstraction"""
        return hypot(x, y)

class TIMER:
    # Define timer modes as constants
    ONE_SHOT = 0
    PERIODIC = 1

    def __init__(self):
        self._timer = None
        self._callback = None
        self._args = None

    def init(self, period, mode, callback=None, arg=None):
        """
        Initialize the timer.

        Args:
            period (int): The period in milliseconds.
            mode (int): The timer mode (e.g., Timer.ONE_SHOT or Timer.PERIODIC).
            callback (function): The callback function to execute.
            arg (optional): Additional argument to pass to the callback.
        """
        self.deinit() # Reset in case it already fired before being reinitialized
        self._period = period / 1000.0  # Convert to seconds
        self._mode = mode
        self._callback = callback
        self._args = arg if arg is not None else ()

        self.start()

    def deinit(self):
        """Deinitialize the timer."""
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def start(self):
        """Start the timer."""
        if self._timer is not None:
            self._timer.cancel()
        else:
            if self._mode == TIMER.ONE_SHOT:
                self._timer = threading.Timer(self._period, self._execute_callback)
            elif self._mode ==  TIMER.PERIODIC:
                self._timer = threading.Timer(self._period, self._periodic_callback)
            else:
                raise ValueError("Invalid timer mode")

            # Start the timer
            self._timer.start()

    def _execute_callback(self):
        """Execute the callback once."""
        if self._callback is not None:
            self._callback(self._args)

    def _periodic_callback(self):
        """Execute the callback periodically."""
        if self._callback is not None:
            self._callback(self._args)
        self.start()  # Restart the timer for periodic execution

