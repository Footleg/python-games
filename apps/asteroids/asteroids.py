""" 
# A hardware agnostic game implementation by Footleg.
# 
# Based on code published under a GPL-3.0 license at https://github.com/samneggs/pi-pico in 2021.
#
# I refactored the original code into a reusable class where a hardware wrapper class is passed in
# allowing it to be used with any device. The game class knows nothing about the hardware it is 
# running on. The original code controlled the game loops so animation sequences could run 
# in their own loops. In this version the game clock is controlled by the application outside the 
# game class, so all animations need to render just one frame before returning control to the host 
# program. This requires state to be stored in the class between frames.
# 
# With the ability to potentially run on any hardware I have rewritten the game to scale to 
# different sizes of display. This required much display-area based gameplay tuning so it remained
# fun at different scales. Now you can shoot rocks in a vast area of space on a large display. It
# may look calm initially with a few distance rocks and lots of space to fly around in, but it
# quickly gets chaotic as rocks split in two over and over. A physics engine has been added
# so now the rocks bounce off each other, and your shield. Suddenly you can find yourself being
# bounced around in space like a billiard ball.
#
# This version copyright (C) 2026 Paul Fretwell - aka 'Footleg'
# 
# Released under the [GPL-3.0 License](https://opensource.org/license/gpl-3.0).

   FIXED: Prevent ship still being able to fire and thrust while its exploding.
   FIXED: Exploding ship parts need to continue moving in the direction of the ship.
   FIXED: Lives markers steal the A from GAME OVER message.
   FIXED: Scores and Lives are not being displayed. Seem to be drawn and immediately cleared.
   FIXED: Game Over text is not centred on all screen sizes.
   FIXED: Thrust kills frame rate on Tufty badge. Limit if fps drops below 20
   FIXED: Rate of ship slowing needs to be proportional to speed
   FIXED: Hitbox of asteroids is too small, so ship appears to pass through them.
   FIXED: Missiles can double hit asteroids, so a big rock splits and the same 
          missile hits one of the children before being deactivated.
   FIXED: Objects are not drawn across screen wrap boundaries, so larger rocks
          suddenly jump from one side of the screen to the other. 
   FIXED: Calculate total rock payload of game (total asteroids if all broke down to smallest).
          Introduce a new rock if it falls below a threshold to avoid the almost empty screen
          as rocks are taken out.
   FIXED: Wrap object collision detection, so collisions are detected with wrapped
          portions of asteroids, and wrapped portions can be hit by missiles.
   FIXED: Measure fps in title sequence to set feature toggles if frame rate below a threshold.
   FIXED: Increase rock minimum speed on each addition.
   FIXED: Too many fragmenting asteroids kills fps. Reduce fragments when multiple hits.
   FIXED: Hitboxes are square. Change to object centre distance basis.
   FIXED: Ship to asteroid collisions use only centre point of ship, so parts of ship can pass 
          through asteroids.
   FIXED: Smallest asteroids are taken out of play before explosion animation.
   FIXED: Ship can start game with rotational momentum from previous game.
   FIXED: If you manage to shoot all the rocks, no new rocks spawn.
   FIXED: Asteroids gain too much momentum on splitting. Especially the small ones.
   FIXED: After entering a high score name, an additional letter explosion is triggered. Obvious on slower devices.
   FIXED: Missiles live after the game restarts if on screen from last game.
   FIXED: Ship is not destroyed when it collides with an asteroids and the asteroid is destroyed.
    DONE: Replace red ship with bubble shield for protection. Make it possible to activate in game.
    DONE: Asteroids can overlap when they split. Make them deflect off each other.
    DONE: Make movement speed time based so not affected by frame rate.
    DONE: Make shield stay on for a few seconds after the last bounce.
    DONE: Add shield off period before allowing re-activation.
    DONE: Splitting of asteroids does not conserve momentum. Needs replimentation.
    DONE: Use wrapped collision detection for ship both for asteroids collisions and shield bounces.
    DONE: Ship should be able to shoot itself.
    DONE: Support circular screen wrapping.
    DONE: Centre score and set spacing based on font size per hardware device.
    DONE: Shrink life markers on smaller screens and move to bottom for circular screens.
    DONE: Missiles travel too far on bigger screens, and are too closely spaced at slower frame rates.
    DONE: Missiles pass through asteroids in the bottom left screen corner.
    DONE: Add rotational momentum to ship.
    DONE: Transfer rotation to ship on collision with asteroids.
    DONE: Rewrite Vector Glyphs implementation to use dictionary of glyph objects
    DONE: Add high scores saving.
    DONE: Replace all text use with vector glyphs
    DONE: Ship should fragment into more pieces when it is hit.
    DONE: Ship rotation should not stop unless reverse thrust applied. Just slow to smallest amount.
    DONE: Asteroids should slow ship when destroying it, so break up has reduced momentum from collision.
    DONE: Make missiles larger 2x2 pixels on higher resolution screens.
    DONE: Show level messages on screen for a few seconds on each level start.
    DONE: Show level progress with a progress bar indicator.
    DONE: Ship scores points when collision with asteroid destroys rock.
    TODO: Randomise the addition of new rocks so sometimes 2 smaller rocks spawn in place of one larger.
    TODO: Allow max rock size up to 10, but increment the max as a level difficultly as the game progresses.
    TODO: Rarely spawn a super large rock (based on screen size).
    TODO: Require larger rocks to take multiple hits to split them. Base points on hits and splits.
    TODO: Titles very slow on Presto. Speed up on slower boards and get to high score entry faster.
    TODO: Add flying saucer which shoots towards ship position. These bullets should also hit rocks, but 
          not increment the score. This will force player to move.
    TODO: Shooting flyling saucer should increment lives.
    TODO: Hitboxes circles are not centred on mean distance of points from centre.
    TODO: Missiles have ship velocity added to them, which means you can create 
          stationary missiles when flying pointing backwards. These need to eventually expire.
    TODO: Add special weapons. Massive promity pulse and cluster bombs.
    TODO: Add multi-player support.

    BUGS:
    BUG: Ship can get stuck on asteroid in centre when respawned in. Need to detect this and move them away from each other.
    BUG: Ship is a bit too large on 240 x 240
    BUG: Collision circles are being wrapped in debug mode when wrapping is not applied due to low frame rates.
    BUG: On level 2 on Presto I shot all the rocks and it never incremented to level 3.
         (Possibly a tick roll-over bug which I may have now fixed)
""" 
from math import sin,cos,pi,radians,sqrt
from random import random,randint
import array

try:
    from score_manager import Scores
    from vector_objs import Vector_Object, Obj_Types
    from glyphs import CHAR_PRESETS, Glyph
except ImportError:
    # Some environments (i.e. Pimoroni Presto app launcher) require the path to include libs as a parent folder
    from libs.score_manager import Scores # type: ignore[import-not-found]
    from libs.vector_objs import Vector_Object, Obj_Types # type: ignore[import-not-found]
    from libs.glyphs import CHAR_PRESETS, Glyph # type: ignore[import-not-found]

class Point():
    def __init__(self):
        self.x = 0
        self.y = 0
        self.ax = 0
        self.ay = 0
        self.c = 0
        self.exp = 0
        self.deg = 0
        self.active = 0
        
class GAME_MODE():
    TITLE = 1
    PLAY = 2
    GAME_OVER = 3

# Static data for UI elements (shared across instances)
rotn = [-3,-2,-1,1,2,3] # tumble, removed zero
scoring = [0,100,50,40,30,20,15,10,5,2,1] # points scored for each asteroid size
VECTORSCALE = 40000 # Object radii are divided by this when plotting on screen

