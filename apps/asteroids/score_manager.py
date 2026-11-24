from vector_objs import Vector_Object, Obj_Types
from glyphs import CHAR_PRESETS

class Scores:
    """ Score tracking class with high score management and entry UI
    """

    def __init__(self, hardware, drawGlyphCallback, score_size):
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
        self.bigScoreSize = score_size

        # Store drawing callback
        self._draw_glyph = drawGlyphCallback

        # Capture key constants used by the game
        self.KEY_LEFT = hardware.KEY_LEFT 
        self.KEY_RIGHT = hardware.KEY_RIGHT
        self.KEY_UP = hardware.KEY_UP 
        self.KEY_DOWN = hardware.KEY_DOWN
        self.KEY_START = hardware.KEY_START

        self.name_length = 3
        self.num_names = 5
        self.edit_idx = 0
        self.high_scores = []
        self.high_score_names = []
        for i in range(self.num_names):
            name = []
            for j in range(self.name_length):
                name.append('-')
            self.high_score_names.append(name)
            self.high_scores.append(0)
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
        elif score > self.high_scores[len(self.high_scores)-1]:
            # New High Score, work out position to insert into table
            idx = len(self.high_scores) - 1
            while idx > 0 and score > self.high_scores[idx]:
                idx -= 1
            self.high_scores[idx] = score
            self.edit_idx = idx
            self.edit = True

            # DEBUG
            self.high_score_names[self.edit_idx] = ['T','E','S']
        else:
            editingDone = True

        return editingDone

    def _show_score(self):
        """ Show score with initials of high scorer """
        # Determine the number of digits
        score = self.high_scores[self.edit_idx]
        chars = len(str(score))

        # High score with initials as a prefix
        charSpacing = 30 * self.bigScoreSize
        chars += self.name_length + 1 # Score digits plus name chars and a space
        xPos = (self.MAX_X + 1 + chars * charSpacing - charSpacing) // 2

        for i in range(chars):
            idx = chars - i
            if idx > self.name_length + 1:
                # Render score digit (glyph index will equal value of digit)
                glyph_idx = score % 10
                score //= 10
            elif idx <= self.name_length:
                # Render a letter from the name being edited
                char = self.high_score_names[self.edit_idx][idx-1]
                glyph_idx = ord(char) - 55
                if glyph_idx < 0:
                    # Special case for -
                    glyph_idx = len(self.all_glyphs_list) - 1
            else:
                # Skip for space
                glyph_idx = -1

            if glyph_idx > 0:
                obj = self.all_glyphs_list[glyph_idx]
                obj.x = xPos
                self._draw_glyph(obj, False, eraseLast=False)

            xPos -= charSpacing

