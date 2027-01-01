// Licensed under the MIT License
// https://github.com/craigahobbs/mobstiq/blob/main/LICENSE


// The song functions of the application's MarkdownUp runtime - they play songs, written in Song Markdown, with picosong
//
// There's one song at a time, and it plays again when it ends. A browser may not play a sound until someone clicks the page or
// presses a key, so a song that's played before then starts when they do.


// How loud the songs are - they're played under the games' sounds and voices
const songVolume = 0.35;


// How long a song takes to fade when it's stopped, in seconds
const songFadeSeconds = 0.8;


// The audio context that the songs are played in - it's created when the first song is played
let songContext = null;


// The song that's playing, if any
let songPlaying = null;


// The last few songs' audio, by URL. Rendering a song is a lot of work for a small computer (e.g., a Raspberry Pi), and some are
// played after every game. A minute of audio is about 20 megabytes.
const songAudios = new Map();
const songAudiosMax = 3;


// Start rendering a song - picosong is loaded when it's first needed, and so are a song's instruments
async function songRender(url) {
    const [{parseSongMarkdown}, {renderAudio}, response] = await Promise.all([
        import('picosong/lib/songMarkdownParser.js'),
        import('picosong/lib/play.js'),
        fetch(url)
    ]);
    const {song, errors} = parseSongMarkdown(await response.text(), {'validate': false});
    if (song === null) {
        throw new Error(`${url}: ${errors.join('\n')}`);
    }
    return renderAudio(song);
}


// Wait until enough of a song is rendered to play it with no gaps, if the rest of it is rendered as fast. That's a second of it,
// unless the computer is too slow to render it as it plays.
function songBuffer(audio) {
    const startTime = performance.now();
    return new Promise((resolve) => {
        const onChange = () => {
            const seconds = audio.frames / audio.sampleRate;
            const speed = 1000 * seconds / (performance.now() - startTime);
            if (audio.done || audio.error !== null || seconds > Math.max(1, audio.seconds * (1.2 - speed))) {
                unlisten();
                resolve();
            }
        };
        const unlisten = audio.listen(onChange);
        onChange();
    });
}


// A song that's played over and over, until it's stopped
class Song {
    constructor(url) {
        this.url = url;
        this.isStopped = false;
        this.audio = null;
        this.gain = null;
        this.playback = null;
    }


    async play() {
        const audio = songAudios.get(this.url) ?? await songRender(this.url);
        this.audio = audio;
        if (!this.isStopped) {
            await songBuffer(audio);
        }
        if (this.isStopped) {
            audio.stop();
            return;
        }
        if (audio.error !== null) {
            throw audio.error;
        }

        if (songContext === null) {
            songContext = new AudioContext({'sampleRate': audio.sampleRate});
            for (const eventType of ['pointerup', 'click', 'keydown']) {
                window.addEventListener(eventType, () => songContext.resume());
            }
        }
        this.gain = new GainNode(songContext, {'gain': songVolume});
        this.gain.connect(songContext.destination);

        // Play it again when its last bar ends, as its last notes ring out. The end of the audio is known a few seconds before.
        const [{SongPlayback}, {synthTail}] = await Promise.all([import('picosong/lib/play.js'), import('picosong/lib/synth.js')]);
        const playAt = (when) => {
            const playback = new SongPlayback(audio, {
                'context': songContext,
                'destination': this.gain,
                when,
                'onScheduled': () => playAt(playback.endTime - synthTail)
            });
            this.playback = playback;
        };
        playAt(null);
    }


    stop() {
        this.isStopped = true;
        if (this.gain !== null) {
            this.gain.gain.setTargetAtTime(0, songContext.currentTime, songFadeSeconds / 4);
        }
        setTimeout(() => {
            this.gain?.disconnect();
            this.playback?.stop();
            if (this.audio?.done) {
                // Keep the audio, and forget the one that was played the longest ago
                songAudios.delete(this.url);
                songAudios.set(this.url, this.audio);
                if (songAudios.size > songAudiosMax) {
                    songAudios.delete(songAudios.keys().next().value);
                }
            } else {
                this.audio?.stop();
            }
        }, 1000 * songFadeSeconds);
    }
}


// Play a song, unless it's the one that's playing - the arguments are the URL of its Song Markdown
function songPlay([url]) {
    if (songPlaying?.url !== url) {
        songStop();
        songPlaying = new Song(url);
        songPlaying.play().catch((error) => console.error(error));
    }
}


// Stop the song that's playing, if any
function songStop() {
    songPlaying?.stop();
    songPlaying = null;
}


// The song functions, by name - see the MarkdownUp application's "globals" option
export const songFunctions = {songPlay, songStop};
