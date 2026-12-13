import { authHeaders } from './api.js';
import { toast } from '../ui/index.js';
function downloadBlob(filename,blob){
  const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=filename;document.body.appendChild(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
function filename(report,ext){return `${(report?.title||'Отчёт').replace(/[<>:"/\\|?*\u0000-\u001F]/g,'').replace(/\s+/g,'_').slice(0,80)||'Отчёт'}.${ext}`;}
export async function downloadExport(url,report,ext){
  try{const response=await fetch(url,{headers:authHeaders(),cache:'no-store'});if(!response.ok)throw Error('Отчёт недоступен');downloadBlob(filename(report,ext),await response.blob());}
  catch(e){toast.error({title:'Не удалось выгрузить отчёт',description:e.message});}
}
export function exportReportCsv(report){return downloadExport(`/reports/${report.usage_id}/export/csv`,report,'csv');}
export function exportReportExcel(report){return downloadExport(`/reports/${report.usage_id}/export/xlsx`,report,'xlsx');}
