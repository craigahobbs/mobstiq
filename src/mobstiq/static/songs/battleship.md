# Song: Nine Miles of Fog
genre: Sea Shanty
bpm: 112
beatsPerBar: 4
stepsPerBeat: 2
model: claude-opus-5-6

Battleship's song. Two crews who can't see each other sing to keep their nerve up. The accordion calls, the fiddle answers, and
everyone stamps on the deck.

## Voices
bass:    uprightBass 0.6
guitar:  acousticGuitar 0.35
box:     accordion 0.65
fiddle:  violin 0.7
crew:    choir 0.3

## Drums
stamps:  0.65

## call
chords:     Dm | C | Dm | A | Dm | C | Bb A | Dm
bass @E1:   root - . .  fifth - . .
guitar @C3: chord . . chord  chord . . chord
box:        D4 . F4 .  A4 - A4 G4
          | E4 . G4 .  C5 - - .
          | A4 . F4 .  D4 - F4 A4
          | E4 - - -  - . . .
          | D4 . F4 .  A4 - A4 B4
          | C5 . G4 .  E4 - - .
          | F4 - D4 -  E4 - C#4 -
          | D4 - - -  - . . .
stamps:     kick .  rim .  kick kick  rim .

## answer
chords:     F | C | Dm | A | Bb | F | Gm A | Dm
bass @E1:   root - . fifth  root - . .
guitar @C3: chord . chord chord  chord . chord chord
crew @C3:   chord - - -  - - - .
fiddle:     A4 - C5 -  F5 - E5 D5
          | E5 - C5 -  G4 - - .
          | F5 - D5 -  A4 - D5 F5
          | E5 - - -  C#5 - - .
          | D5 - F5 -  Bb5 - A5 G5
          | A5 - F5 -  C5 - - .
          | Bb4 - D5 -  C#5 - E5 -
          | D5 - - -  - . . .
box:        . . . .  . . . .
          | . . . .  . E4 G4 C5
          | . . . .  . . . .
          | . . . .  . A4 G4 E4
          | . . . .  . . . .
          | . . . .  . C4 F4 A4
          | . . . .  . . . .
          | . . D4 F4  A4 - D4 .
stamps:     kick tambourine  rim tambourine  kick kick  rim tambourine
stamps.last: kick .  rim .  kick kick  kick lowTom

## fog
chords:     Dm | Bb | C | Dm
bass @E1:   root - - -  - - - .
crew @C3:   chord - - -  - - - -
fiddle:     A4 - - -  - - F4 -
          | D4 - - -  - - . .
          | E4 - - -  - - G4 -
          | F4 - - -  D4 - . .
stamps:     lowTom . . .  . . . .

## ending
chords:     Dm
bass:       D2 - - -  - - - -
guitar @C3: chord+octave - - -  - - - -
box:        D4+A4 - - -  - - . .
fiddle:     D5 - - -  - - . .
stamps:     kick+crash . . .  . . . .

## Form
call   soft   rest guitar
answer medium rest crew
call   medium
answer loud
fog    soft
call   medium
answer loud
ending medium