class AsteroidsGame:
    """ Main game class that encapsulates all asteroids game logic.

        Hardware wrapper is passed in so the game does not need to 
        contain any hardware specific code. It just calls the methods
        on the hardware object and that handles interfacing with the
        actual hardware the game is running on.
    """
    
    def __init__(self, hardware):
        # Create hardware instances
        self.display = hardware
        self.timer = hardware.create_timer()

        # Screen Constants
        self.MAXSCREEN_X = int(hardware.width - 1)
        self.MAXSCREEN_Y = int(hardware.height - 1)
        self.SCALE       = int(1000)
        self.MAX_X = self.MAXSCREEN_X * self.SCALE # Calc. once as used a lot
        self.MAX_Y = self.MAXSCREEN_Y * self.SCALE # Calc. once as used a lot
        self.MIN_X = 2 * self.MAX_X // 100 # 2 percent of screen width
        self.MIN_Y = 2 * self.MAX_Y // 100 # 2 percent of screen height

        self.SCREEN_RADIUS = self.MAX_X // 2
        self.SCREEN_RADIUS_SQRD = self.SCREEN_RADIUS**2
        if self.display.circular:
            self.scoreY = self.SCALE * 18
        else:
            self.scoreY = self.SCALE * 14
        if self.MAXSCREEN_X > 400:
            self.bigScoreSize = self.SCALE
        else:
            self.bigScoreSize = self.SCALE  // 2
        self.ySpacing = 25 * self.bigScoreSize // self.SCALE

        # Capture key constants used by the game
        self.KEY_LEFT = hardware.KEY_LEFT 
        self.KEY_RIGHT = hardware.KEY_RIGHT
        self.KEY_UP = hardware.KEY_UP 
        self.KEY_DOWN = hardware.KEY_DOWN
        self.KEY_START = hardware.KEY_START
        self.KEY_FIRE = hardware.KEY_FIRE
        self.KEY_RUN = hardware.KEY_RUN
        self.KEY_SHIELD = hardware.KEY_SHIELD

        # Game parameters calculated once to save repeated computation
        self.high_scores_id = f"aste{'c' if hardware.circular else 'r'}{hardware.width * hardware.height//38400:02d}"
        if self.display.circular:
            self.msg_y_pos = self.MAXSCREEN_Y * 5 // 8
        else:
            self.msg_y_pos = self.MAXSCREEN_Y * 6 // 8
        if self.MAXSCREEN_X < 799:
            self.wrap_msgs = True
        else:
            self.wrap_msgs = False
            
        # Game performance flags
        self._title_frm_count = 0
        self._fps_tracked = 0
        self.title_fps = 0
        self.fps = 25                
        self.fpsComp = 1.0  # Controls game animations so initialise to target fps

        # Game parameters affecting difficulty. Some depend on screen area.
        playAreaDiagonal = hardware.width * 1000 // self.SCALE # Diameter of circular playing area
        playArea = hardware.width * hardware.height * 1000 // self.SCALE # Area of rectangle
        if hardware.circular:
            playArea = int(pi * (hardware.width / 2)**2 * 1000 // self.SCALE) # Area of circle
        else:
            playAreaDiagonal = int(hardware.hypot(hardware.width, hardware.height) * 1000 / self.SCALE) # Diagonal of rectangle
        self.progBarHeight = max(2,int(playAreaDiagonal//500))
        self.asteroid_max_size = min(10, int(sqrt(playAreaDiagonal) / 7.4))
        self.initial_asteroids = max(1,int(playArea**0.25 / 9))
        self.max_asteroids = int((max(2, int(sqrt(hardware.width * hardware.height) // (50 * 2**(self.asteroid_max_size-2))))) * (2**self.asteroid_max_size) * 8)
        self.max_missiles = playAreaDiagonal // 45
        self.max_hits = 2 # Number of collisions per asteroid (plus 1 per size increment, so smallest rocks destroyed on 3rd collision)
        self.debug = False
        self.hitbox_scale = 0.98 # 1.0 is exact mean object size
        self.initial_lives = 3 # Initial number of lives
        self.max_asteroid_speed = int(120 * sqrt(playAreaDiagonal)) # maximum speed of the smallest rock. Larger are proportionately slower
        self.max_split_power = int(self.max_asteroid_speed * 1.5) # Maximum random energy added to asteroids when split
        self.max_ship_tumble = 250
        self.ship_spin_power = 1.8  # Amount of rotational trust given to the ship per 1/25th of a second
        self.adj_spin_power = self.ship_spin_power
        self.wrap = False

        # Game state
        self.game_mode = GAME_MODE.TITLE
        self.title_sequence_stage = 0
        self.highscore_just_confirmed = False
        self.score = 0
        self.level = 0
        self.addingRocks = True

        # Single objects
        self.scoreTracker = Scores(hardware, self._update_object, self.bigScoreSize, self.high_scores_id, "asteroids_scores")
        shipGlyph = Glyph([0, 140, 180, 220, 0], [30, 30, 18, 30, 30],"^")
        shipGlyphCrash = Glyph([0, 31, 113, 140, 180, 220, 248, 329, 0], [30, 13, 14, 30, 18, 30, 14, 13, 30],"^")
        shipSize = 3 * self.SCALE // 2
        self.shipTemplate = Vector_Object(Obj_Types.SHIP, shipGlyph, 0, self.MAX_X // 2, self.MAX_Y // 2, shipSize, self.display.green, self.display.black)
        self.shipCrashTemplate = Vector_Object(Obj_Types.SHIP, shipGlyphCrash, 0, 0, 0, shipSize, self.display.white, self.display.black)
        self.shipTemplate.coll = self.shipTemplate.size * 6 # Sets size of unshielded ship collision boundary
        self.shipTemplate.lives = self.initial_lives
        self.ship = self.shipTemplate.clone()
        self.shield_was_on = False
        self.shield_on_tick = 0
        self.shield_off_tick = 0
        self.shield_max_time = 2_500_000
        self.message = ""
        self.message_on_tick = 0
        self.message_show_time = 5_000_000
        
        # Game object lists
        self.missiles = []              # missile point list
        self.rocks = []                # asteroid point list
        self.expPnts = []              # explode point list
        self.exhausty = []             # exhaust list
        self.asteroids = []            # asteroids list
        self.titleLetts = []           # title letters
        self.over_list = []            # game over text
        self.score_list = []           # in game score digit objects
        
        # Lookup tables
        self.isin = array.array('i', range(0, 361))
        self.icos = array.array('i', range(0, 361))
        
        # Initialize colour shades
        self.white_shades = []
        self.red_shades = []
        self.grey2red_shades = []
        self.yellow_shades = []
        self._init_shades()

        if self.debug:
            self.backcolour = self.display.magenta
        else:
            self.backcolour = self.display.black
        
        # Game counters and state
        self.gticks = self.display.ticks_us()
        self.last_payload_count_tick = 0
        self.total_rock_payload = 0
        self.peak_rock_payload = 0
        self.rfire = 0 # Counts frames since a shot was last fired
        self.demo = 0                  # 1 = demo mode
        self.num_asteroids = self.initial_asteroids    # number of asteroids to start level
        self.active_asteroids = self.num_asteroids
        self.asteroid_count = 0
        self.last_bar_width = self.MAXSCREEN_X // 2
    
    def _init_shades(self):
        """Initialize colour shade arrays."""
        for i in range(0, 32):
            shade = i * 8
            self.white_shades.append(self.display.color_from_rgb(shade, shade, shade))
            self.red_shades.append(self.display.color_from_rgb(shade, 0, 0))
            if i < 16:
                self.grey2red_shades.append(self.display.color_from_rgb(shade//2, shade//2, shade//2))
            else:
                self.grey2red_shades.append(self.display.color_from_rgb(shade, 248-shade, 248-shade))
            self.yellow_shades.append(self.display.color_from_rgb(shade, shade, 0))
    
    def _perimeter(self, obj):
        """Sets the postion of an object randomly on the perimeter of the play area."""
        x = randint(0, self.MAX_X)
        y = randint(0, self.MAX_Y)
        p = randint(0, self.MAX_X * 2 + self.MAX_Y * 2)
        if p < self.MAX_Y:
            x = 0
        elif p > self.MAX_X * 2 + self.MAX_Y:
            x = self.MAX_X
        elif p < self.MAX_X + self.MAX_Y:
            y = 0
        else:
            y = self.MAX_Y
        obj.x = x
        obj.y = y
    
    def _init_isin(self):
        """Initialize integer sin lookup table."""
        for i in range(0, 361):
            self.isin[i] = int(sin(radians(i)) * 10000)
    
    def _init_icos(self):
        """Initialize integer cos lookup table."""
        for i in range(0, 361):
            self.icos[i] = int(cos(radians(i)) * 10000)
    
    def _init_title_letts(self):
        """Initialize title letter objects."""
        title_text = ['A','S','T','E','R','O','I','D','S']
        for i in range(0, 9):
            self.titleLetts.append(Vector_Object(Obj_Types.LETTER, CHAR_PRESETS[title_text[i]], 0, 0, 0, 0, self.display.white, self.display.black))
    
    def _init_game_over(self):
        """Initialize game over text objects."""
        title_text = ['G','A','M','E','O','V','E','R']
        for i in range(0, 8):
            self.over_list.append(Vector_Object(Obj_Types.LETTER, CHAR_PRESETS[title_text[i]], 0, 0, 0, 0, self.display.white, self.display.black))
    
    def _show_title(self, objs):
        """ Animated title screen update frame. """
        if self.title_sequence_stage == 0:
            # Initialise new title sequence
            self.display.fill(self.display.black)
            self.title_pos_x = self.MAX_X // 2
            self.title_pos_y = self.MAX_Y // 8
            self.y_inc = self.MAX_Y // 6000
            self.size_inc = self.MAX_Y // 22000
            self.max_title_size = self.MAX_X // 400
            self.lett_exp_idx = 0
            self.lett_exp_next = 0
            # Reset letters for title sequence
            for obj in objs:
                obj.exp = 0
                obj.size = 0
                obj.colour = self.display.white
                obj.back_colour = self.display.red
        elif self.title_sequence_stage < 20: # 20 frames after letters stop enlarging
            # First stage is zooming in of the title letters, trailing red (fades from black to red)
            # title sequence stage remains == 1 until letters reach their full size,
            # then it starts incrementing so the letters stay in the same place for 20 cycles
            self._animate_star_zoom(self.title_pos_y + self.max_title_size * 60)
            
            # Move letters to the left of screen centre each per frame. 
            # Amount is proportional to number of letters so the title stays in the centre.
            title_pos_x = (self.MAX_X // 2) - objs[0].size * (len(objs) - 1) * 16
            offset_x = 0
            still_growing = False
            for obj in objs:
                # Enlarge letters until they reach max size
                if obj.size < self.max_title_size:
                    self.title_pos_y += self.y_inc
                    obj.size += self.size_inc
                    obj.x = title_pos_x + (offset_x * obj.size * 32)
                    obj.y = self.title_pos_y + obj.size * 60
                    obj.back_colour = self.red_shades[26 * obj.size // self.max_title_size]
                    still_growing = True
                else:
                    # Stop enlarging letters
                    obj.tumble = 0
                    
                self._update_object(obj, False)
                offset_x += 1
            
            if still_growing:
                # Take off one as letters are still growing
                self.title_sequence_stage -= 1
                if self.title_fps == 0:
                    # Capture fps to calc average during title sequence
                    self._fps_tracked += self.fps
                    self._title_frm_count += 1
        elif self.lett_exp_idx < len(objs):
            # We get here when title letters have been displayed at full size for 20 cycles
            # Now we make each of them explode in turn. We come into this code block if
            # there are letters still to explode.
            obj = objs[self.lett_exp_idx]

            # Need to prep letters for explode first.
            if self.lett_exp_idx == self.lett_exp_next:
                # Prep this letter for explode
                obj.exp = 0
                self._init_explode(obj, 50, 1)
                self.lett_exp_next += 1
                # Wipe letter out
                obj.size = 0
                self._update_object(obj, False)
            else:
                # Iterate explosion one frame until the number of explosion cycles has elapsed for this letter
                if obj.exp < 10:
                    self._explode()
                    obj.exp += 1
                else:
                    self._explode_cleanup()
                    if self.lett_exp_idx == len(objs) - 1:
                        if self.game_mode == GAME_MODE.TITLE:
                            # Last letter to explode, so display start message
                            self.scoreTracker.show_text(self.msg_y_pos, "Press Start", self.display.green)
                            
                    # Set next letter to explode index after all the checks above.
                    self.lett_exp_idx = self.lett_exp_next

            # Take off one as letters are still exploding
            self.title_sequence_stage -= 1

        elif self.game_mode == GAME_MODE.GAME_OVER and self.title_sequence_stage > 20:
            # Show big score for 200 cycles after Game Over before returning to title screen
            self._animate_star_zoom(self.title_pos_y + self.max_title_size * 60)
            if self.title_sequence_stage > 220:
                self.title_sequence_stage = -1 # So it gets incremented to zero by next frame update
                self.game_mode = GAME_MODE.TITLE
        elif self.game_mode == GAME_MODE.TITLE:
            # Idling on title screen, show star zoom animation
            self._animate_star_zoom(self.title_pos_y + self.max_title_size * 60)
            if self.title_sequence_stage > 400:
                # Title has been showing high scores long enough, restart it
                self.title_sequence_stage = -1 # So it gets incremented to zero by next frame update
            elif self.title_sequence_stage > 125:
                # Title has been idling for around 100 frames, wipe Press Start message and show the high scores
                if self.display.circular:
                    self.display.fill_rect(self.MAXSCREEN_X * 1 // 10, self.MAXSCREEN_Y * 9 // 16, 
                                            self.MAXSCREEN_X * 8 // 10, self.MAXSCREEN_Y * 4 // 16, self.display.black)
                else:
                    self.display.fill_rect(self.MAXSCREEN_X * 1 // 10, self.MAXSCREEN_Y * 11 // 16, 
                                            self.MAXSCREEN_X * 8 // 10, self.MAXSCREEN_Y * 4 // 16, self.display.black)
                self.scoreTracker.show_highscores()
        else:
            # We get here when game mode is GAME_OVER.
            # We keep looping to here until high score name editing is done (or if not a high score just once to show the score)
            if self.scoreTracker.highScoreEntry(self.score, self.msg_y_pos):
                # Score editing is finished
                if self.highscore_just_confirmed:
                    # Jump straight to showing the high scores part of the title sequence
                    self.lett_exp_idx = len(self.titleLetts) # So change in number of letters does not trigger another letter explosion
                    self.game_mode = GAME_MODE.TITLE
                    self.title_sequence_stage = 125
                else:
                    # Just show score as was not a high score
                    self._show_score(2)
                #self.highscore_just_confirmed = True
            else:
                # Still in high score edit, so set flag to avoid showing normal score
                # This flag also prevents KEY_START launching a new game until it is reset 
                # after score editing is finished
                self.highscore_just_confirmed = True
                # Take off one as we are in edit loop until use commits their name
                self.title_sequence_stage -= 1

        self.title_sequence_stage += 1
        if self.display.is_key_held(self.KEY_START):
            if not self.highscore_just_confirmed:
                # Start a new game
                self._reset_game()
        else:
            self.highscore_just_confirmed = False # Reset flag to allow new games to start again

    def _init_score_glyphs(self):
        """Initialize score display objects."""
        for i in range(0, 10):
            self.score_list.append(Vector_Object(Obj_Types.NUMBER, CHAR_PRESETS[str(i)], 0, 0, self.scoreY, self.SCALE // 2, self.display.green, self.display.black))
    
    def _show_score(self,mode):
        """ Show score during games, at end of game and high score table """
        # Determine the number of digits
        num = self.score
        chars = len(str(self.score))

        if mode == 1:
            # Small score during game
            charSpacing = 16 * self.SCALE
            if self.display.circular:
                xPos = (self.MAX_X + 1 + chars * charSpacing - charSpacing) // 2
            else:
                xPos = charSpacing * 6
        else:
            # Large score at end of game when not a high score
            charSpacing = 30 * self.bigScoreSize
            xPos = (self.MAX_X + 1 + chars * charSpacing - charSpacing) // 2

        scoreCharW = charSpacing//self.SCALE
        scoreCharH = int(1.5 * charSpacing/self.SCALE)
        scoreRectY = self.scoreY//self.SCALE - scoreCharH//2

        for i in range(chars):
            digit = num % 10
            if mode == 1:
                self.score_list[digit].x = xPos
                self.display.fill_rect(xPos//self.SCALE - (scoreCharW//2), scoreRectY, scoreCharW, scoreCharH, 
                                        self.display.red if self.debug else self.backcolour)
                self._update_object(self.score_list[digit], False, eraseLast=False)
            else:
                self.scoreTracker.all_glyphs_dict[chr(digit+48)].x = xPos
                self.scoreTracker.all_glyphs_dict[chr(digit+48)].y = self.MAX_Y * 7 // 10
                self._update_object(self.scoreTracker.all_glyphs_dict[chr(digit+48)], False, eraseLast=False)
            num //= 10
            xPos -= charSpacing
   
    def _draw_lives_remaining(self):
        # Uses the letter A from the GAMEOVER letters list as a life indicator
        spacing = 25 * self.over_list[1].size
        if self.display.circular:
            self.over_list[1].x = self.MAX_X // 2 + spacing * 2
        else:
            self.over_list[1].x = self.MAX_X - self.SCALE * 12
        # Draw lives in a loop, 'clearing' to blue to wipe themselves out on each move
        # which stamps a copy of the marker onto the screen
        self.over_list[1].back_colour = self.backcolour # So old position is erased
        for i in range(0, self.ship.lives):
            self.over_list[1].x -= spacing
            self._update_object(self.over_list[1], False)
            # Set back colour to match front so that it acts as a stamp as marker is drawn next
            self.over_list[1].back_colour = self.over_list[1].colour

    def _game_over(self):
        """Handle game over state."""
        self.over_list[1].colour = self.display.white # Reset A to white as it was used as lives marker
        for i in self.over_list:
            i.size = 0
        self.title_sequence_stage = 0
        self.highscore_just_confirmed = False
        self.game_mode = GAME_MODE.GAME_OVER

    def _reset_game(self):
        """Reset the game state"""
        self.game_mode = GAME_MODE.PLAY
        self.score = 0
        self.level = 1
        self.ship.lives = self.initial_lives
        self.peak_rock_payload = 0
        self.num_asteroids = self.initial_asteroids    # number of asteroids to start level
        self._reset_asteroids() # This sets asteroid_count
        self._init_stars() # Stop stars motion if points have been used for explosions
        self._show_screen_message(f"Level {self.level}",self.msg_y_pos,self.display.blue)
        # On first game start, calculate performance on this hardware
        if self.title_fps == 0:
            # Calc mean title fps
            self.title_fps = self._fps_tracked // self._title_frm_count
            if self.title_fps > 22 and self.display.circular == False:
                self.wrap = True
            if self.title_fps > 25:
                exhaustParticles = 100
                self.exhaustLife = 46
            else:
                exhaustParticles = 50
                self.exhaustLife = 31
            for i in range(0, exhaustParticles):
                self.exhausty.append(Point())


        # Set up letter A from GAMEOVER to act as a lives indicator
        if self.display.width < 350:
            self.over_list[1].size = self.SCALE * 6 // 10
        else:
            self.over_list[1].size = self.SCALE * 8 // 10
        if self.display.circular:
            self.over_list[1].y = self.MAX_Y - self.over_list[1].size * 25
        else:
            self.over_list[1].y = self.SCALE * 20
        self.over_list[1].colour = self.display.blue
        self.over_list[1].exp = 0

        # Reset ship
        self._new_ship()

        # Reset all missiles
        for i in self.missiles:
            i.active = False

        # Clear screen ready for new game
        self.display.fill(self.display.black)

        self.last_payload_count_tick = self.display.ticks_ms()
    
    def _init_asteroids(self):
        """Create asteroids list one time."""
        for j in range(0, self.max_asteroids):
            degs = [0]
            angle = randint(0, 30) + 45
            while angle < 360:
                degs.append(angle)
                angle += randint(0, 30) + 45
            if degs[len(degs)-1] > 320:
                degs[len(degs)-1] = 0
            else:
                degs.append(0)
            rads = [56] + [randint(12, 17) * 4 for _ in range(len(degs) - 2)] + [56]
            astrnd = Glyph(degs,rads,"*")
            self.asteroids.append(Vector_Object(Obj_Types.ASTEROID, astrnd, rotn[randint(0, 5)], 0, 0, 3 * self.SCALE + 1, self.display.white, self.display.black))
            self.asteroids[j].scale = 0.5
            self._perimeter(self.asteroids[j])
            self.asteroids[j].ax = 0
            self.asteroids[j].ay = 0
            if j >= self.num_asteroids:
                self.asteroids[j].active = False
    
    def _reset_asteroids(self):
        """Reset asteroids."""
        # Deactivate all asteroids
        for i in self.asteroids:
            i.active = False
        # Activate and initialise the new set for the level
        for i in range(0, self.num_asteroids):
            self._init_asteroid(self.asteroids[i])
        self.asteroid_count = self.num_asteroids
        self.active_asteroids = self.num_asteroids
        self.total_rock_payload = self._calc_total_rock_payload()

    def _init_asteroid(self, obj):
        """Set initial parameters for a newly created asteroid."""
        obj.active = True
        self._perimeter(obj) # Set position randomly on screen perimeter
        obj.size = self.SCALE * self.asteroid_max_size + 1
        rand = randint(1,12)
        if self.level == 1:
            # 33% chance of one size larger asteroid
            if rand < 3:
                obj.size += self.SCALE
        elif self.level == 2:
            # 50% chance of one size larger asteroid
            if rand < 6:
                obj.size += self.SCALE
        elif self.level == 3:
            # 50% chance of one size larger asteroid, 25% chance 2 larger
            if rand < 6:
                obj.size += self.SCALE
            elif rand < 9:
                obj.size += 2 * self.SCALE
        else:
            # 33% chance of one size larger asteroid, 33% chance 2 larger, 16% change +3
            if rand < 4:
                obj.size += self.SCALE
            elif rand < 8:
                obj.size += 2 * self.SCALE
            elif rand < 10:
                obj.size += 3 * self.SCALE
            
        obj.calc_coll(self.hitbox_scale)
        obj.tumble = rotn[randint(0, 5)]
        obj.exp = 0
        obj.hits = -1
        obj.colour = self.display.white
        
        # Set random speed with minimum threshold
        while abs(obj.ax) + abs(obj.ay) < 120:
            obj.ax = randint(-400, 400)
            obj.ay = randint(-400, 400)
        self._check_max_object_velocity(obj,True)

        # Ensure motion is into screen, not along edge
        if obj.x < self.MIN_X or obj.x > self.MAX_X - self.MIN_X:
            # Near left or right screen edge
            if abs(obj.ax) < abs(obj.ay):
                # Swap x and y velocity so movement is not along screen edge
                acc = obj.ax
                obj.ax = obj.ay
                obj.ay = acc 
        elif obj.y < self.MIN_Y or obj.y > self.MAX_Y - self.MIN_Y:
            # Near top or bottom screen edge
            if abs(obj.ay) < abs(obj.ax):
                # Swap x and y velocity so movement is not along screen edge
                acc = obj.ax
                obj.ax = obj.ay
                obj.ay = acc 

        return obj.size
    
    def _new_ship(self):
        """Reset ship to start position."""
        lives = self.ship.lives
        deg = self.ship.deg
        self.ship = self.shipTemplate.clone()
        self.ship.lives = lives
        self.ship.deg = deg
        self._shields_up()
        if self.wrap_msgs:
            self.display.fill_rect(self.MAXSCREEN_X // 8, self.MAXSCREEN_Y * 3 // 8, self.MAXSCREEN_X * 6 // 8, self.MAXSCREEN_Y * 2 // 8, self.display.black) # Clear message text
        else:
             self.display.fill_rect(0, self.MAXSCREEN_Y * 7 // 16, self.MAXSCREEN_X, self.MAXSCREEN_Y * 2 // 16, self.display.black) # Clear message text
    
    def _init_missiles(self):
        """Create missiles pool."""
        for i in range(0, self.max_missiles):
            self.missiles.append(Point())
    
    def _init_explosion(self):
        """Create explosion particle pool one time."""
        for i in range(0, self.MAXSCREEN_X // 3):
            self.expPnts.append(Point())
    
    def _draw_line(self, x1, y1, x2, y2, colour):
        """Draw a line, scaled to screen co-ordinates."""
        self.display.line(x1 // self.SCALE, y1 // self.SCALE, x2 // self.SCALE, y2 // self.SCALE, colour)
    
    def _draw_circle(self, x1, y1, r, colour):
        """Draw a circle, scaled to screen co-ordinates."""
        self.display.circle(x1 // self.SCALE, y1 // self.SCALE, r // self.SCALE, colour, False)
    
    def _draw_point(self, x, y, colour):
        """Draw a pixel, scaled to screen co-ordinates."""
        self.display.pixel(int(x // self.SCALE), int(y // self.SCALE), colour)
    
    def _draw_object_lines(self, obj, hitbox, colour):
        wrap_x_min = False
        wrap_y_min = False
        wrap_x_max = False
        wrap_y_max = False
        drawHitbox = hitbox and obj.exp < 1
        col_main = colour
        col_x_min = colour
        col_y_min = colour
        col_x_max = colour
        col_y_max = colour
        col_xy_wrap = colour
        if drawHitbox:
            if colour != self.display.black:
                col_main = self.display.red
                if obj.type == Obj_Types.SHIP:
                    # Ship hitbox doubles as shield, so don't use debugging colours
                    col_main = self.red_shades[31 - obj.shield_pwr] 
                    col_x_min = col_main
                    col_y_min = col_main
                    col_x_max = col_main
                    col_y_max = col_main
                    col_xy_wrap = col_main
                else:
                    col_x_min = self.display.magenta
                    col_y_min = self.display.yellow
                    col_x_max = self.display.cyan
                    col_y_max = self.display.blue
                    col_xy_wrap = self.display.green
            self._draw_circle(obj.x, obj.y, obj.coll, col_main)
        
        # Draw copy if wrapping over screen boundary
        if obj.x - obj.coll < 0:
            wrap_x_min = True
            if drawHitbox:
                self._draw_circle(obj.x + self.MAX_X, obj.y, obj.coll, col_x_min)
        elif obj.x + obj.coll > self.MAX_X - 2:
            wrap_x_max = True
            if drawHitbox:
                self._draw_circle(obj.x - self.MAX_X, obj.y, obj.coll, col_x_max)
        if obj.y - obj.coll < 0:
            wrap_y_min = True
            if drawHitbox:
                self._draw_circle(obj.x, obj.y + self.MAX_Y, obj.coll, col_y_min)
        elif obj.y + obj.coll > self.MAX_Y - 2:
            wrap_y_max = True
            if drawHitbox:
                self._draw_circle(obj.x, obj.y - self.MAX_Y, obj.coll, col_y_max)

        if drawHitbox:
            # Consider corner cases also
            if wrap_x_min and wrap_y_min:
                self._draw_circle(obj.x + self.MAX_X, obj.y + self.MAX_Y, obj.coll, col_xy_wrap)
            elif wrap_x_min and wrap_y_max:
                self._draw_circle(obj.x + self.MAX_X, obj.y - self.MAX_Y, obj.coll, col_xy_wrap)
            elif wrap_x_max and wrap_y_min:
                self._draw_circle(obj.x - self.MAX_X, obj.y + self.MAX_Y, obj.coll, col_xy_wrap)
            elif wrap_x_max and wrap_y_max:
                self._draw_circle(obj.x - self.MAX_X, obj.y - self.MAX_Y, obj.coll, col_xy_wrap)

        # Draw object lines
        for i in range(0, obj.pts - 2, 2):
            self._draw_line(obj.pt[i].x, obj.pt[i].y, obj.pt[i + 1].x, obj.pt[i + 1].y, colour)

            if self.wrap:
                # Draw copy if wrapping over screen boundary
                if wrap_x_min and (obj.pt[i].x < 0 or obj.pt[i + 1].x < 0):
                    self._draw_line(obj.pt[i].x + self.MAX_X, obj.pt[i].y, obj.pt[i + 1].x + self.MAX_X, obj.pt[i + 1].y, colour)
                elif wrap_x_max and (obj.pt[i].x > self.MAX_X or obj.pt[i + 1].x > self.MAX_X):
                    self._draw_line(obj.pt[i].x - self.MAX_X, obj.pt[i].y, obj.pt[i + 1].x - self.MAX_X, obj.pt[i + 1].y, colour)
                if wrap_y_min and (obj.pt[i].y < 0 or obj.pt[i + 1].y < 0):
                    self._draw_line(obj.pt[i].x, obj.pt[i].y + self.MAX_Y, obj.pt[i + 1].x, obj.pt[i + 1].y + self.MAX_Y, colour)
                elif wrap_y_max and (obj.pt[i].y > self.MAX_Y or obj.pt[i + 1].y > self.MAX_Y):
                    self._draw_line(obj.pt[i].x, obj.pt[i].y - self.MAX_Y, obj.pt[i + 1].x, obj.pt[i + 1].y - self.MAX_Y, colour)
                # Consider corner cases also
                if wrap_x_min and wrap_y_min and (obj.pt[i].x < 0 or obj.pt[i + 1].x < 0 or obj.pt[i].y < 0 or obj.pt[i + 1].y < 0):
                    self._draw_line(obj.pt[i].x + self.MAX_X, obj.pt[i].y + self.MAX_Y, obj.pt[i + 1].x + self.MAX_X, obj.pt[i + 1].y + self.MAX_Y, colour)
                elif wrap_x_min and wrap_y_max and (obj.pt[i].x < 0 or obj.pt[i + 1].x < 0 or obj.pt[i].y > self.MAX_Y or obj.pt[i + 1].y > self.MAX_Y):
                    self._draw_line(obj.pt[i].x + self.MAX_X, obj.pt[i].y - self.MAX_Y, obj.pt[i + 1].x + self.MAX_X, obj.pt[i + 1].y - self.MAX_Y, colour)
                elif wrap_x_max and wrap_y_min and (obj.pt[i].x > self.MAX_X or obj.pt[i + 1].x > self.MAX_X or obj.pt[i].y < 0 or obj.pt[i + 1].y < 0):
                    self._draw_line(obj.pt[i].x - self.MAX_X, obj.pt[i].y + self.MAX_Y, obj.pt[i + 1].x - self.MAX_X, obj.pt[i + 1].y + self.MAX_Y, colour)
                elif wrap_x_max and wrap_y_max and (obj.pt[i].x > self.MAX_X or obj.pt[i + 1].x > self.MAX_X or obj.pt[i].y > self.MAX_Y or obj.pt[i + 1].y > self.MAX_Y):
                    self._draw_line(obj.pt[i].x - self.MAX_X, obj.pt[i].y - self.MAX_Y, obj.pt[i + 1].x - self.MAX_X, obj.pt[i + 1].y - self.MAX_Y, colour)

   
    def _update_object(self, obj, explode, hitbox=False, eraseLast=True):
        """Blank out game object, move it and redraw it."""
        if obj.type == Obj_Types.SHIP and (self.ship.shields_on or self.shield_was_on):
            # Hitbox doubles as shield for ship
            hitbox = True

        if eraseLast:
            # Draw over last drawn position in background colour to erase object before move
            self._draw_object_lines(obj, hitbox, obj.back_colour)

        # Clear shield was on flag if shield was off on this cycle
        if obj.type == Obj_Types.SHIP and self.ship.shields_on == False and self.shield_was_on:
            self.shield_was_on = False
            hitbox = False # Prevent hitbox being drawn again
            self.ship.coll = self.shipTemplate.coll # Reset collision boundary to ship extent

        if (obj.exp > -1 and obj.tumble == 0) or (obj.size > 0 and obj.tumble != 0):
            self._move_object(obj, explode)
            c = obj.colour
            if obj.exp > 1 and obj.size > 0:
                if obj.hits == 0:
                    c = self.white_shades[(60 - obj.exp)//2]
                else:
                    c = self.grey2red_shades[(60 - obj.exp)//2]
            elif self.debug and obj.hits == -1:
                c = self.display.green
            self._draw_object_lines(obj, hitbox, c)

    def _slow_ship(self):
        """Slow ship down automatically."""
        if self.ship.ax != 0:
            self.ship.ax = self.ship.ax * 199 // 200
        if self.ship.ay != 0:
            self.ship.ay = self.ship.ay * 199 // 200

        # Rotation adjustments
        self.adj_spin_power = self.ship_spin_power * 25 / self.fps
        if abs(self.ship.spin_thrust) > self.adj_spin_power:
            # Apply built up thrust
            if abs(self.ship.tumble) < self.ship_spin_power * 4:
                # At low tumble levels, instantly allow reverse thrust to change direction (or game is too hard)
                if ((self.ship.tumble > 0 and self.ship.spin_thrust < 0)
                or (self.ship.tumble < 0 and self.ship.spin_thrust > 0)):
                    self.ship.tumble = 0
                    self.ship.spin_thrust = 0.0
                    # if self.debug:
                    #     print("Stopped Spin")
            self.ship.tumble += self.ship.spin_thrust
            # if self.debug:
            #     print(f"Applied spin: {self.ship.spin_thrust}")
            self.ship.spin_thrust = 0.0
        if abs(self.ship.tumble) > self.max_ship_tumble:
            # Cap max spin speed of ship to prevent crew being pasted over inside of ship
            was = self.ship.tumble
            if self.ship.tumble > 0:
                self.ship.tumble = self.max_ship_tumble
            else:
                self.ship.tumble = -self.max_ship_tumble
            if self.debug:
                print(f"Ship tumble capped: ({was:.2f}) {self.ship.tumble:.2f}")
        elif abs(self.ship.tumble) > self.adj_spin_power * 4:
            # Gradually slow ship spin until a minimum residual rotation remains
            self.ship.tumble = self.ship.tumble * 0.98**(25 / self.fps)
        
    def _move_object(self, obj, explode):
        """Move and update object state."""
        if not obj.active:
            return
        obj.x += int(obj.ax * self.fpsComp)
        obj.y += int(obj.ay * self.fpsComp)

        # Wrap in Y the same for any screen shape
        if obj.y > self.MAX_Y:
            obj.y = 0
        if obj.y < 0:
            obj.y = self.MAX_Y
        # Wrapping in X depends on screen shape
        if self.display.circular and obj.exp == 0:
            x_centre = obj.x - self.SCREEN_RADIUS
            x_max = sqrt(self.SCREEN_RADIUS_SQRD - (obj.y - self.SCREEN_RADIUS)**2) + (self.SCALE * 4)
            if x_centre < -x_max or x_centre > x_max:
                if x_centre < 0:
                    obj.x = x_max + self.SCREEN_RADIUS
                else:
                    obj.x = -x_max + self.SCREEN_RADIUS
                obj.y = -(obj.y - self.SCREEN_RADIUS) + self.SCREEN_RADIUS
        else:
            if obj.x > self.MAX_X:
                obj.x = 0
            if obj.x < 0:
                obj.x = self.MAX_X

        if obj.tumble:
            if obj.type == Obj_Types.SHIP:
                obj.deg += int(obj.tumble * 6 / self.fps) # Ship spins slower than asteroids for same tumble level
            else:
                obj.deg += int(obj.tumble * self.fpsComp)
            while obj.deg > 359:
                obj.deg -= 360
            while obj.deg < 0:
                obj.deg += 360
        
        # Recalculate coordinates of all points in the vector for object position, rotation, scale and explode state
        if explode:
            degBase1 = obj.deg + (26 * obj.exp // 30)
            degBase2 = obj.deg - (26 * obj.exp // 30)
            # Set how fast the object parts appear to fly apart
            obj.size += obj.size // 50
        else:
            degBase1 = obj.deg
            degBase2 = obj.deg
        for i in range(0, obj.pts - 2, 2):
            deg1 = degBase1 + obj.glyph.deg[i // 2]
            deg2 = degBase2 + obj.glyph.deg[1 + i // 2]
            if obj.type == Obj_Types.SHIP and explode:
                deg1 += obj.randExpldSpin[i]
                deg2 += obj.randExpldSpin[i+1]
            while deg1 > 359:
                deg1 -= 360
            while deg2 > 359:
                deg2 -= 360
            obj.pt[i].x = int(obj.glyph.rad[i // 2] * obj.size * obj.scale * self.icos[deg1] // VECTORSCALE + obj.x)
            obj.pt[i].y = int(obj.glyph.rad[i // 2] * obj.size * obj.scale * self.isin[deg1] // VECTORSCALE + obj.y)
            obj.pt[i + 1].x = int(obj.glyph.rad[1 + i // 2] * obj.size * obj.scale * self.icos[deg2] // VECTORSCALE + obj.x)
            obj.pt[i + 1].y = int(obj.glyph.rad[1 + i // 2] * obj.size * obj.scale * self.isin[deg2] // VECTORSCALE + obj.y)
    
    def _thrust(self):
        """Apply thrust to ship."""
        deg = int(self.ship.deg)
        self.ship.ax = self.ship.ax + self.icos[deg] // 150
        self.ship.ay = self.ship.ay + self.isin[deg] // 150
        self._init_exhaust(False)
    
    def _init_exhaust(self, explode):
        """Initialize exhaust particles."""
        if (self.fps > 20 
            or (self.fps > 18 and self.active_exhaust < 20) 
            or (self.fps > 16 and self.active_exhaust < 10) 
            or (self.fps > 10 and self.active_exhaust < 4)
            ):  
            i = 0
            for j in range(0, len(self.exhausty), 2):
                if i == len(self.exhausty) - 2:
                    i = 0
                else:
                    i += 2
                if self.exhausty[i].active == False:
                    self.exhausty[i].active = True
                    self.exhausty[i + 1].active = True
                    if explode:
                        self.exhausty[i].x = self.ship.x
                        self.exhausty[i].y = self.ship.y
                        self.exhausty[i + 1].x = self.ship.x
                        self.exhausty[i + 1].y = self.ship.y
                        deg1 = randint(-180, 179)
                        deg2 = randint(-180, 179)
                        self.exhausty[i].ax = self.ship.ax + self.icos[deg1] // 10 * 1 + randint(-10, 10) * 10
                        self.exhausty[i].ay = self.ship.ay + self.isin[deg1] // 10 * 1 + randint(-10, 10) * 10
                        self.exhausty[i + 1].ax = self.ship.ax + self.icos[deg2] // 10 * 1 + randint(-10, 10) * 10
                        self.exhausty[i + 1].ay = self.ship.ay + self.isin[deg2] // 10 * 1 + randint(-10, 10) * 10
                    else:
                        self.exhausty[i].x = self.ship.pt[2].x
                        self.exhausty[i].y = self.ship.pt[2].y
                        self.exhausty[i + 1].x = self.ship.pt[6].x
                        self.exhausty[i + 1].y = self.ship.pt[6].y
                        if self.ship.deg > 179:
                            deg = int(self.ship.deg) - 180
                        else:
                            deg = int(self.ship.deg) + 180
                        self.exhausty[i].ax = self.ship.ax + self.icos[deg] // 10 * 1 + randint(-10, 10) * 10
                        self.exhausty[i].ay = self.ship.ay + self.isin[deg] // 10 * 1 + randint(-10, 10) * 10
                        self.exhausty[i + 1].ax = self.ship.ax + self.icos[deg] // 10 * 1 + randint(-10, 10) * 10
                        self.exhausty[i + 1].ay = self.ship.ay + self.isin[deg] // 10 * 1 + randint(-10, 10) * 10
                        return
    
    def _show_exhaust(self):
        """Show exhaust particles."""
        active_count = 0
        for i in self.exhausty:
            if i.active == True:
                i.exp += 1
                self._draw_point(i.x, i.y, self.display.black)
                if i.exp > self.exhaustLife:
                    i.active = False
                    i.exp = 0
                else:
                    active_count += 1
                    i.x += i.ax
                    i.y += i.ay
                    c = self.display.black
                    if i.exp < 31:
                        if randint(0, 1):
                            c = self.red_shades[31 - i.exp]
                        else:
                            c = self.yellow_shades[31 - i.exp]
                    if randint(0, 1):
                        c = self.red_shades[31]
                    else:
                        c = self.yellow_shades[31]
                    self._draw_point(i.x, i.y, c)
        return active_count
    
    def _buttons(self, fps):
        """ Handle button input. """
        if self.ship.exp == 0:
            # Only allow control when ship is not exploding
            if self.display.is_key_held(self.KEY_UP) or self.display.is_key_held(self.KEY_RIGHT):
                self.ship.spin_thrust += self.adj_spin_power #/ 4
                #self.ship.tumble += self.adj_spin_power
                # self.ship.deg += 2 + (50 - fps) // 5
                # if self.ship.deg > 359:
                #     self.ship.deg = 0
            if self.display.is_key_held(self.KEY_DOWN) or self.display.is_key_held(self.KEY_LEFT):
                self.ship.spin_thrust -= self.adj_spin_power #/ 4
                #self.ship.tumble -= self.adj_spin_power
                # self.ship.deg -= 2 + (50 - fps) // 5
                # if self.ship.deg < 0:
                #     self.ship.deg = 359
            if self.display.is_key_held(self.KEY_RUN):
                self._thrust()
            if (self.display.is_key_held(self.KEY_SHIELD) and self.ship.shields_on == False
                and self.display.ticks_diff(self.display.ticks_us(), self.shield_off_tick) > 500000
            ):
                self._shields_up()
            if (self.display.is_key_held(self.KEY_FIRE) and self.ship.shields_on == False) or self.demo:
                if self.rfire > (25 * fps) // 100:
                    self.rfire = 0
                    self._fire()
            if self.demo:
                self.ship.deg += 1
                if self.ship.deg > 359:
                    self.ship.deg = 0
        if (self.display.is_key_held(self.KEY_LEFT) and self.display.is_key_held(self.KEY_UP)
            and self.display.is_key_held(self.KEY_RIGHT) and self.display.is_key_held(self.KEY_DOWN)
        ):
            self.display.reset()
        elif self.display.is_key_held(self.KEY_UP) and self.display.is_key_held(self.KEY_START) and self.display.is_key_held(self.KEY_DOWN):
            self.display.fill(self.display.blue)
    
    def _fire(self):
        """Fire a missile."""
        deg = int(self.ship.deg)
        for i in self.missiles:
            if i.active == False:
                i.active = True
                i.x = self.ship.pt[0].x + self.icos[deg]
                i.y = self.ship.pt[0].y + self.isin[deg]
                i.ax = self.ship.ax + self.icos[deg] // 10 * 3
                i.ay = self.ship.ay + self.isin[deg] // 10 * 3
                return
    
    def _split_asteroid(self, last, energyBoost):
        """ Spawns two smaller asteroids from an existing one.
            Energy boost adds energy during the split (for when asteroids were shot).
        """
        objs = self.asteroids
        parent = objs[last]
        count = 0
        if energyBoost:
            inc = self.max_split_power * self.display.betavariate(1, 4)
            if parent.ax != 0 and parent.ay != 0:
                absVel = abs(self.display.hypot(parent.ax, parent.ay))
                scale = (absVel + inc) / absVel
                parent.ax = int(scale * parent.ax)
                parent.ay = int(scale * parent.ay)
            else:
                parent.ax = int(inc / 8)
                parent.ay = int(self.max_split_power * self.display.betavariate(1, 4) / 8)
        i = last
        for j in range(len(objs)):
            # Find the next inactive asteroid to reactivate
            if i == len(objs) - 1:
                i = 0
            else:
                i += 1
            if objs[i].active == False:
                count += 1
                objs[i].active = True
                objs[i].x = parent.x + randint(-2000, 2000) * 5
                objs[i].y = parent.y + randint(-2000, 2000) * 5
                objs[i].size = parent.size - self.SCALE
                objs[i].tumble = rotn[randint(0, 5)]
                objs[i].calc_coll(self.hitbox_scale)
                objs[i].exp = 0
                objs[i].hits = -1
                # Set speed from parent asteroid plus a random increment
                if count == 1:
                    objs[i].ax = parent.ay
                    objs[i].ay = parent.ax
                else:
                    objs[i].ax = -parent.ay
                    objs[i].ay = -parent.ax
                self._check_max_object_velocity(objs[i],True)
                if count > 1:
                    break

        # Shrink and stop asteroid for it's disintegration as it splits
        parent.size = 4 * parent.size // 10
        parent.tumble = 0
        parent.ax = 0
        parent.ay = 0

    def _check_max_object_velocity(self,obj,cap):
        # Cap the maximum speed
        maxVel = self.max_asteroid_speed * self.SCALE // max(1,obj.size-1)
        if (obj.ax**2 + obj.ay**2) > maxVel**2:
            if cap:
                scale = maxVel / self.display.hypot(obj.ax,obj.ay)
                if self.debug: 
                    print(f"Rock size {obj.size//self.SCALE} vel:{sqrt(obj.ax**2 + obj.ay**2):.1f}, cap:{maxVel}, adj:{self.display.hypot(obj.ax * scale,obj.ay * scale):.1f}")
                    obj.colour = self.display.yellow
                obj.ax = int(obj.ax * scale)
                obj.ay = int(obj.ay * scale)
            else:
                if self.debug: 
                    print(f"Rock size {obj.size//self.SCALE} vel:{sqrt(obj.ax**2 + obj.ay**2):.1f}, cap:{maxVel}")
                    obj.colour = self.display.red

        elif self.debug:
            obj.colour = self.display.white
        else:
            obj.colour = self.display.white

    def _new_asteroid(self, objs):
        """Spawn a new asteroid from outer space."""
        for i in range(len(objs)):
            if objs[i].active == False:
                size = self._init_asteroid(objs[i])
                self.total_rock_payload = self._calc_total_rock_payload()
                return size
    
    def _calc_total_rock_payload(self):
        """ Calculates the maximum potential number of small asteroids the current field 
            could generate if all live asteroids were split down to the smallest size.
        """
        curr_rock_payload = 0
        for j in range(0, len(self.asteroids)):
            # Only count active asteroids which are not exploding
            if self.asteroids[j].active and self.asteroids[j].exp == 0:
                # Add number of potential small asteroids this one could spawn
                curr_rock_payload += 2 ** (self.asteroids[j].size // self.SCALE)

        curr_rock_payload = curr_rock_payload // 2 # 1 rock scores 2, so divide by 2

        # Update peak payload if current payload exceeds it
        if self.peak_rock_payload == 0: # curr_rock_payload > self.peak_rock_payload:
            self.peak_rock_payload = curr_rock_payload

        self.last_payload_count_tick = self.display.ticks_ms()

        return curr_rock_payload
            
    def _object_distance(self, obj1, obj2):
        """Calculate the distance between two objects."""
        sep = sqrt((obj1.x - obj2.x) ** 2 + (obj1.y - obj2.y) ** 2)
        return sep
    
    def _move_miss_new(self):
        """Move missiles and check collisions."""
        for i in range(0, self.max_missiles):
            if (self.missiles[i].active and self.missiles[i].x > -self.SCALE and self.missiles[i].x < self.MAX_X + self.SCALE
                and self.missiles[i].y > -self.SCALE and self.missiles[i].y < self.MAX_Y + self.SCALE
            ):
                # Active bullet is within screen playing area.
                # Erase it
                self._draw_point(self.missiles[i].x, self.missiles[i].y, self.display.black)
                if self.MAXSCREEN_X > 1200:
                    self._draw_point(self.missiles[i].x+1, self.missiles[i].y, self.display.black)
                    self._draw_point(self.missiles[i].x, self.missiles[i].y+1, self.display.black)
                    self._draw_point(self.missiles[i].x+1, self.missiles[i].y+1, self.display.black)
                # Move it
                self.missiles[i].x += int(self.missiles[i].ax * self.fpsComp)
                self.missiles[i].y += int(self.missiles[i].ay * self.fpsComp)
                # Draw it randomly in red or white
                if randint(0, 1):
                    c = self.red_shades[31]
                else:
                    c = self.display.white
                self._draw_point(self.missiles[i].x, self.missiles[i].y, c)
                if self.MAXSCREEN_X > 1200:
                    self._draw_point(self.missiles[i].x+1, self.missiles[i].y, c)
                    self._draw_point(self.missiles[i].x, self.missiles[i].y+1, c)
                    self._draw_point(self.missiles[i].x+1, self.missiles[i].y+1, c)
                # Check asteroids for collision with bullet
                for j in range(0, len(self.asteroids)):
                    if (self.asteroids[j].active and self.missiles[i].active and
                        self.asteroids[j].size > 0 and 
                        self.asteroids[j].exp == 0
                    ):
                        # Conditions met for active asteroid and missile
                        impact = self._check_object_collision(self.missiles[i],self.asteroids[j])
                        if impact:
                            # Asteroid missile collision
                            self.display.pixel(int(self.missiles[i].x // self.SCALE), int(self.missiles[i].y // self.SCALE), self.display.black)
                            self.score += scoring[self.asteroids[j].size // self.SCALE]
                            if self.asteroids[j].size > self.SCALE + 1:
                                self._split_asteroid(j, True)
                            # Start explosion of parent asteroid
                            self._explode_asteroid(self.asteroids[j])
                            self.missiles[i].active = False
                if self.missiles[i].active and self.ship.shields_on == False and self.ship.exp == 0:
                    # Test ship for collision with missile
                    impact = self._check_object_collision(self.missiles[i],self.ship)
                    if impact:
                        # Ship missile collision, erase missile
                        self.display.pixel(int(self.missiles[i].x // self.SCALE), int(self.missiles[i].y // self.SCALE), self.display.black)
                        self.missiles[i].active = False
                        # Explode ship and set flag for self inflicted
                        self._explode_ship()
                        self.ship.self_destruct = True
            else:
                self.missiles[i].active = False

    def _explode_ship(self):
        # Swap ship for a copy of the crash template model, then copy over properties
        ship = self.ship
        self.ship = self.shipCrashTemplate.clone()
        self.ship.x = ship.x
        self.ship.y = ship.y
        self.ship.ax = ship.ax
        self.ship.ay = ship.ay
        self.ship.deg = ship.deg
        self.ship.tumble = ship.tumble
        self.ship.lives = ship.lives
        self.ship.exp = 1
        # Erase old ship
        ship.colour = ship.back_colour
        self._update_object(ship, False, self.debug)
        # Activate exhaust particles as explosion
        self._init_exhaust(True)

    def _explode_asteroid(self,obj):
        # Start explosion of asteroid
        obj.exp = 1
        if self.debug:
            # Erase hitbox as asteroid is destroyed
            self._draw_circle(obj.x, obj.y, obj.coll, obj.back_colour)

    def _check_object_collision(self, objPoint, objPerimeter):
        """ Tests for collision between a point and the perimeter of an object.
            For bullets versus ship or bullets versus asteroids.
        """
        impact = False

        # Cases 0 = no wrap, 1=wrap in x only, 2=wrap in y only, 3=wrap in both
        case = 0
        doCheck = True
        sepX = objPoint.x - objPerimeter.x
        sepY = objPoint.y - objPerimeter.y
        collDistance = objPerimeter.coll

        while impact == False and case < 4:
            # Test if objects are close enough in either x or y for potential collision
            if (doCheck
                and abs(sepX) < collDistance
                and abs(sepY) < collDistance  
            ):
                # Check objects for collision by centre to centre separation distance
                impact = sqrt(sepX**2 + sepY**2) < collDistance

            # Check wrapping cases if no impact
            doCheck = False
            if impact == False:
                if case == 0:
                    # No hit without wrapping. Check if obj2 is to be considered for wrapping
                    if self.wrap == False or (objPerimeter.x - objPerimeter.coll >= 0
                        and objPerimeter.x + objPerimeter.coll <= self.MAX_X
                        and objPerimeter.y - objPerimeter.coll >= 0
                        and objPerimeter.y + objPerimeter.coll <= self.MAX_Y
                    ):
                        # No wrapping to consider, so not a hit
                        case = 4
                else:
                    if case == 1 or case > 2:
                        # Wrap in x if near screen edge
                        if objPerimeter.x - objPerimeter.coll < 0:
                            # Wraps to right side of screen
                            sepX = objPoint.x - (objPerimeter.x + self.MAX_X)
                            doCheck = case == 1 # Only check if only wrapping x
                        elif objPerimeter.x + objPerimeter.coll > self.MAX_X:
                            # Wrap to left side of screen
                            sepX = objPoint.x - (objPerimeter.x - self.MAX_X)
                            doCheck = case == 1 # Only check if only wrapping x
                    else:
                        sepX = objPoint.x - objPerimeter.x

                    if case >= 2:
                        # Wrap in y if near screen edge
                        if objPerimeter.y - objPerimeter.coll < 0:
                            # Wraps to bottom of screen
                            sepY = objPoint.y - (objPerimeter.y + self.MAX_Y)
                            doCheck = True
                        elif objPerimeter.y + objPerimeter.coll > self.MAX_Y:
                            # Wrap to top of screen
                            sepY = objPoint.y - (objPerimeter.y - self.MAX_Y)
                            doCheck = True
                case += 1

        return impact

    def _move_collide(self):
        """Move asteroids and check collisions with ship, including over screen edge wrapping."""
        self.asteroid_count = 0
        shipCollision = False
        for i in range(0, len(self.asteroids)):
            self.asteroid_count += (self.asteroids[i].active == True)
            if self.asteroids[i].active:
                if self.asteroids[i].exp > 0:
                    self.asteroids[i].exp += 1
                else:
                    # Active asteroid, not exploding. Check for collisions against all others
                    primary = self.asteroids[i]
                    collisionFree = True
                    for j in range(i+2):
                        if i == j:
                            # Skip checking against itself
                            continue

                        if j < i+1:
                            other = self.asteroids[j]
                        else:
                            other = self.ship

                        if other.active and other.exp == 0:
                            # Potential collision object
                            case = 0 # Cases 0 = no wrap, 1=wrap in x only, 2=wrap in y only, 3=wrap in both
                            collision = False
                            rd = primary.coll + other.coll
                            sep_x = other.x - primary.x
                            sep_y = other.y - primary.y
                            sep = 0
                            while case < 4 and collision == False:
                                sep = 0.0
                                sep_x = other.x - primary.x
                                sep_y = other.y - primary.y
                                if case == 0:
                                    sep = sqrt(sep_x**2 + sep_y**2)
                                else:
                                    if case == 1 or case > 2:
                                        # Wrap in x if near screen edge
                                        if primary.x - primary.coll < 0:
                                            # Wraps to right side of screen
                                            sep_x = other.x - (primary.x + self.MAX_X)
                                        elif primary.x + primary.coll > self.MAX_X:
                                            # Wrap to left side of screen
                                            sep_x = other.x - (primary.x - self.MAX_X)
                                        elif other.x - other.coll < 0:
                                            # Wraps to right side of screen
                                            sep_x = (other.x + self.MAX_X) - primary.x
                                        elif other.x + other.coll > self.MAX_X:
                                            # Wrap to left side of screen
                                            sep_x = (other.x - self.MAX_X) - primary.x
                                    if case >= 2:
                                        # Wrap in y if near screen edge
                                        if primary.y - primary.coll < 0:
                                            # Wraps to bottom of screen
                                            sep_y = other.y - (primary.y + self.MAX_Y)
                                        elif primary.y + primary.coll > self.MAX_Y:
                                            # Wrap to top of screen
                                            sep_y = other.y - (primary.y - self.MAX_Y)
                                        elif other.y - other.coll < 0:
                                            # Wraps to bottom of screen
                                            sep_y = (other.y + self.MAX_Y) - primary.y
                                        elif other.y + other.coll > self.MAX_Y:
                                            # Wrap to top of screen
                                            sep_y = (other.y - self.MAX_Y) - primary.y
                                    sep = sqrt(sep_x**2 + sep_y**2)

                                if sep > 0.0 and sep < rd:
                                    collision = True
                                else:
                                    if self.wrap == False:
                                        case = 4
                                case += 1

                            if collision:
                                # Collision detected
                                collisionFree = False
                                overlap = (primary.size + other.size) / (2 * sep)
                                if primary.hits >= 0 and other.hits >= 0:
                                    # Only count collision if both asteroids have been collision free (not overlapping). 
                                    # Overlapping asteroids will have hits = -1 until they have moved clear of each other.
                                    if primary.hits > 0:
                                        primary.hits -= 1
                                    if other.hits > 0:
                                        other.hits -= 1
                                        
                                if primary.hits == 0 or (other.type == Obj_Types.ASTEROID and other.hits == 0):
                                    if primary.hits == 0:
                                        # Ship scores points for destroying rock by collision
                                        if other.type == Obj_Types.SHIP:
                                            self.score += scoring[primary.size // self.SCALE]
                                            # Check if ship should explode too
                                            if self.ship.shields_on == False:
                                                shipCollision = True
                                        if primary.size > self.SCALE + 1:
                                            self._split_asteroid(i, False)
                                        self._explode_asteroid(primary)
                                    if other.type == Obj_Types.ASTEROID and other.hits == 0:
                                        if other.size > self.SCALE + 1:
                                            self._split_asteroid(j, False)
                                        self._explode_asteroid(other)
                                else:
                                    ax = 1000 * sep_x / sep
                                    ay = 1000 * sep_y / sep
                                    # if self.debug:
                                    #     print(f"sep:{sep:.1f}, overlap:{overlap:.4f}, velP:{sqrt(primary.ax**2 + primary.ay**2):.1f}, velO:{sqrt(other.ax**2 + other.ay**2):.1f}")
                                    # Slightly inflate pre_power calculated value based on amount of overlap, so objects with more 
                                    # overlap are pushed apart with more force, preventing clustering
                                    pre_power = (sqrt(primary.ax**2 + primary.ay**2) + sqrt(other.ax**2 + other.ay**2)) * (1+overlap/32)

                                    # Asteroid to ship collision
                                    if i+1 == j:
                                        secDiv =  600 # The larger this value the more velocity the ship gives asteroids it collides with
                                        primDiv = 1000
                                        # Extend shield time if on when a ship collision occurs
                                        if self.ship.shields_on:
                                            # if self.debug:
                                            #     print(f"Pre-collision  (ax-ay-vel),Ship,{self.ship.ax},{self.ship.ay},{sqrt(self.ship.ax**2 + self.ship.ay**2):.2f},Rock,{primary.ax},{primary.ay},{sqrt(primary.ax**2 + primary.ay**2):.2f}")
                                            # Transfer rotational force from asteroid to ship
                                            self.ship.tumble -= primary.tumble * primary.coll // 1600
                                            self._shields_up()
                                        else:
                                            shipCollision = True
                                            # Transfer smaller rotational force from asteroid to ship as it is disintegrating
                                            self.ship.tumble -= primary.tumble * primary.coll // 6000
                                            # Slow ship down
                                            other.ax //= 2
                                            other.ay //= 2
                                    else:
                                        secDiv = 1000
                                        primDiv = 1000
                                        # if self.debug:
                                        #     print(f"Pre-collision  (ax-ay-vel),Prim,{primary.ax},{primary.ay},{sqrt(primary.ax**2 + primary.ay**2):.2f},Othr,{other.ax},{other.ay},{sqrt(other.ax**2 + other.ay**2):.2f}")

                                    if i+1 != j or self.ship.shields_on:
                                        # Apply momentum from each object to the other on collision (if not ship crashing)
                                        primary.ax -= int(ax * other.coll / primDiv)
                                        primary.ay -= int(ay * other.coll / primDiv)
                                        other.ax += int(ax * primary.coll / secDiv)
                                        other.ay += int(ay * primary.coll / secDiv)


                                        # Adjust overall power if it was not the same as before the collision
                                        post_power = sqrt(primary.ax**2 + primary.ay**2) + sqrt(other.ax**2 + other.ay**2)
                                        if post_power > 0.0:
                                            scale = pre_power / post_power
                                            primary.ax = int(primary.ax * scale)
                                            primary.ay = int(primary.ay * scale)
                                            other.ax = int(other.ax * scale)
                                            other.ay = int(other.ay * scale)

                                        # Check for over max velocity
                                        self._check_max_object_velocity(primary,False)
                                        if other.type == Obj_Types.ASTEROID:
                                            self._check_max_object_velocity(other,False)
                                        # if self.debug:
                                        #     if i+1 == j:
                                        #         print(f"Post-collision (ax-ay-vel),Ship,{self.ship.ax},{self.ship.ay},{sqrt(self.ship.ax**2 + self.ship.ay**2):.2f},Rock,{primary.ax},{primary.ay},{sqrt(primary.ax**2 + primary.ay**2):.2f}")
                                        #     else:
                                        #         print(f"Post-collision (ax-ay-vel),Prim,{primary.ax},{primary.ay},{sqrt(primary.ax**2 + primary.ay**2):.2f},Othr,{other.ax},{other.ay},{sqrt(other.ax**2 + other.ay**2):.2f}")
                    if collisionFree and primary.hits == -1:
                        # Object not in collision with anything, activate it for hit counting
                        primary.hits = self.max_hits + primary.size // self.SCALE

                self._update_object(self.asteroids[i], (self.asteroids[i].exp > 0), self.debug)
                
                # Check for ship impact with asteroid
                if shipCollision:
                    # Start ship explosion
                    self._explode_ship()
                # Terminate asteroid explosion if slow frame rate
                if (self.fps < 14 and self.asteroids[i].exp > 8):
                    self.asteroids[i].exp = 60
                if (self.asteroids[i].size < 1 or self.asteroids[i].exp > 59):
                    # Draw over asteroid in black to remove it
                    self._update_object(self.asteroids[i], True)
                    self.asteroids[i].active = False
                    self.asteroids[i].exp = 0
    
    def _animate_star_zoom(self, y):
        """Add a star to the field."""
        for i in self.expPnts:
            if i.active == False:
                i.active = True
                i.x = self.MAX_X // 2
                i.y = y
                i.ax = randint(-self.SCALE, self.SCALE) * 10 // 1
                i.ay = randint(-self.SCALE, self.SCALE) * 10 // 1
                break

        self._explode()
    
    def _init_stars(self):
        """Reset velocity of all stars"""
        for i in self.expPnts:
            i.active = False
            i.ax = 0
            i.ay = 0

    def _stars(self):
        """Update and show star field."""
        j = 0
        k = 0
        if self.ship.deg > 179:
            deg = int(self.ship.deg) - 180
        else:
            deg = int(self.ship.deg) + 180
        for i in range(0, self.MAXSCREEN_X // 26):
            if self.expPnts[i].active:
                if self.expPnts[i].x >= 0 and self.expPnts[i].x <= self.MAX_X and self.expPnts[i].y >= 0 and self.expPnts[i].y <= self.MAX_Y:
                    self._draw_point(self.expPnts[i].x, self.expPnts[i].y, self.display.black)
                    self.expPnts[i].x = int(self.expPnts[i].x - self.ship.ax + self.icos[deg] // 10)
                    self.expPnts[i].y = int(self.expPnts[i].y - self.ship.ay + self.isin[deg] // 10)
                    colour = self.display.white
                    self._draw_point(self.expPnts[i].x, self.expPnts[i].y, colour)
                    j += 1
                else:
                    self._draw_point(self.expPnts[i].x, self.expPnts[i].y, self.display.black)
                    self.expPnts[i].active = False
            else:
                k = i
        
        if j < self.MAXSCREEN_X // 26 - 1:
            if self.expPnts[k].x < 0:
                self.expPnts[k].x = self.MAX_X
                self.expPnts[k].y = randint(0, self.MAX_Y)
            elif self.expPnts[k].x > self.MAX_X:
                self.expPnts[k].x = 0
                self.expPnts[k].y = randint(0, self.MAX_Y)
            elif self.expPnts[k].y < 0:
                self.expPnts[k].y = self.MAX_Y
                self.expPnts[k].x = randint(0, self.MAX_X)
            elif self.expPnts[k].y > self.MAX_Y:
                self.expPnts[k].y = 0
                self.expPnts[k].x = randint(0, self.MAX_X)
            else:
                self.expPnts[k].x = randint(0, self.MAX_X)
                self.expPnts[k].y = randint(0, self.MAX_Y)
            self.expPnts[k].active = True
    
    def _init_explode(self, objhit, n, s):
        """Initialize explosion particles."""
        for i in range(0, n):
            self._draw_point(self.expPnts[i].x, self.expPnts[i].y, self.display.black)
            self.expPnts[i].active = True
            self.expPnts[i].x = objhit.x
            self.expPnts[i].y = objhit.y
            self.expPnts[i].ax = objhit.ax + randint(-self.SCALE, self.SCALE) * 10 // s
            self.expPnts[i].ay = objhit.ay + randint(-self.SCALE, self.SCALE) * 10 // s
    
    def _explode(self):
        """Update and show explosion."""
        for i in range(0, len(self.expPnts)):
            if self.expPnts[i].active:
                if (self.expPnts[i].x > -self.SCALE and self.expPnts[i].x < self.MAX_X + self.SCALE
                    and self.expPnts[i].y > -self.SCALE and self.expPnts[i].y < self.MAX_Y + self.SCALE 
                    and self.expPnts[i].exp < 51
                ):
                    self._draw_point(self.expPnts[i].x, self.expPnts[i].y, self.display.black)
                    self.expPnts[i].x = int(self.expPnts[i].x + self.expPnts[i].ax)
                    self.expPnts[i].y = int(self.expPnts[i].y + self.expPnts[i].ay)
                    colour = self.display.white
                    if self.expPnts[i].exp > 20:
                        colour = self.white_shades[51 - self.expPnts[i].exp]
                    self._draw_point(self.expPnts[i].x, self.expPnts[i].y, colour)
                    self.expPnts[i].exp += 1
                else:
                    self._draw_point(self.expPnts[i].x, self.expPnts[i].y, self.display.black)
                    self.expPnts[i].active = False
                    self.expPnts[i].exp = 0
    
    def _explode_cleanup(self):
        """Clean up explosion particles."""
        for i in range(0, len(self.expPnts)):
            if self.expPnts[i].active or 0:
                self._draw_point(self.expPnts[i].x, self.expPnts[i].y, self.display.black)
                self.expPnts[i].active = False
                self.expPnts[i].exp = 0
    
    def _ship_condition(self):
        """Check and update ship state."""
        if self.ship.exp >= 60:
            # Ship finished exploding
            self.ship.lives -= 1
            # Wipe lives indicators so they redraw showing only remaining lives count
            self.display.fill_rect((self.MAX_X - self.SCALE * 90)//self.SCALE, 0, 80, 38, self.display.black)
            if self.ship.lives == 0:
                self._game_over()
            else:
                self._new_ship()
        elif self.ship.exp > 0:
            # Ship is exploding
            self.ship.exp += 1
            if self.ship.self_destruct:
                if self.wrap_msgs:
                    self.scoreTracker.show_text(self.MAXSCREEN_Y // 2 - self.ySpacing, "Player shot", self.display.red)
                    self.scoreTracker.show_text(self.MAXSCREEN_Y // 2 + self.ySpacing, "themselves", self.display.red)
                else:
                    self.scoreTracker.show_text(self.MAXSCREEN_Y // 2, "Player shot themselves", self.display.red)
    
    def _shields_up(self):
        self.ship.shields_on = True
        self.shield_was_on = True
        self.ship.coll = self.ship.size * 10 # Expand collision boundary to just a little over ship extent
        self.shield_on_tick = self.display.ticks_us()

    def _show_screen_message(self,msg,yPos,colour):
        self.message = msg
        self.message_colour = colour
        self.message_yPos = yPos
        self.message_on_tick = self.display.ticks_us()

    def _display_active_message(self):
        if self.display.ticks_diff(self.display.ticks_us(), self.message_on_tick) < self.message_show_time:
            self.scoreTracker.show_text(self.message_yPos, self.message, self.message_colour)
        elif len(self.message) > 0:
            # Clear message
            glyphW = self.bigScoreSize * 30 // self.SCALE
            glyphH = self.bigScoreSize * 45 // self.SCALE
            self.display.fill_rect((self.MAXSCREEN_X - len(self.message) * glyphW) // 2, self.message_yPos - glyphH // 2, len(self.message) * glyphW, glyphH, self.backcolour)
            self.message = ""

    def initialize(self):
        """ Initialize the game. Call this after construction. 
            Called from the primary app, not from within the game.
        """
        self.display.fill(self.display.black)
        self._init_title_letts()
        self._init_isin()
        self._init_icos()
        self._init_explosion()
        self._init_score_glyphs()
        self._init_game_over()
        self._init_asteroids()
        self._init_missiles()
    
    def _calc_fps(self):
        """ Calculate frames per second """
        fps = 1_000_000 // self.display.ticks_diff(self.display.ticks_us(), self.gticks)
        self.gticks = self.display.ticks_us()
        # Display fps on screen for debugging
        if self.debug:
            keys = ""
            if self.display.is_key_held(self.KEY_LEFT):
                keys += " L"
            if self.display.is_key_held(self.KEY_RIGHT):
                keys += " R"
            if self.display.is_key_held(self.KEY_UP):
                keys += " U"
            if self.display.is_key_held(self.KEY_DOWN):
                keys += " D"
            if self.display.is_key_held(self.KEY_FIRE):
                keys += " F"
            if self.display.is_key_held(self.KEY_SHIELD):
                keys += " S"
            if self.display.is_key_held(self.KEY_RUN):
                keys += " T"
            self.display.fill_rect(10, self.MAXSCREEN_Y - self.display.fontHeight - 14, self.display.fontWidth * 34, self.display.fontHeight + 8, self.backcolour)
            self.display.text(f"Lvl:{self.level} fps:({self.title_fps}){fps} payl:{self.total_rock_payload} peak:{self.peak_rock_payload}", 12, self.MAXSCREEN_Y - 25, self.display.blue)

        # Draw level progress bar
        if self.peak_rock_payload > 0 and self.display.circular == False:
            fullBar = (self.peak_rock_payload + 1 - self.peak_rock_payload // 2)
            currBar = (self.total_rock_payload + 1 - self.peak_rock_payload // 2)
            currBarWidth = currBar * self.MAXSCREEN_X // (fullBar * 4)
            self.display.fill_rect(self.progBarHeight + currBarWidth, self.MAXSCREEN_Y - 4, self.last_bar_width - currBarWidth, self.progBarHeight, self.backcolour)
            if self.addingRocks:
                c = self.display.green
            else:
                c = self.white_shades[16]
            self.display.fill_rect(self.progBarHeight, self.MAXSCREEN_Y - 4, currBarWidth, self.progBarHeight, c )
            self.last_bar_width = currBarWidth

            # self.display.fill_rect(10, self.MAXSCREEN_Y - 30, self.display.fontWidth * 4, self.display.fontHeight + 5, self.backcolour)
            # self.display.text(f"{fps}", 12, self.MAXSCREEN_Y - 25, self.display.blue)

        # Prevent zero value on frame before timing starts
        if fps == 0:
            fps = 1

        return fps

    def update(self):
        """Update and render the game. Call this every frame."""
        if self.game_mode == GAME_MODE.PLAY:
            self._show_score(1)            # Redraw score first as it blanks the area behind each digit
            self._display_active_message() # Redraw before vector objects as it blanks the area behind each digit on clearing message
            self._move_collide()           # Process asteroids. Updates asteroid_count to number active.   
            self._ship_condition()         # Animates ship explosion, ends life and resets if fully exploded
            self._update_object(self.ship, self.ship.exp > 0)
            self._move_miss_new()
            self.active_exhaust = self._show_exhaust()
            self._stars()
            self._draw_lives_remaining()
            self._explode() # Update explosion particles (which are also the stars)
            self._slow_ship()
            self.rfire += 1 # Increment frames since last fired counter

            # Check need to add rocks every x seconds
            if self.display.ticks_diff(self.display.ticks_ms(), self.last_payload_count_tick) > 5000 or self.display.ticks_ms() < self.last_payload_count_tick:
                self.total_rock_payload = self._calc_total_rock_payload()
                if self.addingRocks == False and self.total_rock_payload < max(self.peak_rock_payload // 2,1):
                    # Half peak rock payload reached, so set flag to start adding rocks
                    self.addingRocks = True
                    self.level += 1
                    self._show_screen_message(f"Level {self.level}",self.msg_y_pos,self.display.blue)
                    # Increase peak payload by one rocks worth
                    self.peak_rock_payload += (2 ** self.asteroid_max_size)

                if self.addingRocks:
                    if self.total_rock_payload >= self.peak_rock_payload: 
                        # Stop adding rocks
                        self.addingRocks = False
                    else:
                        # Add another asteroid
                        size = self._new_asteroid(self.asteroids)
                        if size == None:
                            # No capacity for new rocks, so set size based on initial rock size
                            size = self.SCALE * self.asteroid_max_size + 1

            # Check if shield should be turned off
            if self.ship.shields_on:
                shieldAge = self.display.ticks_diff(self.display.ticks_us(), self.shield_on_tick)
                self.ship.shield_pwr = 30 * shieldAge // self.shield_max_time
                if shieldAge > self.shield_max_time:
                    self.ship.shield_pwr = 30
                    self.ship.shields_on = False
                    self.shield_off_tick = self.display.ticks_us()

            self.fps = self._calc_fps()
            self.fpsComp = 25 / self.fps
            self._buttons(self.fps)
        else:
            self.fps = self._calc_fps()
            if self.game_mode == GAME_MODE.TITLE:
                self._show_title(self.titleLetts)
            elif self.game_mode == GAME_MODE.GAME_OVER:
                self._show_title(self.over_list)

        self.display.show() # Trigger display update on hardware which does not immediately render drawing commands

        return self.fps
