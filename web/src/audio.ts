// Gem Garden's sound: an ambient lo-fi loop and the sound effects, all
// synthesized with the Web Audio API (no sound files). The engine, bots and
// replays never make sound; only this web client does.
//
// Music: one of six calm original tracks, picked at random when the game
// starts; the jukebox steps through them in order. Each is arranged in
// sections (main, contrast, a drum-less breakdown) and runs 3.5 to 5
// minutes before repeating. Vinyl crackle underneath, at 20%. It never
// changes with the game state; it's there to relax, not to add stress.
// Effects: swap, match (rising with each cascade), power-ups, combos (a
// shimmering swell into a big impact, longer for bigger combos), hammer, win
// and lose. Music and effects each have an on/off switch, remembered.

type Settings = { music: boolean; sfx: boolean };
const KEY = "gem-garden.audio";

function loadSettings(): Settings {
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) return { music: true, sfx: true, ...JSON.parse(raw) };
  } catch {
    // Storage unavailable: defaults for this visit.
  }
  return { music: true, sfx: true };
}

export const settings: Settings = loadSettings();

function saveSettings(): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(settings));
  } catch {
    // ignore
  }
}

const MUSIC_VOLUME = 0.2;
const SFX_VOLUME = 0.55;

let ctx: AudioContext | null = null;
let musicBus: GainNode;
let musicOut: GainNode;
let echo: DelayNode;
let sfxBus: GainNode;
// Music and effects each get their own reverb (and the music an echo), whose
// returns feed back into their own bus, so each on/off switch silences
// everything it should.
let musicVerb: GainNode;
let sfxVerb: GainNode;
let echoSend: GainNode;
let noiseBuf: AudioBuffer;

const mtof = (m: number) => 440 * Math.pow(2, (m - 69) / 12);

/** Browsers only allow audio after a click or tap, so the game calls this
 * from the first one. Safe to call again. */
export function unlock(): void {
  if (ctx) {
    if (ctx.state === "suspended") void ctx.resume();
    return;
  }
  const AC = window.AudioContext ?? (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
  if (!AC) return;
  ctx = new AC();

  const comp = ctx.createDynamicsCompressor();
  comp.threshold.value = -14;
  comp.ratio.value = 4;
  comp.connect(ctx.destination);

  // Music runs through a gentle low-pass for the lo-fi warmth.
  const warm = ctx.createBiquadFilter();
  warm.type = "lowpass";
  warm.frequency.value = 5200;
  // Instruments play into musicBus (the song's own level, and the fade
  // when the jukebox changes songs); musicOut is the on/off and volume.
  musicOut = ctx.createGain();
  musicOut.gain.value = settings.music ? MUSIC_VOLUME : 0;
  musicOut.connect(warm).connect(comp);
  musicBus = ctx.createGain();
  musicBus.gain.value = track.level;
  musicBus.connect(musicOut);

  sfxBus = ctx.createGain();
  sfxBus.gain.value = settings.sfx ? SFX_VOLUME : 0;
  sfxBus.connect(comp);

  const verbInto = (bus: GainNode, level: number): GainNode => {
    const send = ctx!.createGain();
    const conv = ctx!.createConvolver();
    conv.buffer = impulse(2.8);
    const ret = ctx!.createGain();
    ret.gain.value = level;
    send.connect(conv).connect(ret).connect(bus);
    return send;
  };
  musicVerb = verbInto(musicBus, 0.55);
  sfxVerb = verbInto(sfxBus, 0.5);

  // A dotted-eighth echo for the music's arpeggio.
  echo = ctx.createDelay(2);
  echo.delayTime.value = (60 / track.bpm) * 0.75;
  const fb = ctx.createGain();
  fb.gain.value = 0.38;
  const echoTone = ctx.createBiquadFilter();
  echoTone.type = "lowpass";
  echoTone.frequency.value = 2200;
  echo.connect(echoTone).connect(fb).connect(echo);
  echoSend = ctx.createGain();
  echoSend.connect(echo);
  echoTone.connect(musicBus);
  echoTone.connect(musicVerb);

  noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
  const d = noiseBuf.getChannelData(0);
  for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;

  startMusic();
}

// Pause the music while the tab is hidden (phones especially).
document.addEventListener("visibilitychange", () => {
  if (!ctx) return;
  if (document.hidden) void ctx.suspend();
  else {
    void ctx.resume();
    nextBeat = Math.max(nextBeat, ctx.currentTime + 0.1);
  }
});

function impulse(seconds: number): AudioBuffer {
  const c = ctx!;
  const len = Math.floor(c.sampleRate * seconds);
  const buf = c.createBuffer(2, len, c.sampleRate);
  for (let ch = 0; ch < 2; ch++) {
    const d = buf.getChannelData(ch);
    for (let i = 0; i < len; i++) d[i] = (Math.random() * 2 - 1) * Math.pow(1 - i / len, 3.2);
  }
  return buf;
}

export function setMusic(on: boolean): void {
  settings.music = on;
  saveSettings();
  if (ctx) musicOut.gain.setTargetAtTime(on ? MUSIC_VOLUME : 0, ctx.currentTime, 0.4);
}

export function setSfx(on: boolean): void {
  settings.sfx = on;
  saveSettings();
  if (ctx) sfxBus.gain.setTargetAtTime(on ? SFX_VOLUME : 0, ctx.currentTime, 0.05);
}

// ------------------------------------------------------------ building blocks

interface Voice {
  type?: OscillatorType;
  freq: number;
  to?: number; // glide target frequency
  start?: number; // seconds from now
  attack?: number;
  decay: number; // seconds to fade
  gain: number;
  bus?: AudioNode;
  reverb?: number;
  echo?: number;
  detune?: number;
}

function tone(v: Voice): void {
  if (!ctx) return;
  const t0 = ctx.currentTime + (v.start ?? 0);
  const o = ctx.createOscillator();
  o.type = v.type ?? "sine";
  o.frequency.setValueAtTime(v.freq, t0);
  if (v.to) o.frequency.exponentialRampToValueAtTime(v.to, t0 + v.decay);
  if (v.detune) o.detune.value = v.detune;
  const g = ctx.createGain();
  const a = v.attack ?? 0.005;
  g.gain.setValueAtTime(0.0001, t0);
  g.gain.exponentialRampToValueAtTime(v.gain, t0 + a);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + a + v.decay);
  o.connect(g);
  route(g, v.bus ?? sfxBus, v.reverb, v.echo);
  o.start(t0);
  o.stop(t0 + a + v.decay + 0.05);
}

