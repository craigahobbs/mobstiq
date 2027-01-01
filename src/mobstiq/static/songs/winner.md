# Song: Paper Crowns
genre: Ska
bpm: 152
beatsPerBar: 4
stepsPerBeat: 2
model: claude-opus-5-6

The winner's song. A fanfare that trips over its own feet, and then the horns parade around the sofa with paper crowns on.

## Voices
bass:   bass 0.6
guitar: mutedGuitar 0.4
horns:  brass 0.35
lead:   trumpet 0.75
sax:    saxophone 0.7

## Drums
drums:  0.7

## fanfare
chords:     F | Bb C
bass:       F2 . . .  F2 F2 F2 .
          | Bb1 - . .  C2 - . .
horns @C3:  chord . . .  chord chord chord .
          | chord - - .  chord - - .
lead:       F4 . . .  A4 A4 C5 .
          | D5 - - .  E5 - - .
drums:      kick+crash . . .  snare snare snare .
          | kick . . .  snare snare lowTom lowTom

## tune
chords:     F | Dm | Bb | C | F | Dm | Bb C | F
bass @E1:   root . third .  fifth . third .
guitar @C3: . chord . chord  . chord . chord
lead:       F5 . C5 A4  C5 - F5 .
          | E5 D5 . A4  - - . .
          | D5 . Bb4 D5  F5 - D5 .
          | E5 - C5 -  . . . .
          | F5 . C5 A4  C5 - F5 .
          | A5 G5 F5 D5  - . . .
          | D5 - F5 .  E5 - G5 .
          | F5 - - -  . . . .
drums:      kick hihat  snare+hihat hihat  kick hihat  snare+hihat hihat
drums.first: kick+crash hihat  snare hihat  kick hihat  snare hihat
drums.last: kick hihat  snare hihat  snare snare  snare lowTom

## parade
chords:     Bb | F | C | F | Bb | F | G | C
bass @E1:   root . third .  fifth . sixth .
guitar @C3: . chord . chord  . chord . chord
horns @C3:  . . . .  . chord chord .
sax:        D5 - F5 D5  Bb4 - . .
          | C5 - A4 C5  F4 - . .
          | E4 G4 C5 E5  - D5 C5 .
          | A4 - - -  . . . .
          | D5 - F5 D5  Bb4 - . .
          | C5 - F5 -  A5 - F5 .
          | G5 - F5 D5  B4 - D5 .
          | C5 - - -  . . . .
drums:      kick hihat  snare+hihat hihat  kick kick  snare+hihat openHihat
drums.last: snare . snare .  snare snare snare snare

## ending
chords:     F
bass:       F1 - - -  - - - -
guitar @C3: chord - - -  - - - -
horns @C3:  chord+octave - - -  - - . .
lead:       F5 - - -  - - . .
sax:        A4 - - -  - - . .
drums:      kick+crash . . .  . . . .

## Form
fanfare loud
tune    medium
parade  medium
tune    loud
ending  loud
