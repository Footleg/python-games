from vector_objs import Vector_Object, Obj_Types
from glyphs import CHAR_PRESETS

class Scores:
    """ Score tracking class with high score management and entry UI
        TODO: Store last used name and apply on next score entry as starting name to edit
        TODO: Set number of high scores in table based on screen height, and name length base on screen width
        TODO: Allow blank space in names charset
        TODO: Allow loading shorter names into game than max name size
        TODO: Display high scores in rotation in titles screen sequence
    """

    def __init__(self, hardware, drawGlyphCallback, score_size, score_id, debug=False):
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

        self.debug = debug
        self.score_id = str(score_id)

        self.name_length = 3
        self.num_names = 5
        self.num_glyphs = 37
        self.highscore_edit_idx = 0
        self.char_edit_idx = 0
        self.high_scores = []
        self.high_score_names = []
        for i in range(self.num_names):
            name = []
            for j in range(self.name_length):
                name.append(self.num_glyphs - 1) # '-'
            self.high_score_names.append(name)
            self.high_scores.append(0)
        self.all_glyphs_list = []            # end game score digit objects
        self.high_scorer_list = []           # Initials of highest score holder
        self.edit = False
        self.commitScore = False
        self.last_edit_tick = self.display.ticks_us()
        self.keys_up_since_tick = self.display.ticks_us()

        # Build list of glyph vectors for displaying scores
        for i in range(0, self.num_glyphs):
            if i < 10:
                char = str(i)
            elif i < 36:
                char = chr(55+i)
            else:
                char = '-'
            self.all_glyphs_list.append(Vector_Object(Obj_Types.NUMBER, CHAR_PRESETS[char], 0, 0, self.MAX_Y * 7 // 10, self.bigScoreSize, self.display.white, self.display.black))

        # Load scores if any
        self.load_high_scores(self.score_id)

    def allGlyphs(self):
        return self.all_glyphs_list

    def highScoreEntry(self,score):
        # Score entry will get called every frame until it returns true to indicate that editing has finished
        editingDone = False
        if self.edit:
            # Already editing, render score editor
            self._show_score(self.highscore_edit_idx,self.MAX_Y * 7 // 10)
            didEdit = False
            ticksSinceEdit = self.display.ticks_diff(self.display.ticks_us(), self.last_edit_tick)
            # Check for keyboard inputs
            if self.display.is_key_held(self.KEY_START):
                # End editing 
                self.commitScore = True # Flag to end edit when key is released
                self._show_highscores()
            # Check if any edit key is held down
            elif self.display.is_key_held(self.KEY_UP) or self.display.is_key_held(self.KEY_DOWN) \
            or self.display.is_key_held(self.KEY_LEFT) or self.display.is_key_held(self.KEY_RIGHT):
                if self.display.ticks_diff(self.display.ticks_us(), self.keys_up_since_tick) < 1_000_000:
                    key_delay = 200_000
                else:
                    key_delay = 50_000
                
                if self.display.is_key_held(self.KEY_UP) and ticksSinceEdit > key_delay:
                    # Increase character index for score name position being edited
                    self.high_score_names[self.highscore_edit_idx][self.char_edit_idx] += 1
                    if self.high_score_names[self.highscore_edit_idx][self.char_edit_idx] >= self.num_glyphs:
                        self.high_score_names[self.highscore_edit_idx][self.char_edit_idx] = 0
                    didEdit = True
                elif self.display.is_key_held(self.KEY_DOWN) and ticksSinceEdit > key_delay:
                    # Increase character index for score name position being edited
                    self.high_score_names[self.highscore_edit_idx][self.char_edit_idx] -= 1
                    if self.high_score_names[self.highscore_edit_idx][self.char_edit_idx] < 0:
                        self.high_score_names[self.highscore_edit_idx][self.char_edit_idx] = self.num_glyphs - 1
                    didEdit = True
                elif self.display.is_key_held(self.KEY_RIGHT) and ticksSinceEdit > key_delay:
                    # Move editing position one character to the right
                    self.char_edit_idx += 1
                    if self.char_edit_idx >= self.name_length:
                        self.char_edit_idx = 0
                    didEdit = True
                elif self.display.is_key_held(self.KEY_LEFT) and ticksSinceEdit > key_delay:
                    #  Move editing position one character to the left
                    self.char_edit_idx -= 1
                    if self.char_edit_idx < 0:
                        self.char_edit_idx = self.name_length - 1
                    didEdit = True
            else:
                # No edit keys held, so set last edit tick to allow another key press immediately
                self.last_edit_tick = self.display.ticks_us() - 200_000
                self.keys_up_since_tick = self.display.ticks_us()
                if self.commitScore:
                    editingDone = True
                    self.save_high_scores(self.score_id)
                    self.edit = False

            if didEdit:
                self.last_edit_tick = self.display.ticks_us()
            
        elif score > self.high_scores[len(self.high_scores)-1]:
            # New High Score
            self.commitScore = False 
            self.char_edit_idx = 0
            # Work out position to insert into table
            endidx = len(self.high_scores) - 1
            idx = endidx
            while idx >= 0 and score > self.high_scores[idx]:
                idx -= 1
            idx += 1
            # Move all the high scores and names below this position down one
            for i in range(endidx - idx):
                p = endidx - i
                self.high_scores[p] = self.high_scores[p - 1]
                self.high_score_names[p] = self.high_score_names[p - 1].copy()
            # Set new high score
            self.high_scores[idx] = score
            self.highscore_edit_idx = idx
            self.edit = True
        else:
            editingDone = True

        return editingDone

    def _show_score(self, score_idx, y_pos):
        """ Show score with initials of high scorer """
        # Determine the number of digits
        score = self.high_scores[score_idx]
        chars = len(str(score))

        # High score with initials as a prefix
        charSpacing = 30 * self.bigScoreSize
        chars += self.name_length + 1 # Score digits plus name chars and a space
        x_pos = (self.MAX_X + 1 + chars * charSpacing - charSpacing) // 2

        # Render glyphs from right to left to enable score digits to be taken from smallest to largest
        for i in range(chars):
            idx = chars - 1 - i
            if idx > self.name_length:
                # Render score digit (glyph index will equal value of digit)
                glyph_idx = score % 10
                score //= 10
            elif idx < self.name_length:
                # Render a letter from the name being edited
                glyph_idx = self.high_score_names[score_idx][idx]
                if glyph_idx < 0:
                    # Special case for -
                    glyph_idx = len(self.all_glyphs_list) - 1
            else:
                # Skip for space
                glyph_idx = -1

            if glyph_idx >= 0:
                obj = self.all_glyphs_list[glyph_idx]
                obj.x = x_pos
                obj.y = y_pos
                if idx == self.char_edit_idx:
                    obj.colour = self.display.green
                    # Wipe area of digit being edited before it is redrawn
                    self.display.fill_rect((obj.x-charSpacing//2)//self.SCALE, (obj.y-charSpacing*5//7)//self.SCALE, charSpacing//self.SCALE, charSpacing*10//(7*self.SCALE), obj.back_colour)
                else:
                    obj.colour = self.display.white
                # eraseLast won't work here as glyph is not the same value on each iteration so we can't 
                # draw over itself in the old position to erase. Instead we need to blank the area of the digit
                self._draw_glyph(obj, False, eraseLast=False)

            x_pos -= charSpacing

    def _show_highscores(self):
        """ Show table of high scores """
        self.char_edit_idx = self.name_length
        y = self.MAX_Y * 2 // 10
        ySpacing = 30 * self.bigScoreSize//0.7
        for i in range(self.num_names):
            self._show_score(i,y)
            y += ySpacing

    def _parse_high_score_entries(self, entries):
        """Validate and apply a list of {score, name} entry dicts."""
        if len(entries) != self.num_names:
            return False
        scores = []
        names = []
        for entry in entries:
            if not isinstance(entry, dict):
                return False
            score = entry.get("score")
            name = entry.get("name")
            if not isinstance(name, list) or len(name) != self.name_length or score is None:
                return False
            scores.append(int(score))
            names.append([int(char) for char in name])
        self.high_scores = scores
        self.high_score_names = names
        return True

    def load_high_scores(self, score_id, filename="highscores.json"):
        """Load a score set from a JSON file using its ID."""
        data = self.display.load_data(filename)
        if data is None:
            print("No high scores file found.")
        else:
            score_data = data.get(str(score_id))
            if score_data is not None:
                if self._parse_high_score_entries(score_data) == False and self.debug:
                    print("Failed to parse high scores data loaded from file.")

    def save_high_scores(self, score_id, filename="highscores.json"):
        """Save the current high scores to a JSON file under the given ID."""
        id_str = str(score_id)
        data = self.display.load_data(filename)
        if data is None:
            data = {}
        else:
            data = data.copy()
            data.pop(id_str, None)

        data[id_str] = [
            {"score": score, "name": name}
            for score, name in zip(self.high_scores, self.high_score_names)
        ]
        
        self.display.save_data(data, filename)