function noise(opts: {
  start?: number;
  decay: number;
  gain: number;
  filter: BiquadFilterType;
  freq: number;
  to?: number;
  q?: number;
  attack?: number;
  bus?: AudioNode;
  reverb?: number;
}): void {
  if (!ctx) return;
  const t0 = ctx.currentTime + (opts.start ?? 0);
  const src = ctx.createBufferSource();
  src.buffer = noiseBuf;
  src.loop = true;
  const f = ctx.createBiquadFilter();
  f.type = opts.filter;
  f.frequency.setValueAtTime(opts.freq, t0);
  if (opts.to) f.frequency.exponentialRampToValueAtTime(opts.to, t0 + opts.decay);
  f.Q.value = opts.q ?? 1;
  const g = ctx.createGain();
  const a = opts.attack ?? 0.005;
  g.gain.setValueAtTime(0.0001, t0);
  g.gain.exponentialRampToValueAtTime(opts.gain, t0 + a);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + a + opts.decay);
  src.connect(f).connect(g);
  route(g, opts.bus ?? sfxBus, opts.reverb, 0);
  src.start(t0, Math.random());
  src.stop(t0 + a + opts.decay + 0.05);
}

function route(node: AudioNode, bus: AudioNode, rev = 0, ech = 0): void {
  node.connect(bus);
  const music = bus === musicBus || bus === pad;
  if (rev > 0) {
    const s = ctx!.createGain();
    s.gain.value = rev;
    node.connect(s).connect(music ? musicVerb : sfxVerb);
  }
  if (ech > 0 && music) {
    const s = ctx!.createGain();
    s.gain.value = ech;
    node.connect(s).connect(echoSend);
  }
}

// ------------------------------------------------------------ music

// Six original tracks, one picked at random each time the game starts.
// All are in D major (or its relative, B minor), so the effects, which use
// D major pentatonic, always sound in key with whichever is playing.
//
// Each track is arranged in sections of 8 chords (two bars each, 16 bars),
// played in the order of its `form`: "A" and "B" are its two chord
// progressions; "~" after one makes it a breakdown (no drums), "+" a lift
// (an extra bell line on top). A form of five sections runs about 3.5 to 5
// minutes before it repeats.
interface Track {
  name: string;
  bpm: number;
  /** Evens out loudness between songs (measured from recordings). */
  level: number;
  sections: Record<string, number[][]>;
  form: string[];
  beat: (i: number, at: number, chord: number[], bar: number, beat: number) => void;
}

/** 0 in a breakdown (no drums), 1 normally, 2 in a lift. */
let energy = 1;

// The melody's notes: D major pentatonic, high and bell-like.
const MELODY = [74, 76, 78, 81, 83, 86, 88, 90];

