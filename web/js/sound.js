// VIEW (sound side): plays a sound for engine events, like views/sound_view.py.
// The files are the same ones the pygame window uses (copied to sounds/ by the build).

const SOUNDS = {
  move: 0.35, // plays on every move, so it is kept quiet
};

// Saved settings. "game2048:muted" is the old single switch: it still mutes both.
const OLD_MUTED_KEY = "game2048:muted";
const EFFECTS_MUTED_KEY = "game2048:effects-muted";
const MUSIC_MUTED_KEY = "game2048:music-muted";
const MUSIC_VOLUME = 0.4; // same as MUSIC_VOLUME in views/sound_view.py

export class SoundView {
  constructor(baseUrl = "sounds/", musicUrl = "music/") {
    this.baseUrl = baseUrl;
    this.context = null;
    this.buffers = {};
    const oldMuted = readFlag(OLD_MUTED_KEY);
    this.effectsMuted = readFlag(EFFECTS_MUTED_KEY) ?? oldMuted ?? false;
    this.musicMuted = readFlag(MUSIC_MUTED_KEY) ?? oldMuted ?? false;
    this.music = new MusicPlayer(musicUrl);
  }

  // Browsers only allow audio after the player has interacted with the page,
  // so the AudioContext is created (or resumed) on the first key press or tap.
  unlock() {
    if (!this.context) {
      const AudioContext = window.AudioContext || window.webkitAudioContext;
      if (!AudioContext) return;
      this.context = new AudioContext();
      this.load();
    }
    if (this.context.state === "suspended") this.context.resume();
    if (!this.musicMuted) this.music.play();
  }

  async load() {
    await Promise.all(
      Object.keys(SOUNDS).map(async (name) => {
        try {
          const response = await fetch(`${this.baseUrl}${name}.ogg`);
          if (!response.ok) return;
          this.buffers[name] = await this.context.decodeAudioData(
            await response.arrayBuffer(),
          );
        } catch {
          /* missing file or a browser that can't decode Ogg: stay silent */
        }
      }),
    );
  }

  toggleEffects() {
    this.effectsMuted = !this.effectsMuted;
    writeFlag(EFFECTS_MUTED_KEY, this.effectsMuted);
    return this.effectsMuted;
  }

  nextTrack() {
    this.music.skip();
  }

  set onTrack(callback) {
    this.music.onTrack = callback;
  }

  toggleMusic() {
    this.musicMuted = !this.musicMuted;
    writeFlag(MUSIC_MUTED_KEY, this.musicMuted);
    if (this.musicMuted) this.music.pause();
    else this.music.play();
    return this.musicMuted;
  }

  onEvent(event) {
    if (event.type === "BoardMoved") this.play("move");
  }

  play(name) {
    const buffer = this.buffers[name];
    if (this.effectsMuted || !buffer || this.context?.state !== "running") return;
    const source = this.context.createBufferSource();
    source.buffer = buffer;
    const gain = this.context.createGain();
    gain.gain.value = SOUNDS[name];
    source.connect(gain).connect(this.context.destination);
    source.start();
  }
}

// The soundtrack: streams the tracks listed in music/playlist.json one after
// another, looping. An <audio> element streams, so a track need not be fully
// downloaded before it starts.
class MusicPlayer {
  constructor(baseUrl) {
    this.baseUrl = baseUrl;
    this.tracks = null; // loaded on first play
    this.index = 0;
    this.audio = new Audio();
    this.audio.volume = MUSIC_VOLUME;
    this.audio.preload = "none";
    this.audio.addEventListener("ended", () => this.next());
    this.audio.addEventListener("error", () => this.next());
    this.audio.addEventListener("playing", () => this.onTrack?.(this.title));
    this.failures = 0;
    this.wanted = false; // should be playing (not muted)
    this.onTrack = null; // called with the title whenever a track starts playing
  }

  get title() {
    return this.tracks?.length ? trackTitle(this.tracks[this.index]) : null;
  }

  // The player asked for the next track (unlike next(), which also handles errors).
  skip() {
    this.failures = 0;
    this.next();
  }

  async play() {
    this.wanted = true;
    if (this.tracks === null) {
      this.tracks = [];
      try {
        const response = await fetch(`${this.baseUrl}playlist.json`);
        if (response.ok) this.tracks = await response.json();
      } catch {
        /* no playlist: no music */
      }
      if (this.tracks.length) this.audio.src = this.baseUrl + this.tracks[0];
    }
    if (!this.wanted || !this.tracks.length || !this.audio.paused) return;
    this.audio.play().catch(() => {
      /* blocked until the next interaction, or the format is unsupported */
    });
  }

  pause() {
    this.wanted = false;
    this.audio.pause();
  }

  next() {
    if (!this.tracks?.length) return;
    // Stop trying if every track fails (e.g. a browser that can't play Ogg).
    this.failures = this.audio.error ? this.failures + 1 : 0;
    if (this.failures >= this.tracks.length) return;
    this.index = (this.index + 1) % this.tracks.length;
    this.audio.src = this.baseUrl + this.tracks[this.index];
    if (this.wanted) this.audio.play().catch(() => {});
  }
}

// "01-playful-piano-jazz-trio.ogg" -> "Playful Piano Jazz Trio", like
// track_title in views/sound_view.py.
export function trackTitle(fileName) {
  const words = fileName.replace(/\.[^.]+$/, "").split(/[-_]+/).filter(Boolean);
  if (words.length && /^\d+$/.test(words[0])) words.shift();
  return words.map((word) => word[0].toUpperCase() + word.slice(1).toLowerCase()).join(" ");
}

// true, false, or null when the setting was never saved.
function readFlag(key) {
  try {
    const value = localStorage.getItem(key);
    return value === null ? null : value === "1";
  } catch {
    return null;
  }
}

function writeFlag(key, on) {
  try {
    localStorage.setItem(key, on ? "1" : "0");
  } catch {
    /* storage unavailable */
  }
}
