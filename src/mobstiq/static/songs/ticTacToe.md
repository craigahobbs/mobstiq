# Song: The Middle One, Obviously
genre: Chiptune
bpm: 144
beatsPerBar: 4
stepsPerBeat: 4
model: claude-opus-5-6

Tic-Tac-Toe's song. A tiny game machine with one battery left and a great deal to say about corners.

## Voices
bass:   synthSquare 0.55
arp:    synthSquare 0.3
lead:   synthSquare 0.6

## Drums
drums:  0.6

## tune
chords:     C | F | G | C | Am | F | G | C
bass @C2:   root . . .  root . . .  fifth . . .  root . . .
arp @C4:    root third fifth octave  root third fifth octave  root third fifth octave  root third fifth octave
lead:       E5 - - .  G5 - - .  C6 - - .  G5 - . .
          | A5 - - .  F5 - - .  C5 - - -  . . . .
          | D5 - - .  G5 - - .  B5 - - .  D6 - . .
          | C6 - - -  - - - .  G5 . . .  . . . .
          | A5 - - .  E5 - - .  A5 - B5 -  C6 - . .
          | A5 - - .  F5 - - .  A5 - - -  . . . .
          | G5 - F5 -  D5 - - .  B4 - D5 -  G5 - . .
          | E5 - - -  C5 - - .  . . . .  . . . .
drums:      kick . hihat .  snare . hihat .  kick . hihat .  snare . hihat .
drums.last: kick . hihat .  snare . hihat .  snare . snare .  snare snare snare .

## row
chords:     F | C | G | Am | F | C | D7 | G
bass @C2:   root . . root  . . root .  root . . root  . . octave .
arp @C4:    root third fifth .  root third fifth .  root third fifth .  fifth third root .
lead:       C6 . . A5  . . F5 .  A5 - - -  . . . .
          | G5 . . E5  . . C5 .  E5 - - -  . . . .
          | B5 . . G5  . . D5 .  G5 - - -  . . . .
          | A5 . B5 .  C6 . B5 .  A5 - - -  . . . .
          | C6 . . A5  . . F5 .  A5 - - -  . . . .
          | G5 . . E5  . . G5 .  C6 - - -  . . . .
          | A5 . F#5 .  D5 . F#5 .  A5 . C6 .  A5 . F#5 .
          | G5 - - -  - - - .  . . . .  . . . .
drums:      kick . . kick  snare . . .  kick . . kick  snare . . hihat

## ending
chords:     C
bass:       C3 . G2 .  E2 . G2 .  C2 - - -  . . . .
lead:       C5 E5 G5 C6  . . G5 .  C6 - - -  - - - .
drums:      kick . hihat .  snare . hihat .  kick+crash . . .  . . . .

## Form
tune   medium rest arp
row    medium
tune   loud
row    soft   rest drums
tune   loud
ending loud