const TRACKS: Track[] = [
  {
    // A calm, hopeful winter loop: electric piano, soft pad, rising bells,
    // brushed drums.
    name: "First Frost",
    bpm: 74,
    level: 1,
    form: ["A", "B", "A~", "B+", "A"],
    sections: { B: [
      [40, 55, 59, 62, 66, 69], // Em9
      [45, 55, 59, 61, 66, 69], // A13
      [42, 54, 57, 61, 64, 69], // F#m7
      [47, 54, 57, 61, 62, 66], // Bm9
      [43, 54, 59, 62, 66, 69], // Gmaj7
      [42, 54, 57, 61, 64, 66], // F#m7
      [40, 55, 59, 62, 64, 66], // Em7
      [45, 52, 55, 57, 59, 64], // Asus
    ], A: [
      [50, 57, 61, 64, 66, 69], // Dmaj9
      [43, 50, 54, 57, 59, 62], // Gmaj9
      [47, 54, 57, 61, 62, 66], // Bm9
      [45, 52, 55, 57, 59, 64], // Asus
      [43, 50, 54, 57, 59, 62], // Gmaj9
      [45, 52, 54, 57, 61, 64], // A6
      [50, 57, 61, 64, 66, 69], // Dmaj9
      [38, 55, 59, 62, 64, 66], // Gmaj9 over D
    ] },
    beat: firstFrost,
  },
  {
    // The rhythmic one: a swung lo-fi groove with a syncopated kick, soft
    // claps on 2 and 4, sixteenth hats, a bass that locks with the kick,
    // and an off-beat thumb piano. Like sun on a greenhouse window.
    name: "Greenhouse Morning",
    bpm: 88,
    level: 1.5,
    form: ["A", "A", "B", "A~", "B+"],
    sections: { B: [
      [43, 50, 55, 59, 62, 67], // G
      [45, 52, 57, 61, 64, 69], // A
      [42, 54, 57, 61, 66, 69], // F#m
      [47, 54, 59, 62, 66, 71], // Bm
      [43, 50, 55, 59, 62, 66], // Gmaj7
      [45, 52, 57, 61, 64, 67], // A7
      [42, 50, 57, 62, 66, 69], // D over F#
      [43, 50, 55, 57, 62, 67], // Gadd9
    ], A: [
      [50, 57, 62, 66, 69, 74], // D
      [49, 57, 61, 64, 69, 73], // A over C#
      [47, 54, 57, 62, 66, 69], // Bm7
      [43, 50, 55, 59, 62, 66], // Gmaj7
      [40, 52, 55, 59, 62, 64], // Em7
      [45, 52, 57, 61, 64, 69], // A
      [43, 50, 55, 57, 62, 67], // Gadd9
      [45, 52, 57, 59, 62, 64], // Asus
    ] },
    beat: greenhouse,
  },
  {
    // Slow and dreamy, centered on B minor: long glassy pads, a sparse
    // celesta, drops of rain, and only a soft heartbeat for a drum.
    name: "Moonlit Pond",
    bpm: 62,
    level: 1.65,
    form: ["A", "B", "A", "B~", "A"],
    sections: { B: [
      [43, 50, 54, 59, 62, 66], // Gmaj7
      [42, 54, 57, 61, 64, 69], // F#m7
      [40, 52, 55, 59, 62, 66], // Em9
      [47, 54, 57, 61, 62, 66], // Bm9
      [43, 50, 54, 57, 62, 66], // Gmaj7
      [45, 52, 54, 57, 61, 64], // A6
      [47, 54, 57, 61, 62, 66], // Bm9
      [47, 54, 59, 62, 66, 69], // Bm(add9)
    ], A: [
      [47, 54, 57, 61, 62, 66], // Bm9
      [43, 50, 54, 59, 62, 66], // Gmaj7
      [50, 57, 61, 64, 66, 69], // Dmaj9
      [45, 52, 57, 59, 61, 64], // Aadd9
      [40, 52, 55, 59, 62, 66], // Em9
      [43, 50, 54, 57, 62, 66], // Gmaj7
      [47, 54, 57, 61, 62, 66], // Bm9
      [45, 52, 54, 57, 59, 64], // A6sus
    ] },
    beat: moonlitPond,
  },
  {
    // Jazzy and warm: swung electric-piano comping on the off-beats, a
    // walking bass, brushes and a ride cymbal, and the odd vibraphone lick.
    name: "Seed Catalog",
    bpm: 80,
    level: 1.6,
    form: ["A", "B", "A", "B~", "A+"],
    sections: {
      A: [
        [40, 55, 59, 62, 66], // Em9
        [45, 55, 59, 61, 66], // A13
        [50, 57, 61, 64, 66], // Dmaj9
        [47, 57, 61, 62, 66], // Bm11
        [40, 55, 59, 62, 64], // Em7
        [45, 55, 59, 61, 64], // A7sus
        [42, 57, 61, 64, 66], // F#m7
        [47, 57, 59, 62, 66], // Bm7
      ],
      B: [
        [43, 54, 57, 62, 66], // Gmaj9
        [42, 54, 57, 61, 64], // F#m7
        [40, 55, 59, 62, 66], // Em9
        [45, 55, 59, 61, 66], // A13
        [43, 54, 59, 62, 66], // Gmaj7
        [45, 55, 57, 61, 64], // A7
        [50, 57, 61, 64, 66], // Dmaj9
        [45, 55, 59, 61, 64], // A7sus
      ],
    },
    beat: seedCatalog,
  },
  {
    // An evening walk with paper lanterns: a music box tune over a warm
    // string pad and a soft bass; a gentle shaker joins in the B section.
    name: "Lantern Walk",
    bpm: 68,
    level: 1.75,
    form: ["A", "A", "B", "A~", "B+"],
    sections: {
      A: [
        [50, 57, 62, 66, 69], // D
        [47, 54, 59, 62, 66], // Bm
        [43, 50, 55, 59, 62], // G
        [45, 52, 57, 61, 64], // A
        [50, 57, 62, 66, 69], // D
        [42, 54, 57, 61, 66], // F#m
        [43, 50, 55, 59, 64], // Gadd9
        [45, 52, 55, 57, 64], // Asus
      ],
      B: [
        [43, 55, 59, 62, 66], // Gmaj7
        [45, 52, 57, 61, 64], // A
        [47, 54, 59, 62, 66], // Bm
        [42, 54, 57, 61, 66], // F#m
        [43, 55, 59, 62, 66], // Gmaj7
        [40, 52, 55, 59, 62], // Em7
        [45, 52, 57, 61, 64], // A
        [45, 52, 55, 57, 62], // Asus4
      ],
    },
    beat: lanternWalk,
  },
  {
    // Bright and bouncy, a little folk: marimba, a stomp and clap, hand
    // drums, and a bass that skips between root and fifth.
    name: "Harvest Festival",
    bpm: 100,
    level: 1.75,
    form: ["A", "B", "A", "B~", "A+"],
    sections: {
      A: [
        [50, 57, 62, 66], // D
        [43, 55, 59, 62], // G
        [45, 57, 61, 64], // A
        [50, 57, 62, 66], // D
        [47, 54, 59, 62], // Bm
        [43, 55, 59, 62], // G
        [45, 57, 61, 64], // A
        [45, 57, 61, 64], // A
      ],
      B: [
        [43, 55, 59, 62], // G
        [50, 57, 62, 66], // D
        [45, 57, 61, 64], // A
        [47, 54, 59, 62], // Bm
        [43, 55, 59, 62], // G
        [50, 57, 62, 66], // D
        [40, 55, 59, 62], // Em
        [45, 57, 61, 64], // A
      ],
    },
    beat: harvestFestival,
  },
];

// A random song to start; the jukebox then goes through them in order.
let trackIndex = Math.floor(Math.random() * TRACKS.length);
let track: Track = TRACKS[trackIndex];
let BEAT = 60 / track.bpm;

/** The name of the song playing. */
export function trackName(): string {
  return track.name;
}

/** The jukebox: fades out and starts the next song in order. Turns the
 * music on if it was off. Returns the new song's name. */
export function nextTrack(): string {
  trackIndex = (trackIndex + 1) % TRACKS.length;
  const next = TRACKS[trackIndex];
  if (!settings.music) setMusic(true);
  if (!ctx) {
    track = next;
    BEAT = 60 / track.bpm;
    return track.name;
  }
  const now = ctx.currentTime;
  musicBus.gain.cancelScheduledValues(now);
  musicBus.gain.setValueAtTime(musicBus.gain.value, now);
  musicBus.gain.linearRampToValueAtTime(0, now + 0.6);
  musicBus.gain.setValueAtTime(0, now + 0.75);
  musicBus.gain.linearRampToValueAtTime(next.level, now + 1.4);
  track = next;
  BEAT = 60 / track.bpm;
  echo.delayTime.setValueAtTime(BEAT * 0.75, now + 0.7);
  beatIndex = 0;
  nextBeat = now + 0.8;
  return track.name;
}

let musicTimer: number | undefined;
let nextBeat = 0;
let beatIndex = 0;

function startMusic(): void {
  if (!ctx || musicTimer !== undefined) return;
  BEAT = 60 / track.bpm;
  nextBeat = ctx.currentTime + 0.3;
  crackle();
  musicTimer = window.setInterval(scheduleMusic, 120);
}

function scheduleMusic(): void {
  if (!ctx) return;
  while (nextBeat < ctx.currentTime + 0.6) {
    playBeat(beatIndex, nextBeat - ctx.currentTime);
    beatIndex++;
    nextBeat += BEAT;
  }
}

const SECTION_BARS = 16;

