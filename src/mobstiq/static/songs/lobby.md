# Song: Room for One More
genre: Motown
bpm: 116
beatsPerBar: 4
stepsPerBeat: 2
model: claude-opus-5-6

The lobby's song. The door's open, someone's already in the kitchen, and there's always another chair. A bouncing bass and a
saxophone that waves people in, with a vibraphone answering from across the room.

## Voices
bass:   bass 0.65
piano:  piano 0.4
guitar: mutedGuitar 0.35
bells:  vibraphone 0.6
lead:   saxophone 0.8

## Drums
drums:  0.7

## intro
chords:     C | Am | F | G
bass @E1:   root . root fifth  . root third fifth
piano @C3:  . . chord .  . . chord .
guitar @C3: . chord . chord  . chord . chord
bells:      E5 . G5 .  C6 - - .
          | . . . .  . . . .
          | A5 . G5 .  F5 - - .
          | . . . .  D5 . B4 .
drums:      kick+tambourine hihat  snare+tambourine hihat  kick+tambourine kick  snare+tambourine hihat

## verse
chords:     C | Am | F | G | C | Am | F G | C
bass @E1:   root . root fifth  . root third fifth
piano @C3:  . . chord .  . . chord .
guitar @C3: . chord . chord  . chord . chord
lead:       E5 - D5 C5  - . G4 A4
          | C5 - - -  . . . .
          | A4 - G4 A4  - . C5 D5
          | D5 - - B4  - . . .
          | E5 - D5 C5  - . G4 A4
          | C5 - E5 -  D5 - C5 .
          | A4 - C5 -  B4 - D5 -
          | C5 - - -  - . . .
drums:      kick+tambourine hihat  snare+tambourine hihat  kick+tambourine kick  snare+tambourine hihat
drums.last: kick hihat  snare hihat  snare snare  lowTom snare

## chorus
chords:     F | G | Em | Am | F | G | C | C
bass @E1:   root - fifth root  . octave fifth third
piano @C3:  chord . chord .  . chord chord .
guitar @C3: . chord . chord  . chord . chord
bells:      . . . .  . . . .
          | . . . .  G5 . B5 .
          | . . . .  . . . .
          | . . . .  E5 . A5 .
          | . . . .  . . . .
          | . . . .  . . . .
          | . . . .  G5 . E5 .
          | C6 - G5 -  E5 - . .
lead:       A4 C5 F5 -  E5 - D5 .
          | D5 - B4 -  - . . .
          | G4 B4 E5 -  D5 - B4 .
          | C5 - - -  . . . .
          | A4 C5 F5 -  E5 - D5 .
          | B4 D5 G5 -  F5 - D5 .
          | E5 - D5 C5  - - . .
          | . . . .  . . . .
drums:      kick+tambourine hihat  snare+tambourine hihat  kick+tambourine kick  snare+tambourine openHihat
drums.first: kick+crash hihat  snare hihat  kick kick  snare hihat

## bridge
chords:     Dm | G | Em | A7 | Dm | G | C | G
bass @E1:   root - - .  fifth - root .
piano @C3:  chord - - -  chord - - .
bells:      F5 - A5 -  D6 - - .
          | B5 - G5 -  D5 - - .
          | G5 - B5 -  E5 - - .
          | C#6 - A5 -  G5 - E5 .
          | F5 - A5 -  D6 - - .
          | B5 - D6 -  G5 - - .
          | E5 - G5 -  C6 - - .
          | B5 - G5 -  D5 - B4 .
drums:      kick hihat  rim hihat  kick hihat  rim hihat
drums.last: kick hihat  snare hihat  snare snare  snare snare

## ending
chords:     C6
bass:       C2 - - -  - - - -
piano @C3:  chord+octave - - -  - - - -
bells:      E5 G5 A5 C6  - - - -
lead:       C5 - - -  - - . .
drums:      kick+crash . . .  . . . .

## Form
intro   soft   rest guitar
verse   medium rest bells
chorus  loud
verse   medium
chorus  loud
bridge  soft
chorus  loud
ending  medium
