# Song: Doubling Down
genre: Synthwave
bpm: 100
beatsPerBar: 4
stepsPerBeat: 4
model: claude-opus-5-6

2048's song. One rabbit, two rabbits, four rabbits, and a landlord who's stopped asking. The same small phrase keeps meeting itself
and coming back twice the size.

## Voices
bass:    synthBass 0.5
pluck:   synthPluck 0.4
strings: synthStrings 0.24
lead:    synthLead 0.45

## Drums
drums:   0.55

## two
chords:     Fmaj7 | G | Am | Am
bass @A1:   root . root .  root . root .  root . root .  root . root .
pluck @A3:  root . . .  third . . .  fifth . . .  octave . . .

## four
chords:     Fmaj7 | G | Am | Am | Fmaj7 | G | Em | Am
bass @A1:   root . root .  octave . root .  root . root .  octave . root .
pluck @A3:  root . third .  fifth . octave .  root . third .  fifth . octave .
strings @C3: chord - - -  - - - -  - - - -  - - - -
lead:       A4 - - -  C5 - - -  E5 - - -  - - . .
          | D5 - - -  B4 - - -  G4 - - -  - - . .
          | A4 - - -  C5 - - -  E5 - - -  G5 - - -
          | E5 - - -  - - - -  - - . .  . . . .
          | A4 - - -  C5 - - -  F5 - - -  E5 - - .
          | D5 - - -  G5 - - -  B5 - - -  - - . .
          | G5 - - -  E5 - - -  B4 - - -  D5 - - .
          | C5 - - -  A4 - - -  - - . .  . . . .
drums:      kick . . .  snare . . .  kick . kick .  snare . . .

## eight
chords:     Dm7 | Em7 | Fmaj7 | G | Dm7 | Em7 | Fmaj7 | E7
bass @A1:   root . root .  octave . root .  root . root .  octave . root .
pluck @A3:  root third fifth octave  fifth third root third  root third fifth octave  fifth third root third
strings @C3: chord - - -  - - - -  - - - -  - - - -
lead:       F5 - E5 -  D5 - A4 -  D5 - F5 -  A5 - . .
          | G5 - F#5 -  E5 - B4 -  E5 - G5 -  B5 - . .
          | A5 - G5 -  F5 - C5 -  F5 - A5 -  C6 - . .
          | B5 - - -  G5 - - -  D5 - - -  - - . .
          | F5 - E5 -  D5 - A4 -  D5 - F5 -  A5 - . .
          | G5 - F#5 -  E5 - B4 -  E5 - G5 -  B5 - . .
          | C6 - B5 -  A5 - F5 -  A5 - G5 -  F5 - . .
          | E5 - - -  G#5 - - -  B5 - - -  - - . .
drums:      kick . hihat .  snare . hihat .  kick . hihat kick  snare . openHihat .
drums.first: kick+crash . hihat .  snare . hihat .  kick . hihat kick  snare . openHihat .
drums.last: kick . hihat .  snare . hihat .  snare . snare .  snare snare lowTom lowTom

## ending
chords:     Am
bass:       A1 - - -  - - - -  - - - -  - - . .
pluck @A3:  root . third .  fifth . octave .  root - - -  - - - -
strings @C3: chord - - -  - - - -  - - - -  - - - .
drums:      kick+crash . . .  . . . .  . . . .  . . . .

## Form
two    soft
four   medium rest strings
eight  loud
two    soft
four   medium
eight  loud
ending soft