function playBeat(i: number, at: number): void {
  const bar = Math.floor(i / 4);
  const beat = i % 4;
  const tag = track.form[Math.floor(bar / SECTION_BARS) % track.form.length];
  energy = tag.endsWith("~") ? 0 : tag.endsWith("+") ? 2 : 1;
  const chords = track.sections[tag[0]];
  const inSection = bar % SECTION_BARS;
  const chord = chords[Math.floor(inSection / 2) % chords.length];
  // A lift adds a high bell answer; a section's last bar gets a little fill.
  if (energy === 2 && beat === 0 && bar % 4 === 2) bellPhrase(chord, at, 0.035, [0, 0.5, 1, 1.5, 2.5]);
  if (energy > 0 && inSection === SECTION_BARS - 1 && beat === 3) {
    for (let k = 0; k < 3; k++) {
      noise({ start: at + k * BEAT * 0.25, decay: 0.07, gain: 0.02 + k * 0.006, filter: "bandpass", freq: 900 + k * 500, q: 1.1, bus: musicBus });
    }
  }
  track.beat(i, at, chord, bar, beat);
}

/** A short climbing bell phrase over the chord. */
function bellPhrase(chord: number[], at: number, gain: number, rhythm: number[]): void {
  const fits = MELODY.filter((n) => chord.some((c) => (n - c) % 12 === 0) || Math.random() < 0.25);
  let k = Math.floor(Math.random() * 2);
  const steps = 3 + Math.floor(Math.random() * 2);
  for (let s = 0; s < steps && k < fits.length; s++) {
    bell(mtof(fits[k]), at + rhythm[s] * BEAT, s === steps - 1 ? gain * 1.25 : gain);
    k += 1 + (Math.random() < 0.3 ? 1 : 0);
  }
}

function firstFrost(_i: number, at: number, chord: number[], bar: number, beat: number): void {
  const m = musicBus;
  if (beat === 0 && bar % 2 === 0) {
    // Soft pad under each chord: two detuned voices, slow attack.
    for (const n of chord.slice(1, 4)) {
      for (const det of [-7, 7]) {
        tone({ type: "sawtooth", freq: mtof(n), detune: det, start: at, attack: 1.6, decay: BEAT * 7, gain: 0.016, bus: padFilter(), reverb: 0.6 });
      }
    }
    // A high, quiet shimmer an octave up, like cold clear air.
    tone({ freq: mtof(chord[3] + 24), start: at, attack: 2, decay: BEAT * 6, gain: 0.012, bus: m, reverb: 0.9 });
  }
  if (beat === 0 || (beat === 2 && Math.random() < 0.35)) {
    // Electric-piano chord, slightly strummed.
    chord.slice(1).forEach((n, k) => epiano(mtof(n + 12 * (n < 55 ? 1 : 0)), at + k * 0.02 + (beat ? 0.02 : 0), beat ? 0.045 : 0.075));
  }
  // Bass on 1 and 3.
  if (beat === 0 || beat === 2) tone({ freq: mtof(chord[0] - 12), start: at, attack: 0.02, decay: BEAT * 1.6, gain: 0.14, bus: m });
  // The melody: short bell phrases that climb, then rest.
  if (bar % 2 === 0 && beat === 0) bellPhrase(chord, at, 0.055, [0, 1, 1.5, 2.5, 3]);
  // A few soft arpeggio notes with echo, never quite the same.
  if (bar % 2 === 1 && Math.random() < 0.5) {
    const n = chord[2 + Math.floor(Math.random() * 4)] + 12;
    tone({ type: "triangle", freq: mtof(n), start: at + 0.5 * BEAT, attack: 0.004, decay: 0.5, gain: 0.04, bus: m, echo: 0.5, reverb: 0.5 });
  }
  // Light, brushed drums: a soft kick and a whisper of hats, no snare crack.
  const swing = BEAT * 0.58;
  if (beat === 0) kick(at);
  if (beat === 2 && bar % 2 === 1) kick(at);
  if (energy > 0 && (beat === 1 || beat === 3)) noise({ start: at, decay: 0.14, gain: 0.03, filter: "bandpass", freq: 2600, q: 0.6, bus: m, reverb: 0.3 });
  if (energy > 0) noise({ start: at + swing, decay: 0.03, gain: 0.01, filter: "highpass", freq: 8000, bus: m });
}

/** A plucked thumb piano: a sine with a quick decay and a bright, fast-fading overtone. */
function pluck(freq: number, at: number, gain: number): void {
  tone({ freq, start: at, attack: 0.003, decay: 0.9, gain, bus: musicBus, reverb: 0.45, echo: 0.15 });
  tone({ freq: freq * 5.4, start: at, attack: 0.001, decay: 0.08, gain: gain * 0.18, bus: musicBus, reverb: 0.3 });
}

