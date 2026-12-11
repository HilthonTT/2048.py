// VIEW (sound side): plays a sound for engine events, like views/sound_view.py.
// The files are the same ones the pygame window uses (copied to sounds/ by the build).

const SOUNDS = {
  move: 0.35, // plays on every move, so it is kept quiet
};

const MUTED_KEY = "game2048:muted";
const MUSIC_VOLUME = 0.4; // same as MUSIC_VOLUME in views/sound_view.py

export class SoundView {
  constructor(baseUrl = "sounds/", musicUrl = "music/") {
    this.baseUrl = baseUrl;
    this.context = null;
    this.buffers = {};
    this.muted = readMuted();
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
    if (!this.muted) this.music.play();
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

  toggleMute() {
    this.muted = !this.muted;
    try {
      localStorage.setItem(MUTED_KEY, this.muted ? "1" : "0");
    } catch {
      /* storage unavailable */
    }
    if (this.muted) this.music.pause();
    else this.music.play();
    return this.muted;
  }

  onEvent(event) {
    if (event.type === "BoardMoved") this.play("move");
  }

  play(name) {
    const buffer = this.buffers[name];
    if (this.muted || !buffer || this.context?.state !== "running") return;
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
    this.failures = 0;
    this.wanted = false; // should be playing (not muted)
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

function readMuted() {
  try {
    return localStorage.getItem(MUTED_KEY) === "1";
  } catch {
    return false;
  }
}
