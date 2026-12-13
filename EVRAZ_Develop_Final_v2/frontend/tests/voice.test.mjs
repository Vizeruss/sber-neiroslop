import { test } from 'node:test';
import assert from 'node:assert/strict';
import { createVoiceSession, speechConstructor } from '../src/lib/voice.mjs';

function fixture() {
  const states = [], results = [], errors = [], partials = [];
  let engine;
  class MockRecognition {
    constructor() { engine = this; }
    start() { this.onstart?.(); }
    abort() { this.aborted = true; this.onend?.(); }
    stop() { this.stopped = true; }
  }
  const session = createVoiceSession(MockRecognition, {
    onState: s => states.push(s), onResult: s => results.push(s), onError: s => errors.push(s), onPartial: s => partials.push(s),
  });
  return { session, engine, states, results, errors, partials };
}
const result = (transcript, isFinal = true) => ({results: [{0: {transcript}, isFinal}]});
test('supports standard and prefixed browser APIs', () => {
  class A {} class B {}
  assert.equal(speechConstructor({SpeechRecognition:A, webkitSpeechRecognition:B}), A);
  assert.equal(speechConstructor({webkitSpeechRecognition:B}), B);
  assert.equal(speechConstructor({}), null);
});
test('Russian interim preview and one final transcript', () => {
  const f = fixture(); f.session.start();
  assert.equal(f.engine.lang, 'ru-RU'); assert.equal(f.engine.continuous, false); assert.equal(f.engine.interimResults, true);
  const handler = f.engine.onresult;
  handler(result('Сколько', false)); assert.deepEqual(f.results, []); assert.deepEqual(f.partials, ['Сколько']);
  handler(result('  Сколько сотрудников в ремонте?  '));
  handler(result('Повторная отправка'));
  assert.deepEqual(f.results, ['Сколько сотрудников в ремонте?']);
  assert.deepEqual(f.states, ['starting','listening','idle']);
  assert.equal(f.engine.aborted, true);
});
test('cancel discards late results', () => {
  const f = fixture(); f.session.start(); const handler = f.engine.onresult;
  f.session.cancel(); handler(result('Вопрос'));
  assert.deepEqual(f.results, []); assert.deepEqual(f.errors, []);
  assert.equal(f.engine.aborted, true);
});
test('permission denied does not submit', () => {
  const f = fixture(); f.session.start(); f.engine.onerror({error:'not-allowed'});
  assert.match(f.errors[0], /Разрешите доступ/); assert.deepEqual(f.results, []);
});
test('network failure does not submit', () => {
  const f = fixture(); f.session.start(); f.engine.onerror({error:'network'});
  assert.match(f.errors[0], /Нет связи/); assert.deepEqual(f.results, []);
});
test('empty or missing speech is not submitted', () => {
  const f = fixture(); f.session.start(); f.engine.onresult(result('  ')); f.engine.onend();
  assert.match(f.errors[0], /Речь не распознана/); assert.deepEqual(f.results, []);
});
test('start failure returns to idle', () => {
  const f = fixture(); f.engine.start = () => { throw Error('unavailable'); }; f.session.start();
  assert.deepEqual(f.states, ['starting','idle']); assert.equal(f.errors.length, 1);
});

test('manual finish waits for final text', () => {
  const f = fixture(); f.session.start();
  f.engine.onresult(result('сколько', false));
  f.session.stop();
  assert.equal(f.engine.stopped, true);
  assert.equal(f.states.at(-1), 'transcribing');
  assert.deepEqual(f.results, []);
  f.engine.onresult(result('сколько сотрудников'));
  assert.deepEqual(f.results, ['сколько сотрудников']);
  assert.equal(f.states.at(-1), 'idle');
});
