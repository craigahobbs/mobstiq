# Song: Banners Over the Ridge
genre: March
bpm: 100
beatsPerBar: 4
stepsPerBeat: 2
model: claude-opus-5-6

Conquest's song. An army of eleven tries to sound like an army of a thousand. The horn sees the ridge, the strings climb it, and the
drum is sure that everyone's right behind.

## Voices
low:     cello 0.55
strings: strings 0.3
horn:    frenchHorn 0.8
brass:   brass 0.28
timpani: timpani 0.6

## Drums
snare:   0.45

## muster
chords:     Cm | Cm | Ab | G
low @C2:    root . root root  fifth . fifth .
timpani @C2: root - . .  fifth - root .
snare:      snare . snare snare  snare . snare .
snare.last: snare . snare snare  snare snare snare snare

## march
chords:     Cm | Ab | Bb | Cm | Fm | Cm | Ab | G
low @C2:    root . root root  fifth . fifth .
timpani @C2: root - . .  fifth - . .
strings @C3: . . chord .  . . chord .
horn:       C4 - - Eb4  G4 - - .
          | Ab4 - G4 -  Eb4 - - .
          | D4 - - F4  Bb4 - - .
          | G4 - - -  - . . .
          | Ab4 - - F4  C4 - F4 Ab4
          | G4 - - Eb4  C4 - - .
          | C5 - Ab4 -  Eb4 - F4 -
          | D4 - - -  - . . .
snare:      snare . snare snare  snare . snare .

## ridge
chords:     Eb | Bb | Cm | Ab | Eb | Bb | Ab Bb | C
low @C2:    root - . root  fifth - fifth .
timpani @C2: root . . .  root . fifth .
strings:    G4+Bb4+Eb5 - - -  - - - -
          | F4+Bb4+D5 - - -  - - - -
          | G4+C5+Eb5 - - -  - - - -
          | Ab4+C5+Eb5 - - -  - - - -
          | G4+Bb4+Eb5 - - -  - - - -
          | F4+Bb4+F5 - - -  - - - -
          | Ab4+C5+Eb5 - - -  F4+Bb4+D5 - - -
          | G4+C5+E5 - - -  - - - .
brass @E3:  . . . .  chord . chord chord
brass.last: G3+C4+E4 - - -  - - . .
horn:       Bb3 - Eb4 -  G4 - - F4
          | D4 - F4 -  Bb4 - - .
          | Eb4 - G4 -  C5 - - Bb4
          | Ab4 - - -  - . . .
          | Bb3 - Eb4 -  G4 - - Bb4
          | F4 - Bb4 -  D5 - - .
          | C5 - Ab4 -  D5 - Bb4 -
          | C5 - - -  - - . .
snare:      snare . snare snare  snare . snare snare
snare.first: snare+crash . snare snare  snare . snare snare

## ending
chords:     Cm
low:        C2 - - -  - - . .
timpani:    C2 C2 C2 C2  C2 - . .
strings:    C4+Eb4+G4 - - -  - - . .
brass:      C3+G3+C4+Eb4 - - -  - - . .
horn:       C4 - - -  - - . .
snare:      snare snare snare snare  snare+crash . . .

## Form
muster soft   rest strings
march  medium rest strings
march  medium
ridge  loud
muster soft
march  medium
ridge  loud
ending loud
