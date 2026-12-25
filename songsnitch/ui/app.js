const DEFAULT_COLOURS = { bg: '#dde5dc', ink: '#13201a', accent: '#d8401f', on: '#ffffff' };
const BAND_COUNT = 32;
const POLL_INTERVAL = 70;
const FRAME_INTERVAL = 33;

const SCREENS = {
  idle: ['Play something', 'Any app works: a video, a game, a stream. Press the button while it plays.'],
  listening: ['Listening…', 'It needs about five seconds. Keep the music going.'],
  waiting: ['In line for Shazam', 'It only takes a few songs a minute. This one is recorded, so you can keep scrolling. The answer usually comes within a minute.'],
  silent: ['No sound yet', 'Nothing is playing on this PC right now. Start the song, then try again.'],
  nomatch: ['No match', 'Try again at a part with less talking over the music.'],
  busy: ['Shazam isn’t answering', 'It turned down every try for a minute and a half. Give it a few minutes, then try again.'],
  offline: ['Can’t reach Shazam', 'Check your internet connection, then try again.'],
};

const BUTTON_LABELS = {
  idle: 'Name this song',
  listening: 'Listening…',
  waiting: 'Name a different song',
  found: 'Name the next song',
};

const PLAYBACK_ICONS = {
  playing: 'M6 5h4v14H6zM14 5h4v14h-4z',
  paused: 'M8 5v14l11-7z',
};

const $ = (id) => document.getElementById(id);
const bars = new Array(BAND_COUNT).fill(0);

let levels = bars.slice();
let revision = -1;
let currentSong = null;
let lastFrame = 0;

function element(tag, text, className) {
  const node = document.createElement(tag);
  node.textContent = text;
  if (className) node.className = className;
  return node;
}

function applyColours(colours = DEFAULT_COLOURS) {
  for (const name of Object.keys(DEFAULT_COLOURS)) {
    document.documentElement.style.setProperty(`--${name}`, colours[name]);
  }
}

function showSong(song, note) {
  $('title').textContent = song.title;
  $('artist').textContent = song.artist;
  const altered = 'This version is sped up, slowed down or pitched, so check it’s the right one.';
  $('message').textContent = [note, song.altered ? altered : ''].filter(Boolean).join(' ');

  const facts = {
    From: (song.from || []).join(', '),
    Album: song.album,
    Year: song.year,
    Genre: song.genre,
    Label: song.label,
    'Heard in': song.heard_in,
  };
  $('facts').replaceChildren(
    ...Object.entries(facts)
      .filter(([, value]) => value)
      .flatMap(([name, value]) => [element('dt', name), element('dd', value)]),
  );
  document.querySelector('[data-service=shazam]').hidden = !song.url;
  if (song.art) $('cover').src = song.art;
}

function showMessage(status, note) {
  const [title, message] = SCREENS[status];
  $('title').textContent = title;
  $('message').textContent = message;
  if (note) $('message').textContent = `${note}. ${message}`;
  $('facts').replaceChildren();
}

function historyItem(song) {
  const open = element('button', '', 'song');
  open.append(element('b', song.title), element('span', song.artist));
  open.onclick = () => {
    pywebview.api.show(song.key);
    $('content').scrollTo({ top: 0 });
  };

  const remove = element('button', '×', 'remove');
  remove.setAttribute('aria-label', `Remove ${song.title}`);
  remove.onclick = () => pywebview.api.forget(song.key);

  const item = element('li', '');
  item.append(open, remove);
  return item;
}

function render({ status, note }, song, history) {
  const found = status === 'found';
  currentSong = found ? song : null;
  if (found) showSong(song, note);
  else showMessage(status, note);

  $('cover').classList.toggle('visible', found && Boolean(song.art));
  $('artist').hidden = !found;
  $('links').hidden = !found;
  $('message').hidden = !$('message').textContent;
  $('identify').textContent = BUTTON_LABELS[status] || 'Try again';
  $('identify').disabled = status === 'listening';
  if (status !== 'listening') applyColours(found ? song.colours : undefined);

  const earlier = history.filter((entry) => !found || entry.key !== song.key);
  $('history').hidden = earlier.length === 0;
  $('songs').replaceChildren(...earlier.map(historyItem));
}

function renderPlayback(playback) {
  const button = $('playback');
  button.hidden = !currentSong || !playback;
  if (button.hidden || button.dataset.playback === playback) return;
  button.dataset.playback = playback;
  button.title = playback === 'playing' ? 'Pause' : 'Play';
  button.setAttribute('aria-label', button.title);
  $('playback-icon').setAttribute('d', PLAYBACK_ICONS[playback]);
}

async function poll() {
  try {
    const state = await pywebview.api.poll();
    levels = state.levels;
    if (state.revision !== revision) {
      const { song, history } = await pywebview.api.details();
      revision = state.revision;
      $('auto').checked = state.auto;
      render(state, song, history);
    }
    renderPlayback(state.playback);
    if (state.error && state.status === 'idle') {
      $('message').textContent = `Can’t listen to your speakers: ${state.error}`;
    }
  } catch (error) {
    console.error(error);
  }
  setTimeout(poll, POLL_INTERVAL);
}

function drawSpectrum(time = 0) {
  requestAnimationFrame(drawSpectrum);
  if (time - lastFrame < FRAME_INTERVAL - 4) return;
  lastFrame = time;

  const canvas = $('spectrum');
  const scale = window.devicePixelRatio;
  const width = Math.round(canvas.clientWidth * scale);
  const height = Math.round(canvas.clientHeight * scale);
  if (canvas.width !== width || canvas.height !== height) {
    canvas.width = width;
    canvas.height = height;
  }

  const hasCover = $('cover').classList.contains('visible');
  const maxHeight = height * (hasCover ? 0.3 : 0.86);
  const gap = 3 * scale;
  const barWidth = (width + gap) / BAND_COUNT - gap;

  const context = canvas.getContext('2d');
  const styles = getComputedStyle(document.documentElement);
  context.clearRect(0, 0, width, height);
  context.fillStyle = styles.getPropertyValue(hasCover ? '--bg' : '--accent');
  for (let i = 0; i < BAND_COUNT; i++) {
    const speed = levels[i] > bars[i] ? 0.7 : 0.26;
    bars[i] += (levels[i] - bars[i]) * speed;
    const barHeight = Math.max(4 * scale, bars[i] * maxHeight);
    context.fillRect(i * (barWidth + gap), height - barHeight, barWidth, barHeight);
  }
}

async function copyName() {
  await navigator.clipboard.writeText(`${currentSong.title} - ${currentSong.artist}`);
  $('copy').textContent = 'Copied';
  setTimeout(() => { $('copy').textContent = 'Copy name'; }, 1400);
}

$('identify').onclick = () => pywebview.api.listen();
$('auto').onchange = (event) => pywebview.api.set_auto(event.target.checked);
$('playback').onclick = () => pywebview.api.toggle_playback();
$('copy').onclick = copyName;
for (const button of document.querySelectorAll('[data-service]')) {
  button.onclick = () => pywebview.api.open(button.dataset.service);
}

showMessage('idle');
drawSpectrum();
window.addEventListener('pywebviewready', poll);
