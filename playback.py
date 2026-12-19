"""Newest-N history loop, with newly received messages taking priority at boundaries."""
from collections import deque
from dataclasses import dataclass
import json
import math
from pathlib import Path

OFF = (False,) * 9

class Font:
    def __init__(self, patterns):
        self.patterns = patterns

    @classmethod
    def load(cls, path):
        import yaml
        data = yaml.safe_load(Path(path).read_text(encoding='utf-8'))
        if 'aliases' in data:
            raise ValueError('Define each character directly under glyphs; aliases are not supported')
        patterns = {' ': OFF}
        for ch, glyph in data['glyphs'].items():
            if not isinstance(ch, str) or len(ch) != 1 or glyph['width'] not in (1, 2, 3):
                raise ValueError('Invalid font glyph')
            mask = [False] * 9
            offset = 1 if glyph['width'] == 1 else 0
            for x, y in glyph['points']:
                if type(x) is not int or type(y) is not int or not (0 <= x < glyph['width'] and 0 <= y < 3):
                    raise ValueError('Invalid font point')
                if mask[y * 3 + x + offset]:
                    raise ValueError('Duplicate font point')
                mask[y * 3 + x + offset] = True
            if sum(mask) != glyph['drone_count'] or sum(mask) > 7:
                raise ValueError('Invalid drone count')
            patterns[ch] = tuple(mask)
        return cls(patterns)

    def normalize(self, text):
        if not isinstance(text, str):
            raise ValueError('Message must be text')
        # No aliases, case conversion, or replacement glyph. Whitespace is a word gap.
        return ''.join(' ' if c.isspace() else c for c in text if c.isspace() or c in self.patterns)

@dataclass(frozen=True)
class Message:
    id: int
    text: str
    color: str = "cyan"
    user: str = ""
    source_id: int = 0

class Playback:
    def __init__(self, font, recent_count=3, cpm=120, word_gap_ms=500, message_gap_ms=0, character_gap_ms=100):
        if type(recent_count) is not int or not 1 <= recent_count <= 100:
            raise ValueError('recent_count must be an integer in 1..100')
        if not all(isinstance(v, (float, int)) and not isinstance(v, bool) and math.isfinite(v) for v in (cpm, word_gap_ms, message_gap_ms)) or not 1 <= cpm <= 120 or not 0 <= word_gap_ms <= 1000 or not 0 <= message_gap_ms <= 1000:
            raise ValueError('Timing out of range')
        if type(character_gap_ms) not in (int,float) or not math.isfinite(character_gap_ms) or not 0 <= character_gap_ms <= 250:
            raise ValueError('character_gap_ms must be 0..250')
        self.character_gap_seconds = character_gap_ms / 1000
        self.font = font
        self.history = deque(maxlen=recent_count)
        self.pending = deque()
        self.character_seconds = 60 / cpm
        self.word_seconds = word_gap_ms / 1000
        self.message_seconds = message_gap_ms / 1000
        self.current = None
        self.index = 0
        self.remaining = 0.
        self.stage = 'idle'
        self.started = False
        self.paused = False
        self.next_id = 1
        self.last_id = 0
        self.events = deque()

    def enqueue(self, text, color="cyan", user="", source_id=0):
        from inbox import COLORS
        if color not in COLORS and color != "cyan":raise ValueError("Unknown color")
        if not isinstance(text, str) or len(text) > 4096:
            raise ValueError('Message must be text of at most 4096 characters')
        normalized = self.font.normalize(text)
        if not normalized.strip():
            raise ValueError('Message has no supported visible characters; ignored')
        if self.started and len(self.pending) >= 100:
            raise ValueError('New-message queue full; retry later')
        m = Message(self.next_id, normalized, color, user, source_id)
        self.next_id += 1
        self.history.append(m)
        if self.started:
            self.pending.append(m)
            if self.current is None:
                self._next()
        return m.id

    def start(self):
        self.started = True
        if self.current is None:
            self._next()

    def _next(self):
        if self.pending:
            self.current = self.pending.popleft()
        elif self.history:
            self.current = next((m for m in self.history if m.id > self.last_id), self.history[0])
        else:
            self.current = None
            self.stage = 'idle'
            return
        self.last_id = self.current.id
        self.index = 0
        self.events.append({'event': 'MESSAGE START', 'id': self.current.id, 'text': self.current.text, 'color':self.current.color, 'user':self.current.user, 'source_id':self.current.source_id})
        self._character()

    def _character(self):
        self.stage = 'character'
        self.remaining = self.word_seconds if self.current.text[self.index] == ' ' else self.character_seconds - self.character_gap_seconds

    @property
    def pattern(self):
        return self.font.patterns[self.current.text[self.index]] if self.started and self.current and self.stage == 'character' else OFF

    def stop(self):
        self.started = False
        self.current = None
        self.stage = 'idle'
        self.pending.clear()
        self.last_id = 0

    def advance(self, dt):
        if not math.isfinite(dt) or dt < 0:
            raise ValueError('Invalid playback timestep')
        if not self.started or self.paused:
            return
        while self.current:
            if dt + 1e-12 < self.remaining:
                self.remaining -= dt
                return
            dt = max(0, dt - self.remaining)
            if self.stage == 'character' and self.current.text[self.index] != ' ' and self.character_gap_seconds > 0:
                self.stage = 'character_gap'
                self.remaining = self.character_gap_seconds
            elif self.stage in ('character','character_gap'):
                self.index += 1
                if self.index < len(self.current.text):
                    self._character()
                else:
                    self.stage = 'gap'
                    self.remaining = self.message_seconds
            else:
                self._next()
            if dt == 0 and self.remaining > 0:
                return

    def drain_events(self):
        events = list(self.events)
        self.events.clear()
        return events

def from_config(font, path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    p = Playback(font, recent_count=data.get('recent_count', 3), **data.get('timing', {}))
    for text in data.get('messages', []):
        if not isinstance(text, str):
            raise ValueError('messages must contain strings, without repeat objects')
        if not font.normalize(text).strip():
            continue  # No displayable characters: no glyph and no playback time.
        p.enqueue(text)
    return p
