# Song: Tip of My Tongue
genre: Funk
bpm: 104
beatsPerBar: 4
stepsPerBeat: 4
model: claude-opus-5-6

Trivia's song. It starts with an M. Or it rhymes with one. A slap bass struts around the studio audience, a guitar fidgets, and the
horns hit the buzzer.

## Voices
bass:   slapBass 0.65
scratch: mutedGuitar 0.4
horns:  brass 0.32
organ:  organ 0.18
sax:    saxophone 0.7

## Drums
drums:  0.6

## vamp
chords:     Em7 | Em7 | A7 | A7
bass:       E1 . . E2  . . D2 .  E1 . G1 .  . A1 B1 .
          | E1 . . E2  . . D2 .  B1 . . D2  . . D#2 .
          | A1 . . A2  . . G2 .  A1 . C2 .  . C#2 E2 .
          | A1 . . A2  . . G2 .  E2 . D2 .  B1 . G1 .
scratch @E3:   . . chord .  . chord . .  . chord . chord  . . chord .
drums:      kick . hihat .  snare . hihat kick  . kick hihat .  snare . hihat hihat

## question
chords:     Em7 | Em7 | A7 | A7 | Em7 | Em7 | C7 | B7
bass:       E1 . . E2  . . D2 .  E1 . G1 .  . A1 B1 .
          | E1 . . E2  . . D2 .  B1 . . D2  . . D#2 .
          | A1 . . A2  . . G2 .  A1 . C2 .  . C#2 E2 .
          | A1 . . A2  . . G2 .  E2 . D2 .  B1 . G1 .
          | E1 . . E2  . . D2 .  E1 . G1 .  . A1 B1 .
          | E1 . . E2  . . D2 .  B1 . . D2  . . D#2 .
          | C2 . . C3  . . Bb2 .  C2 . E2 .  . G2 . .
          | B1 . . B2  . . A2 .  B1 . D#2 .  F#2 . D#2 .
scratch @E3:   . . chord .  . chord . .  . chord . chord  . . chord .
sax:        B4 - . D5  - . E5 -  - - . .  . . . .
          | . . . .  G5 . E5 .  D5 . B4 -  - - . .
          | C#5 - . E5  - . G5 -  - - . .  . . . .
          | . . . .  E5 . C#5 .  A4 - - -  - - . .
          | B4 - . D5  - . E5 -  - - . .  . . . .
          | . . . .  B5 . A5 .  G5 . E5 -  - - . .
          | G5 - E5 -  C5 - Bb4 -  C5 - . .  E5 - . .
          | F#5 - - -  D#5 - - -  - - . .  . . . .
drums:      kick . hihat .  snare . hihat kick  . kick hihat .  snare . hihat hihat

## buzzer
chords:     Am7 | D7 | Gmaj7 | Cmaj7 | Am7 | B7 | Em7 | Em7
bass @E1:   root . . root  . . octave .  root . fifth .  . root octave .
scratch @E3:   . . chord .  . . chord .  . . chord .  . . chord .
organ @E3:  chord - - -  - - - -  - - - -  - - - .
horns @E3:  chord . . chord  . . . .  . . . .  chord . chord .
sax:        . . . .  C5 - E5 -  G5 - - -  E5 - . .
          | . . . .  F#5 - D5 -  A4 - - -  - - . .
          | . . . .  B4 - D5 -  F#5 - - -  D5 - . .
          | . . . .  E5 - G5 -  B5 - - -  - - . .
          | . . . .  A5 - G5 -  E5 - - -  C5 - . .
          | . . . .  D#5 - F#5 -  A5 - - -  F#5 - . .
          | G5 - - -  E5 - - -  - - . .  . . . .
          | . . . .  . . . .  . . . .  . . . .
drums:      kick . hihat .  snare . hihat .  kick kick hihat .  snare . openHihat .
drums.first: kick+crash . hihat .  snare . hihat .  kick kick hihat .  snare . openHihat .
drums.last: kick . hihat .  snare . hihat .  snare . snare snare  highTom . lowTom .

## ending
chords:     Em7
bass:       E1 . . E2  . . D2 .  E1 - - -  . . . .
scratch @E3:   . . chord .  . chord . .  chord . . .  . . . .
horns @E3:  . . . .  . . chord .  chord - - -  - - . .
sax:        . . . .  . . D5 .  E5 - - -  - - . .
drums:      kick . hihat .  snare . snare .  kick+crash . . .  . . . .

## Form
vamp     medium rest scratch
question medium
buzzer   loud
vamp     soft
question medium
buzzer   loud
ending   loud