function greenhouse(_i: number, at: number, chord: number[], bar: number, beat: number): void {
  const m = musicBus;
  // A head-nodding lo-fi groove: swung sixteenths, a syncopated kick, a
  // soft clap on 2 and 4, a bass that locks with the kick, and the
  // thumb piano playing off the beat.
  const six = (k: number) => at + BEAT * (k / 4 + (k % 2 === 1 ? 0.06 : 0)); // swung sixteenth k of this beat
  const fill = bar % 8 === 7; // a little more on the last bar of each phrase

  // Drums. Kick: 1, the "a" of 2, 3 (and a pickup into the next bar on fills).
  if (beat === 0 || beat === 2) kick(at);
  if (beat === 1) kickAt(six(3), 0.11);
  if (beat === 3 && fill) kickAt(six(2), 0.09);
  // Clap on 2 and 4: a short burst of noise with a body.
  if (beat === 1 || beat === 3) clap(at);
  // Hats on every sixteenth, accented on the eighths, opening on the "and" of 4.
  for (let k = 0; k < 4 && energy > 0; k++) {
    if (k === 3 && Math.random() < 0.4) continue;
    const open = beat === 3 && k === 2;
    noise({ start: six(k), decay: open ? 0.16 : 0.03, gain: k % 2 === 0 ? 0.016 : 0.008, filter: "highpass", freq: 7000, bus: m });
  }
  // A shaker ghost note before the clap.
  if (energy > 0 && (beat === 0 || beat === 2)) noise({ start: six(3), decay: 0.05, gain: 0.01, filter: "bandpass", freq: 4200, q: 1.2, bus: m });

  // Bass: locks with the kick, then answers it.
  const root = chord[0] - 12;
  const bassNotes: [number, number, number][] = // [sixteenth, semitones above root, length in beats]
    beat === 0 ? [[0, 0, 0.7]] : beat === 1 ? [[3, 0, 0.4]] : beat === 2 ? [[0, 7, 0.45], [2, 0, 0.3]] : [[2, 10, 0.3]];
  for (const [k, iv, len] of bassNotes) {
    if (beat === 3 && bar % 2 === 0) continue;
    tone({ freq: mtof(root + iv), start: six(k), attack: 0.01, decay: BEAT * len, gain: 0.12, bus: m });
  }

  // Thumb piano: syncopated, off the beat, with the odd note dropped.
  const order = [1, 3, 2, 4, 5, 3, 4, 2];
  for (const k of beat % 2 === 0 ? [1, 3] : [0, 2, 3]) {
    if (Math.random() < 0.18) continue;
    const n = chord[order[(beat * 4 + k) % order.length]] + 12;
    pluck(mtof(n), six(k), k === 1 ? 0.05 : 0.038);
  }
  // Short electric-piano stabs on the "and" of 1, once per chord.
  if (beat === 0 && bar % 2 === 0) chord.slice(2, 5).forEach((n, k) => epiano(mtof(n), six(2) + k * 0.01, 0.04));
  // A soft pad so it isn't all clicks.
  if (beat === 0 && bar % 2 === 0) {
    tone({ type: "triangle", freq: mtof(chord[2] + 12), start: at, attack: 1.2, decay: BEAT * 7, gain: 0.012, bus: padFilter(), reverb: 0.6 });
  }
  // A bright bell answer every other chord.
  if (bar % 4 === 1 && beat === 2) bellPhrase(chord, at, 0.04, [0, 0.5, 0.75, 1.5, 2]);
}

function kickAt(at: number, gain: number): void {
  if (energy === 0) return;
  tone({ freq: 100, to: 42, start: at, attack: 0.004, decay: 0.18, gain, bus: musicBus });
}

/** A soft lo-fi clap: filtered noise with a short tonal body. */
function clap(at: number): void {
  if (energy === 0) return;
  noise({ start: at, decay: 0.12, gain: 0.04, filter: "bandpass", freq: 1500, q: 0.9, bus: musicBus, reverb: 0.35 });
  noise({ start: at + 0.012, decay: 0.06, gain: 0.025, filter: "bandpass", freq: 2200, q: 1.5, bus: musicBus });
  tone({ freq: 190, to: 150, start: at, attack: 0.002, decay: 0.07, gain: 0.03, bus: musicBus });
}

function moonlitPond(_i: number, at: number, chord: number[], bar: number, beat: number): void {
  const m = musicBus;
  if (beat === 0 && bar % 2 === 0) {
    // Long glassy pad: soft sines, slow to swell, slow to fade.
    for (const n of chord.slice(1, 5)) {
      for (const det of [-5, 5]) {
        tone({ freq: mtof(n + 12), detune: det, start: at, attack: 2.4, decay: BEAT * 8, gain: 0.014, bus: m, reverb: 0.95 });
      }
    }
    // Deep, quiet root.
    tone({ freq: mtof(chord[0] - 12), start: at, attack: 0.8, decay: BEAT * 7, gain: 0.1, bus: m });
  }
  // A sparse celesta line: a note or two a bar, often resting.
  if (beat === 1 && Math.random() < 0.55) {
    const n = MELODY[Math.floor(Math.random() * 5)];
    bell(mtof(n), at + (Math.random() < 0.5 ? 0 : 0.5) * BEAT, 0.045);
  }
  if (bar % 4 === 2 && beat === 0) bellPhrase(chord, at, 0.04, [0, 1.5, 2, 3, 3.5]);
  // Electric piano, very soft, on the downbeat of the second bar.
  if (bar % 2 === 1 && beat === 0) chord.slice(2).forEach((n, k) => epiano(mtof(n), at + k * 0.05, 0.03));
  // Drops of rain on the pond: short, high, random.
  if (Math.random() < 0.6) {
    tone({ freq: 1800 + Math.random() * 1600, to: 900, start: at + Math.random() * BEAT, attack: 0.002, decay: 0.07, gain: 0.012, bus: m, reverb: 0.8 });
  }
  // A heartbeat: a soft double kick at the top of every other bar.
  if (beat === 0 && bar % 2 === 0) {
    tone({ freq: 80, to: 40, start: at, attack: 0.004, decay: 0.25, gain: 0.1, bus: m });
    tone({ freq: 80, to: 40, start: at + BEAT * 0.35, attack: 0.004, decay: 0.25, gain: 0.06, bus: m });
  }
}

function seedCatalog(i: number, at: number, chord: number[], bar: number, beat: number): void {
  const m = musicBus;
  const swing = BEAT * 0.66; // the "and" of each beat, swung
  // Walking bass: root on 1, then chord tones and passing notes.
  const root = chord[0] - 12;
  const walk = [0, beat === 1 ? 7 : 4, 7, bar % 2 === 1 ? 11 : 9];
  const step = beat === 3 && bar % 2 === 1 ? (Math.random() < 0.5 ? -1 : 1) : walk[beat];
  tone({ type: "triangle", freq: mtof(root + step), start: at, attack: 0.01, decay: BEAT * 0.85, gain: 0.13, bus: m });
  // Electric piano comps: a chord on the "and" of 1 and on 3 or its "and".
  if (beat === 0) chord.slice(1).forEach((n, k) => epiano(mtof(n), at + swing + k * 0.012, 0.04));
  if (beat === 2 && Math.random() < 0.7) chord.slice(1).forEach((n, k) => epiano(mtof(n), at + (Math.random() < 0.5 ? 0 : swing) + k * 0.012, 0.03));
  // A vibraphone lick now and then.
  if (bar % 4 === 3 && beat === 0) bellPhrase(chord, at, 0.04, [0, 0.66, 1, 1.66, 2]);
  // Brushes and ride.
  if (energy > 0) {
    noise({ start: at, decay: 0.22, gain: 0.012, filter: "highpass", freq: 5200, bus: m }); // ride
    noise({ start: at + swing, decay: 0.08, gain: 0.008, filter: "highpass", freq: 5600, bus: m });
    if (beat === 1 || beat === 3) noise({ start: at, decay: 0.18, gain: 0.025, filter: "bandpass", freq: 2200, q: 0.5, bus: m, reverb: 0.3 }); // brush
    if (beat === 0) kickAt(at, 0.1);
    if (beat === 2 && Math.random() < 0.4) kickAt(at + swing, 0.07);
  }
  void i;
}

