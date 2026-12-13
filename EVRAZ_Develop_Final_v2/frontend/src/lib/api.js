export const activeRole = () => sessionStorage.getItem('evraz-profile') || 'hr_director';
export function authHeaders(original) {
  const headers = new Headers(original || {});
  headers.set('X-Evraz-Profile', activeRole());
  const token = sessionStorage.getItem(`evraz-token-${activeRole()}`);
  if (token) headers.set('Authorization', `Bearer ${token}`);
  return headers;
}
export function switchProfile(role) {
  sessionStorage.setItem('evraz-profile', role);
  location.reload();
}
export async function api(url, options = {}) {
  const started=performance.now();
  const response = await fetch(url, { ...options, headers: authHeaders(options.headers), cache:'no-store' });
  if (!response.ok) {
    let detail;
    try { detail = (await response.json()).detail; } catch {}
    const error = new Error(typeof detail==='string'? detail : `Ошибка API ${response.status}`);
    error.status = response.status;
    error.detail = typeof detail==='string'?detail:null;
    throw error;
  }
  if (response.status === 204) return null;
  const body=await response.json();
  if(body?.usage_id && (url==="/ask" || url==="/refresh" || url.endsWith("/run"))) {
    fetch(`/usage/${body.usage_id}/latency`,{method:"POST",headers:authHeaders({"Content-Type":"application/json"}),body:JSON.stringify({seconds:Math.max((performance.now()-started)/1000,0.001)})}).catch(()=>{});
  }
  return body;
}
export function getRequestError(error) {
  if(error.detail)return error.detail;
  if (error.status === 401) return 'Требуется токен профиля.';
  if (error.status === 403) return 'Данные недоступны для текущего профиля.';
  if (error.status === 422) return 'Запрос отклонён. Уточните вопрос.';
  if (error.status === 429) return 'Слишком много запросов. Повторите через минуту.';
  return 'Не удалось выполнить запрос. Проверьте соединение и повторите.';
}
