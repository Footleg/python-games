'''
# Template application project showing how to run an app using the hardware
# abstraction layer on the Pimoroni Presto. Run this file to launch the
# application code. You also need to copy the presto2350.py hardware 
# wrapper file into the Presto file system.
#
# The Hardware_Wrapper class is passed into the constructor of the app so that
# all hardware interaction (e.g. graphics drawing, button or key presses) is
# done through the hardware abstraction layer. This way the app does not need
# any hardware dependencies in the code and can run on any hardware that you
# write a suitable hardware wrapper for.
#
# Copyright (c) 2026 Paul Fretwell - aka 'Footleg'
#
# This code is released under the [MIT License](http://opensource.org/licenses/MIT).
#
# Note: The hardware abstraction framework and this template app are provided under 
# the MIT license, but other apps in this repo are licensed under the GPL-3.0 License.
'''

from libs.presto2350 import Hardware_Wrapper
from libs.graphics_app import demo_app
    
# Create the display device (hardware)
display = Hardware_Wrapper()

# Create the app instance with the display
app = demo_app(display)

# Initialize the app
app.initialize()

# Called every frame, update and render as you see fit!
while True:
    app.update()