/** A music box note: a pure, high, short ping with a faint metallic overtone. */
function musicBox(freq: number, at: number, gain: number): void {
  tone({ freq, start: at, attack: 0.002, decay: 1.1, gain, bus: musicBus, reverb: 0.6, echo: 0.2 });
  tone({ freq: freq * 3, start: at, attack: 0.001, decay: 0.18, gain: gain * 0.2, bus: musicBus });
}

function lanternWalk(_i: number, at: number, chord: number[], bar: number, beat: number): void {
  const m = musicBus;
  if (beat === 0 && bar % 2 === 0) {
    // Warm strings: detuned saws through the soft filter, slow to swell.
    for (const n of chord.slice(1, 4)) {
      for (const det of [-6, 6]) {
        tone({ type: "sawtooth", freq: mtof(n), detune: det, start: at, attack: 1.4, decay: BEAT * 7.5, gain: 0.013, bus: padFilter(), reverb: 0.7 });
      }
    }
  }
  if (beat === 0 || beat === 2) tone({ freq: mtof(chord[0] - 12), start: at, attack: 0.03, decay: BEAT * 1.8, gain: 0.11, bus: m });
  // The music box: an eighth-note tune that climbs the chord and falls back,
  // resting at the end of every other bar.
  const tune = [4, 3, 2, 3, 4, 5, 4, 3].map((k) => chord[Math.min(k, chord.length - 1)] + 12);
  for (let h = 0; h < 2; h++) {
    const k = beat * 2 + h;
    if (bar % 2 === 1 && k >= 6) continue;
    if (Math.random() < 0.15) continue;
    musicBox(mtof(Math.max(74, tune[k % tune.length])), at + h * BEAT * 0.5, k % 2 === 0 ? 0.045 : 0.032);
  }
  // A shaker in the B section and lifts.
  if (energy > 0 && (bar % 32 >= 16 || energy === 2)) {
    noise({ start: at, decay: 0.05, gain: 0.008, filter: "highpass", freq: 6000, bus: m });
    noise({ start: at + BEAT * 0.5, decay: 0.05, gain: 0.012, filter: "highpass", freq: 6000, bus: m });
  }
}

/** A marimba note: warm wood, quick to fade. */
function marimba(freq: number, at: number, gain: number): void {
  tone({ freq, start: at, attack: 0.002, decay: 0.45, gain, bus: musicBus, reverb: 0.35 });
  tone({ freq: freq * 4, start: at, attack: 0.001, decay: 0.05, gain: gain * 0.25, bus: musicBus });
}

function harvestFestival(_i: number, at: number, chord: number[], bar: number, beat: number): void {
  const m = musicBus;
  // Bass skips root, fifth.
  const fifth = beat % 2 === 1;
  tone({ type: "triangle", freq: mtof(chord[0] - 12 + (fifth ? 7 : 0)), start: at, attack: 0.008, decay: BEAT * 0.7, gain: 0.12, bus: m });
  // Marimba: a bouncing pattern of chord tones in eighths, a melody on top.
  const pattern = [1, 3, 2, 3, 1, 3, 2, 3];
  for (let h = 0; h < 2; h++) {
    const k = beat * 2 + h;
    marimba(mtof(chord[pattern[k]] + 12), at + h * BEAT * 0.5, 0.045);
  }
  if (beat === 0 && bar % 2 === 0) {
    const fits = MELODY.filter((n) => chord.some((c) => (n - c) % 12 === 0));
    const start = Math.floor(Math.random() * Math.max(1, fits.length - 3));
    [0, 0.5, 1, 1.5, 2, 3].forEach((t, s) => {
      const n = fits[Math.min(fits.length - 1, start + (s < 4 ? s : 5 - s))];
      if (n) marimba(mtof(n), at + t * BEAT, 0.05);
    });
  }
  // Stomp on 1 and 3, clap on 2 and 4, hand drums between.
  if (energy > 0) {
    if (beat === 0 || beat === 2) kickAt(at, 0.15);
    if (beat === 1 || beat === 3) clap(at);
    tone({ freq: 220, to: 160, start: at + BEAT * 0.5, attack: 0.003, decay: 0.12, gain: 0.05, bus: m }); // hand drum
    if (beat === 3) tone({ freq: 300, to: 220, start: at + BEAT * 0.75, attack: 0.003, decay: 0.1, gain: 0.04, bus: m });
    noise({ start: at + BEAT * 0.5, decay: 0.04, gain: 0.01, filter: "highpass", freq: 7000, bus: m });
  }
}

/** A soft bell, like a celesta: a sine with a quieter, quickly fading partial. */
function bell(freq: number, at: number, gain: number): void {
  tone({ freq, start: at, attack: 0.004, decay: 1.4, gain, bus: musicBus, reverb: 0.7, echo: 0.25 });
  tone({ freq: freq * 2.76, start: at, attack: 0.002, decay: 0.35, gain: gain * 0.25, bus: musicBus, reverb: 0.5 });
}

let pad: BiquadFilterNode | null = null;
function padFilter(): AudioNode {
  if (!pad) {
    pad = ctx!.createBiquadFilter();
    pad.type = "lowpass";
    pad.frequency.value = 900;
    pad.connect(musicBus);
  }
  return pad;
}

function epiano(freq: number, at: number, gain: number): void {
  if (!ctx) return;
  // Two-operator FM: a bell-like attack that mellows, like an electric piano.
  const t0 = ctx.currentTime + at;
  const car = ctx.createOscillator();
  const mod = ctx.createOscillator();
  const modGain = ctx.createGain();
  car.frequency.value = freq;
  mod.frequency.value = freq;
  modGain.gain.setValueAtTime(freq * 1.4, t0);
  modGain.gain.exponentialRampToValueAtTime(freq * 0.08, t0 + 0.6);
  mod.connect(modGain).connect(car.frequency);
  const g = ctx.createGain();
  g.gain.setValueAtTime(0.0001, t0);
  g.gain.exponentialRampToValueAtTime(gain, t0 + 0.01);
  g.gain.exponentialRampToValueAtTime(0.0001, t0 + BEAT * 3);
  car.connect(g);
  route(g, musicBus, 0.35, 0);
  for (const o of [car, mod]) {
    o.start(t0);
    o.stop(t0 + BEAT * 3 + 0.1);
  }
}

