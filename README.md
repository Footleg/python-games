# Python Games

Games written in python using a hardware abstraction architecture so they are runnable using Pygame on a computer, or on microcontrollers using MicroPython. Example hardware wrapper classes are provided for Pygame and for the Pimoroni Tufty2350 badge (<https://badgewa.re>) and Presto. There is a hardware wrapper for the EMFcamp Tildagon/Spacegon badge in a separate repo to publish this as a badge app (<https://github.com/Footleg/tildagon-asteroids>).

## apps

Each directory under apps contains a game or example graphics application which can run on any of the supported hardware platforms. You can run any on them on a computer with Python and Pygame installed. (Install Pygame into Python using: `pip install pygame` ). Just run the run_app.py file in the directory for the app you want to run under Pygame.

To run on the Tufty2350 badge, copy the directory under apps into the apps directory on the badge for the app you want to install. You can change the icon.png file to give your app its own custom icon in the Badge OS menu screen. See below for how to deploy the relevant hardware wrapper.

## hardware-wrappers

This directory contains the hardware wrappers. The Hardware_Wrapper class is passed into the constructor of your app so all hardware interaction (e.g. graphics drawing, button or key presses) is done through the hardware abstraction layer. This way the app does not need any hardware dependencies in the code and can run on any hardware that you write a suitable hardware wrapper for. The hardware wrapper provides a common interface graphics methods, including how to define colours, and button or keyboard input. The wrapper also provides a set of methods for timing functions and an implementation of the Timer class found in Micropython, so that apps can run on both full Python or on Micropython without requiring any code changes.

### Pygame Wrapper

The hardware-pygame wrapper is ready to be used by any of the apps via their `run_app.py` launch scripts. Just clone this git repo on a computer and launch the run_app.py script in any of the app folders. These have been tested on Windows and Linux.

### Pimoroni Presto

The Presto Launcher treats all python files in the root of the filesystem as apps, so we need to put most of the files into a sub folder. Create a folder `libs` on the Presto, and put the `presto2350.py` hardware wrapper in that folder. Copy the `presto_asteroids.py` file into the root of the filesystem. All the other application files need to go in the `libs` folder along with the hardware wrapper. For example, for the asteroids game copy the app files(`asteroids.py`, `glyphs.py`,`score_manager.py`,`vector_objs.py`) into the `libs` folder. The app should appear in the launcher.

### Tufty2350 Badge

To run an app on Badge OS, first copy the `tufty2350.py` file into the 'assets' directory on the badge, then create a folder for the app inside the 'apps' directory on the badge. For example, for the asteroids game, create a folder `asteroids` and copy the `__init__.py`, `icon.png` file and the app python files (`asteroids.py`, `glyphs.py`,`score_manager.py`,`vector_objs.py`) into this folder on the badge. The app should appear as a new icon on the Badge OS menu screen.
