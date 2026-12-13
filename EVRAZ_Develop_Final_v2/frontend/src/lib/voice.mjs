// A single utterance, using the browser's speech service (not GigaChat).
export function speechConstructor(scope = globalThis) {
  return scope.SpeechRecognition || scope.webkitSpeechRecognition || null;
}

const errors = {
  'not-allowed': 'Разрешите доступ к микрофону в браузере и попробуйте снова.',
  'service-not-allowed': 'Сервис распознавания недоступен. Попробуйте Google Chrome.',
  'audio-capture': 'Микрофон недоступен. Проверьте подключение и разрешения.',
  'no-speech': 'Речь не распознана. Попробуйте произнести вопрос ещё раз.',
  network: 'Нет связи с сервисом распознавания. Проверьте интернет или введите вопрос вручную.',
  'language-not-supported': 'Русский язык не поддерживается этим сервисом.',
  aborted: 'Распознавание отменено.',
};

export function createVoiceSession(Recognition, { onState, onResult, onError, onPartial = () => {} }) {
  const recognition = new Recognition();
  recognition.lang = 'ru-RU';
  recognition.continuous = false;
  recognition.interimResults = true;
  recognition.maxAlternatives = 1;
  let done = false;
  let timeout;
  const finish = () => {
    if (done) return false;
    done = true;
    clearTimeout(timeout);
    recognition.onstart = recognition.onresult = recognition.onerror = recognition.onend = null;
    onState('idle');
    return true;
  };
  const abort = () => { try { recognition.abort(); } catch { /* already stopped */ } };
  recognition.onstart = () => { if (!done) onState('listening'); };
  recognition.onresult = (event) => {
    if (done) return;
    const all = Array.from(event.results);
    onPartial(all.map(result => result[0]?.transcript || '').join(' ').trim());
    const text = all.filter(result => result.isFinal)
      .map(result => result[0]?.transcript || '').join(' ').trim();
    if (!text || !finish()) return;
    abort();
    onResult(text);
  };
  recognition.onerror = (event) => {
    if (!finish()) return;
    abort();
    onError(errors[event.error] || 'Не удалось распознать речь. Введите вопрос вручную.', event.error);
  };
  recognition.onend = () => {
    if (finish()) onError(errors['no-speech']);
  };
  return {
    start() {
      if (done) return;
      onState('starting');
      timeout = setTimeout(() => {
        if (finish()) { abort(); onError('Время ожидания речи истекло. Попробуйте снова.'); }
      }, 30000);
      try { recognition.start(); }
      catch { if (finish()) { abort(); onError('Не удалось запустить микрофон. Проверьте разрешения браузера.'); } }
    },
    stop() {
      if (done) return;
      onState('transcribing');
      try { recognition.stop(); }
      catch { if (finish()) { abort(); onError('Не удалось завершить запись.'); } }
    },
    cancel() { if (finish()) abort(); },
  };
}