function kick(at: number): void {
  if (energy === 0) return;
  tone({ freq: 100, to: 42, start: at, attack: 0.004, decay: 0.2, gain: 0.16, bus: musicBus });
}

function crackle(): void {
  if (!ctx) return;
  // Vinyl: a faint hiss plus sparse clicks, looped.
  const len = ctx.sampleRate * 4;
  const buf = ctx.createBuffer(1, len, ctx.sampleRate);
  const d = buf.getChannelData(0);
  for (let i = 0; i < len; i++) {
    d[i] = (Math.random() * 2 - 1) * 0.012 + (Math.random() < 0.00025 ? (Math.random() * 2 - 1) * 0.5 : 0);
  }
  const src = ctx.createBufferSource();
  src.buffer = buf;
  src.loop = true;
  const f = ctx.createBiquadFilter();
  f.type = "bandpass";
  f.frequency.value = 2500;
  f.Q.value = 0.4;
  const g = ctx.createGain();
  g.gain.value = 0.5;
  src.connect(f).connect(g).connect(musicBus);
  src.start();
}

// ------------------------------------------------------------ effects

// A big Rainbow combo can fire dozens of power-ups at once; cap how often
// each kind of sound plays so it stays pleasant.
const lastPlayed = new Map<string, number>();
function allow(kind: string, gapMs: number): boolean {
  if (!ctx || !settings.sfx) return false;
  const now = performance.now();
  if (now - (lastPlayed.get(kind) ?? -1e9) < gapMs) return false;
  lastPlayed.set(kind, now);
  return true;
}

// D major pentatonic, so matches always sound in key with the music.
const PENTA = [62, 64, 66, 69, 71, 74, 76, 78, 81, 83, 86];

