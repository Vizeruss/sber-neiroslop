import { activeRole } from './api.js';
export const STORAGE_KEY = 'evraz-v3:' + activeRole();
export const uid = () => crypto.randomUUID();
export function createInitialState() {
  let saved={};
  try {saved=JSON.parse(localStorage.getItem(STORAGE_KEY)||'{}');} catch {}
  return {reports:[],pins:[],pinIds:Array.isArray(saved.pins)?saved.pins:[],chats:[],currentId:null,lastDialogId:typeof saved.current==='string'?saved.current:null};
}
export function saveState(state) {
  const current=state.chats.find(chat=>chat.id===state.currentId);
  try {localStorage.setItem(STORAGE_KEY,JSON.stringify({pins:state.pins.map(r=>r.usage_id).filter(Boolean),current:current&&!current.draft?current.id:null}));} catch {}
}
