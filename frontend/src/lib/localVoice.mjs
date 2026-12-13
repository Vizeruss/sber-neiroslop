// Local capture: mono signed little-endian PCM at 16 kHz, no external speech service.
export function prefersLocalVoice(scope = globalThis) {
  return /YaBrowser/i.test(scope.navigator?.userAgent || '') ||
    !(scope.SpeechRecognition || scope.webkitSpeechRecognition);
}
export function localVoiceAvailable(scope = globalThis) {
  return Boolean(scope.navigator?.mediaDevices?.getUserMedia && (scope.AudioContext || scope.webkitAudioContext));
}
export function pcm16(chunks, sampleRate) {
  const size = chunks.reduce((n, c) => n + c.length, 0);
  const samples = new Float32Array(size);
  let pos = 0;
  for (const chunk of chunks) { samples.set(chunk, pos); pos += chunk.length; }
  const ratio = sampleRate / 16000;
  const n = Math.min(320000, Math.floor(size / ratio));
  const output = new ArrayBuffer(n * 2);
  const view = new DataView(output);
  for (let i = 0; i < n; i++) {
    const begin = Math.floor(i * ratio), end = Math.min(size, Math.max(begin + 1, Math.floor((i + 1) * ratio)));
    let sum = 0;
    for (let j = begin; j < end; j++) sum += samples[j];
    const s = Math.max(-1, Math.min(1, sum / (end - begin)));
    view.setInt16(i * 2, Math.round(s * (s < 0 ? 32768 : 32767)), true);
  }
  return output;
}
export function createLocalVoiceSession({ onState, onResult, onError, onPartial = () => {}, transcribe }, scope = globalThis) {
  let stream, context, source, processor, mute, timer;
  let done = false, recording = false, stopping = false;
  const chunks = [];
  const abort = new AbortController();
  let socket, sent = 0, lastFlush = 0, finalWaiter, socketReady = false;
  function closeSocket() {
    const old = socket;
    socket = null;
    socketReady = false;
    if (old) {
      old.onopen = old.onmessage = old.onerror = old.onclose = null;
      try { old.close(); } catch {}
    }
    finalWaiter?.('');
  }
  function flush() {
    if (!socketReady || socket?.readyState !== 1) return false;
    if (socket.bufferedAmount > 128000) { closeSocket(); return false; }
    try {
      const audio = pcm16(chunks, context.sampleRate);
      if (audio.byteLength > sent) {
        socket.send(audio.slice(sent));
        sent = audio.byteLength;
      }
      return true;
    } catch { closeSocket(); return false; }
  }
  function openSocket() {
    if (!scope.WebSocket || !scope.location?.host) return;
    try {
      const protocol = scope.location.protocol === 'https:' ? 'wss:' : 'ws:';
      socket = new scope.WebSocket(`${protocol}//${scope.location.host}/voice/stream`);
      socket.onopen = () => {
        if (done || !recording) return;
        try {
          const role = scope.sessionStorage?.getItem('evraz-profile') || 'hr_director';
          const token = scope.sessionStorage?.getItem(`evraz-token-${role}`) || '';
          socket.send(JSON.stringify({ role, token }));
          socketReady = true;
          flush();
        } catch { closeSocket(); }
      };
      socket.onmessage = event => {
        if (done) return;
        let msg;
        try { msg = JSON.parse(event.data); } catch { closeSocket(); return; }
        if (msg.type === 'partial' && typeof msg.text === 'string') onPartial(msg.text);
        else if (msg.type === 'final') finalWaiter?.(typeof msg.text === 'string' ? msg.text.trim() : '');
        else if (msg.type === 'error') closeSocket();
      };
      socket.onerror = socket.onclose = closeSocket;
    } catch { closeSocket(); }
  }
  function finishStream() {
    if (!flush()) return Promise.resolve('');
    return new Promise(resolve => {
      const timeout = setTimeout(() => closeSocket(), 3500);
      finalWaiter = text => {
        clearTimeout(timeout);
        finalWaiter = null;
        resolve(text);
      };
      try { socket.send('finish'); } catch { closeSocket(); }
    });
  }
  function release() {
    clearTimeout(timer);
    recording = false;
    if (processor) processor.onaudioprocess = null;
    for (const node of [source, processor, mute]) { try { node?.disconnect(); } catch {} }
    stream?.getTracks().forEach(track => track.stop());
    if (context && context.state !== 'closed') context.close().catch(() => {});
  }
  function finish() {
    if (done) return false;
    done = true;
    release();
    closeSocket();
    chunks.length = 0;
    onState('idle');
    return true;
  }
  async function stop() {
    if (done || stopping || !recording) return;
    stopping = true;
    const rate = context.sampleRate;
    release();
    onState('transcribing');
    try {
      const audio = pcm16(chunks, rate);
      if (audio.byteLength < 3200) throw new Error('Запись слишком короткая. Произнесите вопрос.');
      let text = socket?.readyState === 1 ? await finishStream() : '';
      closeSocket();
      chunks.length = 0;
      if (done) return;
      if (!text) {
        const response = await transcribe(audio, abort.signal);
        text = response?.text?.trim();
      }
      if (!text) throw new Error('Речь не распознана. Попробуйте ещё раз.');
      if (finish()) onResult(text);
    } catch (e) {
      if (finish()) onError(e?.message || 'Локальное распознавание не удалось.');
    }
  }
  return {
    async start() {
      if (done) return;
      onState('starting');
      try {
        const Audio = scope.AudioContext || scope.webkitAudioContext;
        context = new Audio();
        await context.resume();
        if (done) return;
        stream = await scope.navigator.mediaDevices.getUserMedia({ audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true }, video: false });
        if (done) { stream.getTracks().forEach(track => track.stop()); return; }
        source = context.createMediaStreamSource(stream);
        processor = context.createScriptProcessor(4096, 1, 1);
        mute = context.createGain(); mute.gain.value = 0;
        processor.onaudioprocess = e => {
          if (!recording) return;
          chunks.push(new Float32Array(e.inputBuffer.getChannelData(0)));
          const now = Date.now();
          if (now - lastFlush >= 250) {
            lastFlush = now;
            flush();
          }
        };
        source.connect(processor); processor.connect(mute); mute.connect(context.destination);
        recording = true;
        openSocket();
        onState('listening');
        timer = setTimeout(stop, 19000);
      } catch (e) {
        if (finish()) onError(e?.name === 'NotAllowedError' ? 'Разрешите доступ к микрофону.' : 'Не удалось включить микрофон. Проверьте устройство и разрешения.');
      }
    },
    stop,
    cancel() { abort.abort(); finish(); },
  };
}