export const sfx = {
  click(): void {
    if (!allow("click", 30)) return;
    tone({ type: "triangle", freq: 1100, decay: 0.05, gain: 0.08 });
  },
  swap(): void {
    if (!allow("swap", 40)) return;
    tone({ type: "triangle", freq: 520, to: 700, decay: 0.08, gain: 0.12 });
    noise({ decay: 0.08, gain: 0.05, filter: "bandpass", freq: 1500, to: 3000, q: 1.2 });
  },
  /** A dragged swap locking in: a short, bright two-note click. */
  lock(): void {
    if (!allow("lock", 120)) return;
    tone({ type: "triangle", freq: 1320, decay: 0.05, gain: 0.07 });
    tone({ type: "triangle", freq: 1760, start: 0.045, decay: 0.09, gain: 0.08, reverb: 0.3 });
    noise({ decay: 0.02, gain: 0.04, filter: "highpass", freq: 3500 });
  },
  /** A drag undone on release: a quick eraser scrub, three short strokes of
   * rubber on paper (band-passed noise sweeping back and forth, each a bit
   * softer), over a faint low rub. */
  revert(): void {
    if (!allow("revert", 120)) return;
    const strokes = [
      { start: 0, from: 1800, to: 2900, gain: 0.1 },
      { start: 0.075, from: 2700, to: 1700, gain: 0.08 },
      { start: 0.15, from: 1900, to: 2800, gain: 0.05 },
    ];
    for (const s of strokes) {
      noise({ start: s.start, attack: 0.018, decay: 0.055, gain: s.gain, filter: "bandpass", freq: s.from, to: s.to, q: 2.4 });
      noise({ start: s.start, attack: 0.018, decay: 0.05, gain: s.gain * 0.35, filter: "bandpass", freq: 750, q: 1.4 });
    }
  },
  invalid(): void {
    if (!allow("invalid", 80)) return;
    tone({ freq: 170, to: 95, decay: 0.18, gain: 0.25 });
    tone({ freq: 170, to: 95, start: 0.12, decay: 0.12, gain: 0.12 });
  },
  /** A chime that climbs the scale with each cascade. */
  match(cascade: number): void {
    if (!allow("match", 60)) return;
    const n = PENTA[Math.min(cascade - 1, PENTA.length - 1)];
    tone({ freq: mtof(n + 12), decay: 0.5, gain: 0.16, reverb: 0.5 });
    tone({ type: "triangle", freq: mtof(n + 19), decay: 0.3, gain: 0.05, reverb: 0.5 });
    tone({ freq: mtof(n + 24), start: 0.03, decay: 0.25, gain: 0.04 });
  },
  created(): void {
    if (!allow("created", 80)) return;
    [74, 78, 81, 86].forEach((n, i) => tone({ type: "triangle", freq: mtof(n + 12), start: i * 0.045, decay: 0.25, gain: 0.07, reverb: 0.6 }));
  },
  tap(): void {
    if (!allow("tap", 50)) return;
    tone({ freq: 880, to: 1320, decay: 0.07, gain: 0.08 });
  },
  hose(): void {
    if (!allow("hose", 70)) return;
    noise({ decay: 0.45, gain: 0.22, filter: "bandpass", freq: 600, to: 4200, q: 1.4, attack: 0.02, reverb: 0.3 });
    noise({ decay: 0.3, gain: 0.08, filter: "highpass", freq: 5000 });
  },
  sprinkler(): void {
    if (!allow("sprinkler", 80)) return;
    noise({ decay: 0.35, gain: 0.3, filter: "lowpass", freq: 2400, to: 400, reverb: 0.3 });
    for (let i = 0; i < 5; i++) {
      tone({ freq: 1400 + Math.random() * 1600, to: 600, start: 0.05 + i * 0.05 + Math.random() * 0.03, decay: 0.08, gain: 0.05 });
    }
  },
  butterfly(): void {
    if (!allow("butterfly", 90)) return;
    // Wing beats: quick soft puffs, then a chime when it lands.
    for (let i = 0; i < 6; i++) noise({ start: i * 0.06, decay: 0.04, gain: 0.07, filter: "bandpass", freq: 900, q: 2 });
    tone({ freq: mtof(81 + 12), start: 0.4, decay: 0.4, gain: 0.08, reverb: 0.6 });
  },
  rainbow(): void {
    if (!allow("rainbow", 150)) return;
    // A shimmering run up the scale.
    PENTA.forEach((n, i) => tone({ type: "triangle", freq: mtof(n + 12), start: i * 0.035, decay: 0.35, gain: 0.06, reverb: 0.7 }));
  },
  hammer(): void {
    if (!allow("hammer", 80)) return;
    tone({ freq: 260, to: 150, decay: 0.12, gain: 0.3 });
    noise({ decay: 0.05, gain: 0.2, filter: "bandpass", freq: 1200, q: 3 });
  },
  /** Two power-ups combined: a shimmering swell that builds, then a big
   * impact. Bigger combos build longer. Returns the build time in ms, so
   * the board can land the shake on the impact. */
  combo(specials: [string, string]): number {
    if (!ctx || !settings.sfx) return 0;
    const big = specials.includes("rainbow") ? 2 : specials.includes("bomb") ? 1.4 : 1;
    const build = 0.45 * big;
    // The swell: a rising chord of detuned saws behind an opening filter.
    const f = ctx.createBiquadFilter();
    f.type = "lowpass";
    f.frequency.setValueAtTime(300, ctx.currentTime);
    f.frequency.exponentialRampToValueAtTime(6000, ctx.currentTime + build);
    f.Q.value = 4;
    f.connect(sfxBus);
    for (const n of [50, 57, 62, 66, 69]) {
      for (const det of [-10, 10]) {
        tone({ type: "sawtooth", freq: mtof(n), to: mtof(n + 12), attack: build * 0.9, decay: 0.25, gain: 0.04, detune: det, bus: f, reverb: 0.5 });
      }
    }
    // A shimmer of fast high notes climbing through the build.
    const steps = Math.round(10 * big);
    for (let i = 0; i < steps; i++) {
      tone({ type: "triangle", freq: mtof(PENTA[i % PENTA.length] + 24), start: (i / steps) * build, decay: 0.18, gain: 0.035, reverb: 0.7 });
    }
    // The impact: a deep drop and a burst.
    tone({ freq: 120, to: 38, start: build, decay: 0.6 * big, gain: 0.55 });
    noise({ start: build, decay: 0.5 * big, gain: 0.3, filter: "lowpass", freq: 3000, to: 200, reverb: 0.5 });
    tone({ freq: mtof(50), start: build, decay: 1.2, gain: 0.12, reverb: 0.8 });
    return build * 1000;
  },
  /** An obstacle takes a hit (louder when it breaks): wood knocks, stone
   * cracks, pods and petals pop, vines snap, weeds rustle. */
  obstacle(kind: string, broke: boolean): void {
    if (!allow("obstacle", 50)) return;
    const g = broke ? 1 : 0.6;
    if (kind === "log" || kind === "planter") {
      tone({ freq: 210, to: 140, decay: 0.12, gain: 0.3 * g });
      noise({ decay: 0.06, gain: 0.18 * g, filter: "bandpass", freq: 900, q: 2.5 });
    } else if (kind === "stone") {
      noise({ decay: 0.14, gain: 0.3 * g, filter: "highpass", freq: 2200 });
      tone({ freq: 340, to: 120, decay: 0.1, gain: 0.15 * g });
    } else if (kind === "seed_pod") {
      tone({ freq: 500, to: 260, decay: 0.1, gain: 0.22 * g });
    } else if (kind === "flower") {
      tone({ type: "triangle", freq: mtof(broke ? 86 : 81), decay: 0.4, gain: 0.12, reverb: 0.6 });
    } else if (kind === "vines") {
      noise({ decay: 0.05, gain: 0.22, filter: "bandpass", freq: 2600, q: 3 });
      noise({ start: 0.05, decay: 0.05, gain: 0.15, filter: "bandpass", freq: 2000, q: 3 });
    } else {
      noise({ decay: 0.25, gain: 0.14 * g, filter: "bandpass", freq: 1400, to: 700, q: 1 });
    }
  },
  acorn(): void {
    if (!allow("acorn", 80)) return;
    tone({ freq: 420, to: 300, decay: 0.08, gain: 0.2 });
    [76, 81, 86].forEach((n, i) => tone({ type: "triangle", freq: mtof(n), start: 0.08 + i * 0.07, decay: 0.3, gain: 0.08, reverb: 0.5 }));
  },
  bird(caught: boolean): void {
    if (!allow("bird", 90)) return;
    const notes = caught ? [88, 91, 95, 98] : [93, 96];
    notes.forEach((n, i) => tone({ freq: mtof(n), to: mtof(n + 2), start: i * 0.05, decay: 0.07, gain: 0.07 }));
  },
  storm(left: number): void {
    if (!allow("storm", 60)) return;
    tone({ freq: left <= 3 ? 300 : 220, decay: 0.08, gain: left <= 3 ? 0.18 : 0.1 });
    if (left === 0) noise({ decay: 0.8, gain: 0.3, filter: "lowpass", freq: 600, to: 120, reverb: 0.6 });
  },
  /** A bright flourish under a praise word; bigger cascades climb higher. */
  praise(level: number): void {
    if (!allow("praise", 300)) return;
    const base = [74, 76, 78, 81][Math.min(level, 3)];
    [0, 4, 7, 12].forEach((iv, i) => tone({ type: "triangle", freq: mtof(base + iv + 12), start: i * 0.06, decay: 0.45, gain: 0.07, reverb: 0.7 }));
  },
  /** A soft tick as a collected piece reaches its goal. */
  collect(): void {
    if (!allow("collect", 55)) return;
    tone({ freq: mtof(86 + Math.floor(Math.random() * 3) * 2), decay: 0.12, gain: 0.05, reverb: 0.3 });
  },
  win(): void {
    if (!ctx || !settings.sfx) return;
    [62, 66, 69, 74, 78, 81].forEach((n, i) => tone({ type: "triangle", freq: mtof(n + 12), start: i * 0.09, decay: 0.6, gain: 0.1, reverb: 0.6 }));
  },
  lose(): void {
    if (!ctx || !settings.sfx) return;
    [69, 66, 64, 62].forEach((n, i) => tone({ freq: mtof(n), start: i * 0.16, decay: 0.5, gain: 0.1, reverb: 0.5 }));
  },
};
