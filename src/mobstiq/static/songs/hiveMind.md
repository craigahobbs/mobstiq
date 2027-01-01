# Song: Everyone Picked Blue
genre: Synth-Pop
bpm: 112
beatsPerBar: 4
stepsPerBeat: 4
model: claude-opus-5-6

Hive Mind's song. Nobody planned it, and all nine of them wore the same sweater. A synthesizer buzzes from flower to flower until it
finds the one that everybody likes.

## Voices
bass:   synthBass 0.5
pluck:  synthPluck 0.4
pad:    synthPad 0.25
lead:   synthSine 0.6

## Drums
drums:  0.55

## buzz
chords:     Am | F | C | G
pluck @A3:  root . fifth .  octave . fifth .  third . fifth .  octave . fifth .
pad @C3:    chord - - -  - - - -  - - - -  - - - -
drums:      kick . . .  kick . . .  kick . . .  kick . hihat .

## verse
chords:     Am | F | C | G | Am | F | G | G
bass @A1:   root . . root  . . root .  root . . root  . octave . .
pluck @A3:  root . fifth .  octave . fifth .  third . fifth .  octave . fifth .
lead:       E5 - - -  D5 - C5 -  A4 - - -  - - . .
          | . . . .  A4 - C5 -  D5 - C5 -  A4 - . .
          | G4 - - -  C5 - - -  E5 - D5 -  C5 - . .
          | D5 - - -  - - - -  - - . .  . . . .
          | E5 - - -  D5 - C5 -  A4 - - -  C5 - . .
          | F5 - - -  E5 - C5 -  A4 - - -  - - . .
          | B4 - - -  D5 - - -  G5 - F5 -  D5 - . .
          | B4 - - -  - - - -  - - . .  . . . .
drums:      kick . hihat .  snare . hihat .  kick . hihat kick  snare . hihat .

## hive
chords:     F | G | Am | C | F | G | C | C
bass @A1:   root . root .  octave . root .  root . root .  octave . fifth .
pluck @C4:  . . chord .  . chord . .  . . chord .  . chord . .
pad @C3:    chord - - -  - - - -  - - - -  - - - -
lead:       A5 - - A5  - - G5 -  F5 - E5 -  C5 - . .
          | B4 - - D5  - - G5 -  - - - -  . . . .
          | A5 - - A5  - - G5 -  E5 - D5 -  C5 - . .
          | G5 - - -  E5 - - -  - - . .  . . . .
          | A5 - - A5  - - G5 -  F5 - E5 -  C5 - . .
          | D5 - - G5  - - B5 -  - - - -  . . . .
          | C6 - - -  G5 - - -  E5 - - -  - - . .
          | . . . .  . . . .  . . . .  . . . .
drums:      kick . hihat .  kick+clap . openHihat .  kick . hihat .  kick+clap . openHihat .
drums.first: kick+crash . hihat .  kick+clap . openHihat .  kick . hihat .  kick+clap . openHihat .
drums.last: kick . hihat .  kick+clap . . .  clap . clap .  clap clap clap clap

## ending
chords:     Am
bass:       A1 - - -  - - - -  - - . .  . . . .
pluck @A3:  root . fifth .  octave . fifth .  root - - -  - - - -
pad @C3:    chord - - -  - - - -  - - - -  - - - .
drums:      kick+crash . . .  . . . .  . . . .  . . . .

## Form
buzz   soft
verse  medium
hive   loud
buzz   soft
verse  medium
hive   loud
ending soft
