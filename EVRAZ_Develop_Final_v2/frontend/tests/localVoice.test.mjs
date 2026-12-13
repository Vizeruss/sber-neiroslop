import {test} from 'node:test';
import assert from 'node:assert/strict';
import {pcm16, prefersLocalVoice, localVoiceAvailable, createLocalVoiceSession} from '../src/lib/localVoice.mjs';

test('Yandex uses local mode, Chrome keeps browser engine',()=>{
  const SpeechRecognition=class {};
  assert.equal(prefersLocalVoice({navigator:{userAgent:'Chrome/140 YaBrowser/26'},SpeechRecognition}),true);
  assert.equal(prefersLocalVoice({navigator:{userAgent:'Chrome/140'},SpeechRecognition}),false);
  assert.equal(prefersLocalVoice({}),true);
  assert.equal(localVoiceAvailable({}),false);
});
test('48k samples become 16k signed LE PCM; clamped',()=>{
  const b=pcm16([Float32Array.from([-2,-2,-2,0,0,0,2,2,2])],48000);
  const v=new DataView(b); assert.equal(b.byteLength,6);
  assert.deepEqual([0,2,4].map(i=>v.getInt16(i,true)),[-32768,0,32767]);
});
function fixture(transcribe=async()=>({text:'сколько сотрудников'}), extraScope={}) {
  const states=[],results=[],errors=[],partials=[]; let processor; let stopped=0;
  const node=()=>({connect(){},disconnect(){}});
  class Audio {
    sampleRate=48000; state='running'; destination={};
    async resume(){} async close(){this.state='closed';}
    createMediaStreamSource(){return node();}
    createScriptProcessor(){processor=node();return processor;}
    createGain(){return {...node(),gain:{value:1}};}
  }
  const scope={...extraScope,AudioContext:Audio,navigator:{mediaDevices:{getUserMedia:async()=>({getTracks:()=>[{stop(){stopped++;}}]})}}};
  const session=createLocalVoiceSession({onState:s=>states.push(s),onResult:s=>results.push(s),onError:s=>errors.push(s),onPartial:s=>partials.push(s),transcribe},scope);
  return {session,states,results,errors,partials,feed:()=>processor.onaudioprocess({inputBuffer:{getChannelData:()=>new Float32Array(9600).fill(0.1)}}),stopped:()=>stopped};
}
test('record, stop, transcribe and submit once',async()=>{
  let calls=0; const f=fixture(async(audio)=>{calls++;assert.equal(audio.byteLength,6400);return {text:'  сколько сотрудников  '};});
  await f.session.start(); f.feed(); await f.session.stop(); await f.session.stop();
  assert.equal(calls,1); assert.deepEqual(f.results,['сколько сотрудников']); assert.deepEqual(f.states,['starting','listening','transcribing','idle']); assert.ok(f.stopped());
});
test('cancellation discards in-flight transcription',async()=>{
  let complete; const f=fixture(()=>new Promise(r=>{complete=r;})); await f.session.start(); f.feed(); const pending=f.session.stop(); f.session.cancel(); complete({text:'late'}); await pending; assert.deepEqual(f.results,[]); assert.deepEqual(f.errors,[]);
});
test('empty recording does not call backend',async()=>{
  const f=fixture(()=>{throw Error('must not call');}); await f.session.start(); await f.session.stop(); assert.match(f.errors[0],/короткая/); assert.deepEqual(f.results,[]);
});

function fakeSocket(mode='ok') {
  let ws;
  class WebSocket {
    readyState=0; bufferedAmount=0; sent=[];
    constructor(url){this.url=url;ws=this;}
    open(){this.readyState=1;this.onopen?.();}
    close(){this.readyState=3;}
    receive(value){this.onmessage?.({data:JSON.stringify(value)});}
    send(data){
      this.sent.push(data);
      if(data instanceof ArrayBuffer) this.receive({type:'partial',text:'сколько'});
      if(data==='finish') {
        if(mode==='ok') this.receive({type:'final',text:'сколько сотрудников в ремонте'});
        if(mode==='fail') {this.readyState=3;this.onclose?.();}
      }
    }
  }
  return {scope:{WebSocket,location:{protocol:'http:',host:'127.0.0.1:5173'}},socket:()=>ws};
}
test('live local partials and final without batch fallback',async()=>{
  const w=fakeSocket(); let batch=0;
  const f=fixture(async()=>{batch++;return {text:'fallback'};},w.scope);
  await f.session.start(); w.socket().open(); f.feed();
  assert.deepEqual(f.partials,['сколько']); assert.deepEqual(f.results,[]);
  assert.match(w.socket().url,/ws:\/\/127\.0\.0\.1:5173\/voice\/stream/);
  assert.deepEqual(JSON.parse(w.socket().sent[0]),{role:'hr_director',token:''});
  await f.session.stop();
  assert.equal(batch,0); assert.deepEqual(f.results,['сколько сотрудников в ремонте']);
  assert.equal(w.socket().sent.filter(x=>x instanceof ArrayBuffer).reduce((n,x)=>n+x.byteLength,0),6400);
  assert.equal(w.socket().readyState,3);
});
test('stream failure keeps audio for batch fallback',async()=>{
  const w=fakeSocket('fail');let batch=0;
  const f=fixture(async audio=>{batch++;assert.equal(audio.byteLength,6400);return {text:'резервный результат'};},w.scope);
  await f.session.start();w.socket().open();f.feed();await f.session.stop();
  assert.equal(batch,1);assert.deepEqual(f.results,['резервный результат']);assert.deepEqual(f.errors,[]);
});
test('cancel while waiting for stream final never sends batch',async()=>{
  const w=fakeSocket('pending');let batch=0;
  const f=fixture(async()=>{batch++;return {text:'late'};},w.scope);
  await f.session.start();w.socket().open();f.feed();
  const pending=f.session.stop();f.session.cancel();await pending;
  assert.equal(batch,0);assert.deepEqual(f.results,[]);assert.deepEqual(f.errors,[]);
});
