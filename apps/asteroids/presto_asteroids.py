# ICON joystick
# NAME Asteroids
# DESC Asteroids but with physics!
"""
# Wrapper program to run the Asteroids game on the Pimoroni Presto.
# Place this file in the root of the Presto file system and copy the
# asteroids.py and presto hardware wrapper into a folder 'libs' on the 
# device.
#
# Copyright (C) 2026 Paul Fretwell - aka 'Footleg'
#
# This app launcher runs the Asteroids game using a hardware wrapper
# for the Pimoroni Presto.
#
# This code is released under the [GPL-3.0 License](https://opensource.org/license/gpl-3.0).
#
"""
from libs.presto2350 import Hardware_Wrapper
from libs.asteroids import AsteroidsGame

# Set the font used for text on screen
#screen.font = pixel_font.load("/system/assets/fonts/bacteria.ppf")
    
# Create the display device (hardware)
display = Hardware_Wrapper()

# Create the game instance with the display
game = AsteroidsGame(display)

# Initialize the game
game.initialize()

# Called every frame, to update the game state and the content on the screen
while True:
    game.update()
