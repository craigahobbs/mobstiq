# Song: Mind the Red Light
genre: Surf Rock
bpm: 168
beatsPerBar: 4
stepsPerBeat: 2
model: claude-opus-5-6

Derby's song. Twelve lawn chairs with wheels, one hill, and a crossing guard who means it. A twanging guitar runs flat out, and the
drums tumble after it.

## Voices
bass:   bass 0.6
rhythm: electricGuitar 0.3
lead:   electricGuitar 0.85
organ:  organ 0.2

## Drums
drums:  0.7

## grid
chords:     Em | Em | Em | B7
bass @E1:   root root root root  root root root root
lead:       E3 E3 E3 E3  G3 G3 G3 G3
          | A3 A3 A3 A3  B3 B3 B3 B3
          | E3 E3 E3 E3  G3 G3 G3 G3
          | F#3 F#3 A3 A3  B3 B3 D#4 D#4
drums:      kick . snare snare  kick kick snare .
drums.last: snare snare snare snare  highTom highTom lowTom lowTom

## run
chords:     Em | D | C | B7 | Em | D | C B7 | Em
bass @E1:   root . root root  fifth . root root
rhythm @E3: . chord . chord  . chord . chord
lead:       E4 - G4 -  B4 - - A4
          | F#4 - A4 -  D5 - - .
          | E4 - G4 -  C5 - - B4
          | A4 G4 F#4 A4  B4 - - .
          | E4 - G4 -  B4 - - A4
          | F#4 - A4 -  D5 - F#5 .
          | E5 D5 C5 G4  F#4 A4 D#5 F#5
          | E5 - - -  - . . .
drums:      kick hihat snare hihat  kick kick snare hihat
drums.first: kick+crash hihat snare hihat  kick kick snare hihat

## hill
chords:     Am | Am | Em | Em | Am | F | B7 | B7
bass @E1:   root . root root  fifth . root root
rhythm @E3: chord - . chord  - . chord .
organ @E4:  chord - - -  - - - .
lead:       A4 - - C5  E5 - - C5
          | A4 - G4 -  E4 - . .
          | B4 - - G4  E4 - - G4
          | B4 - - -  - . . .
          | A4 - - C5  E5 - - G5
          | F5 - E5 -  C5 - A4 .
          | B4 B4 D#5 D#5  F#5 F#5 A5 A5
          | B5 - - -  - . . .
drums:      kick ride snare ride  kick kick snare ride
drums.last: snare snare highTom highTom  midTom midTom lowTom lowTom

## ending
chords:     Em
bass:       E1 - - -  - - - -
rhythm:     E2+B2+E3+G3+B3+E4 - - -  - - - -
lead:       E4 - - -  - - - -
organ @E4:  chord - - -  - - . .
drums:      kick+crash . . .  . . . .

## Form
grid   medium rest rhythm
run    medium
run    loud
hill   loud
grid   soft
run    loud
hill   loud
run    loud
ending loud
