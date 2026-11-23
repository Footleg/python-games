from vector_objs import Vector_Object, Obj_Types
from glyphs import CHAR_PRESETS

class Scores:
    """ Score tracking class with high score management and entry UI
    """

    def __init__(self, hardware, drawGlyphCallback):
        # Create hardware instances
        self.display = hardware
        self.timer = hardware.create_timer()

        # Screen Constants
        self.MAXSCREEN_X = int(hardware.width - 1)
        self.MAXSCREEN_Y = int(hardware.height - 1)
        self.SCALE       = int(1000)
        self.MAX_X = self.MAXSCREEN_X * self.SCALE # Calc. once as used a lot
        self.MAX_Y = self.MAXSCREEN_Y * self.SCALE # Calc. once as used a lot
        self.SCREEN_RADIUS = self.MAX_X // 2
        self.SCREEN_RADIUS_SQRD = self.SCREEN_RADIUS**2
        if self.display.circular:
            self.scoreY = self.SCALE * 18
        else:
            self.scoreY = self.SCALE * 14
        if self.MAXSCREEN_X > 400:
            self.bigScoreSize = self.SCALE
        else:
            self.bigScoreSize = int(self.SCALE * 0.6)

        # Store drawing callback
        self._draw_glyph = drawGlyphCallback

        # Capture key constants used by the game
        self.KEY_LEFT = hardware.KEY_LEFT 
        self.KEY_RIGHT = hardware.KEY_RIGHT
        self.KEY_UP = hardware.KEY_UP 
        self.KEY_DOWN = hardware.KEY_DOWN
        self.KEY_START = hardware.KEY_START

        self.high_score = 0
        self.high_score_name = ['-','-','-']
        self.all_glyphs_list = []            # end game score digit objects
        self.high_scorer_list = []           # Initials of highest score holder

        self.edit = False

        # Build list of glyph vectors for displaying scores
        for i in range(0, 37):
            if i < 10:
                char = str(i)
            elif i < 36:
                char = chr(55+i)
            else:
                char = '-'
            self.all_glyphs_list.append(Vector_Object(Obj_Types.NUMBER, CHAR_PRESETS[char], 0, 0, self.MAX_Y * 7 // 10, self.bigScoreSize, self.display.white, self.display.black))

        for i in range(0, 3):
            self.high_scorer_list.append(Vector_Object(Obj_Types.NUMBER, CHAR_PRESETS[self.high_score_name[i]], 0, 0, self.MAX_Y * 7 // 10, self.SCALE, self.display.white, self.display.black))

    def allGlyphs(self):
        return self.all_glyphs_list

    def highScoreEntry(self,score):
        # Score entry will get called every frame until it returns true to indicate that editing has finished
        editingDone = False
        if self.edit:
            # Already editing, render score editor
            self._show_score()
            # End editing as edit mode not implemented yet
            self.edit = False
        elif score > self.high_score:
            # New High Score, put into edit mode
            self.high_score = score
            self.edit = True
        else:
            editingDone = True

        return editingDone

    def _show_score(self):
        """ Show score with initials of high scorer """
        # Determine the number of digits
        num = self.high_score
        chars = len(str(self.high_score))

        # Large score at end of game when not a high score
        charSpacing = 30 * self.bigScoreSize
        # High score with initials as a prefix
        chars += 4 # Score digits plus 3 initials and a space
        xPos = (self.MAX_X + 1 + chars * charSpacing - charSpacing) // 2

        for i in range(chars):
            if i < chars - 4:
                digit = num % 10
            else:
                digit = 10

            obj = self.all_glyphs_list[digit]
            obj.x = xPos
            self._draw_glyph(obj, False, eraseLast=False)
            num //= 10

            xPos -= charSpacing

