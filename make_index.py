# -*- coding: utf-8 -*-
"""ui.html → web/index.html 변환: pywebview 대신 model.json(자동) + /api/live(실시간 버튼)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(HERE, "..", "ui.html"), encoding="utf-8").read()
shim = r"""<script>
// 웹 버전: 자동 갱신은 GitHub 가 5분마다 저장한 model.json, '실시간 업데이트' 버튼은 서울 서버가 대행사 페이지를 즉시 읽는 /api/live
const _MODEL_URL = 'https://raw.githubusercontent.com/theok8318/jeongsi-ratio/main/model.json';
const _getModel = () => fetch('api/model?t=' + Date.now(), {cache: 'no-store'}).then(r => { if (!r.ok) throw new Error('model ' + r.status); return r.json(); }).catch(() => fetch(_MODEL_URL + '?t=' + Date.now(), {cache: 'no-store'}).then(r => { if (!r.ok) throw new Error('raw ' + r.status); return r.json(); })).catch(() => fetch('model.json?t=' + Date.now(), {cache: 'no-store'}).then(r => r.json()));
function _staleNote(M) {
  const age = M.collected_at ? (Date.now() - new Date(M.collected_at)) / 60000 : null;
  if (age != null && age > (M.interval_minutes || 5) * 3) M.stale_note = '자동 수집 지연: 마지막 수집 ' + Math.round(age) + '분 전';
}
function _rank(M) {
  const ks = Object.keys(M.current);
  const byR = ks.filter(k => M.current[k].ratio != null).sort((a, b) => M.current[b].ratio - M.current[a].ratio || M.current[b].applicants - M.current[a].applicants);
  byR.forEach((k, i) => M.current[k].rank = i + 1);
  const byA = ks.filter(k => M.current[k].applicants != null).sort((a, b) => M.current[b].applicants - M.current[a].applicants);
  byA.forEach((k, i) => M.current[k].rank_applicants = i + 1);
}
async function _live() {
  const M = await _getModel(); M._tried = Date.now(); _staleNote(M);
  let L = null;
  try { L = await fetch('api/live?t=' + Date.now(), {cache: 'no-store'}).then(r => r.json()); } catch (e) { L = null; }
  if (!L || !L.univs) { M.live_error = '실시간 조회 실패 (저장된 값 표시)'; return M; }
  const pts = [];
  for (const k of Object.keys(L.univs)) {
    const v = L.univs[k], c = M.current[k]; if (!c) continue;
    if (!v.ok) { c.ok = false; c.stale = true; c.error = v.error; continue; }
    const diff = (v.applicants != null && c.applicants != null) ? v.applicants - c.applicants : 0;
    Object.assign(c, {ok: true, stale: false, error: null, quota: v.quota, applicants: v.applicants, ratio: v.ratio, page_ts: v.page_ts, types: v.types, notes: v.notes, collected_at: L.collected_at, source: 'live'});
    if (c.delta_cut) c.delta_cut.value += diff;
    if (c.delta_1h != null) c.delta_1h += diff;
    if (c.vs_prev && c.vs_prev.basis && c.vs_prev.basis.indexOf('현재') === 0) { c.vs_prev.this_applicants = v.applicants; c.vs_prev.diff = v.applicants - c.vs_prev.prev_applicants; c.vs_prev.pct = c.vs_prev.prev_applicants ? Math.round((v.applicants / c.vs_prev.prev_applicants - 1) * 1000) / 10 : null; }
    const valid = (v.units || []).filter(x => x.quota != null && x.applicants != null), under = valid.filter(x => x.applicants < x.quota);
    c.units_total = valid.length; c.units_under = under.length; c.units_under_list = under.sort((a, b) => (a.applicants / a.quota) - (b.applicants / b.quota)); c.units = v.units;
    if (v.page_ts) pts.push(v.page_ts);
  }
  _rank(M);
  M.collected_at = L.collected_at; M.ok_count = Object.values(M.current).filter(c => c.ok).length;
  if (pts.length) { pts.sort(); M.page_ts_range = [pts[0], pts[pts.length - 1]]; }
  M.app_version = 'web · 실시간 조회 (서울 서버 경유)';
  return M;
}
window.pywebview = { api: {
  get_model: () => _getModel().then(M => { _staleNote(M); return M; }),
  refresh: _live,
  open_url: u => { window.open(u, '_blank'); return Promise.resolve(true); },
  log_js: () => Promise.resolve(true),
  open_log: () => Promise.resolve(true),
}};
window.addEventListener('DOMContentLoaded', () => {
  ['btnXlsx','btnExport','btnImport'].forEach(id => { const b = document.getElementById(id); if (b) b.style.display = 'none'; });
  const st = document.createElement('style'); st.textContent = '.grid-tbl td.edit{cursor:default} .grid-tbl td.edit:hover{outline:none}'
    + ' .status{flex-wrap:wrap;white-space:normal;word-break:normal;overflow-wrap:anywhere} .status span{white-space:normal} .card,.tiles{max-width:100%} .card{overflow-x:auto} #daily .grid-tbl{min-width:1100px} #trend svg{min-width:900px} #bars svg{min-width:560px} #types table,#under table{min-width:520px}'
    + ' @media (max-width:640px){.status{display:block;white-space:normal;line-height:1.5;overflow-wrap:anywhere;word-break:normal;max-width:calc(100vw - 24px);padding-right:6px;box-sizing:border-box} html,body{overflow-x:hidden} .status span{display:inline;white-space:normal} .wrap{padding:12px 10px} .tiles{grid-template-columns:1fr} .top{flex-direction:column} .actions{justify-content:flex-start} .top h1{font-size:19px} .tile .hero{font-size:30px}}';
  st.textContent += ' @media (max-width:640px){.card h2 .hint::after{content:" · 옆으로 밀어 보기 →"} #daily::before{content:"표가 넓습니다. 옆으로 밀어 보세요 →";display:block;font-size:11px;color:#8B95A3;margin-bottom:4px}}';
  document.head.appendChild(st);
  // 휴대폰: 툴팁이 있는 요소를 탭하면 설명 표시, 다시 탭하면 숨김
  document.addEventListener('click', e => {
    const tip = document.getElementById('tip'); if (!tip) return;
    const t = e.target.closest('[data-tip]');
    if (!t) { tip.style.display = 'none'; return; }
    if (tip.style.display === 'block' && tip.dataset.for === t.getAttribute('data-tip')) { tip.style.display = 'none'; return; }
    tip.textContent = t.getAttribute('data-tip'); tip.dataset.for = t.getAttribute('data-tip'); tip.style.display = 'block';
    tip.style.left = Math.max(8, Math.min(e.clientX + 8, window.innerWidth - tip.offsetWidth - 8)) + 'px';
    tip.style.top = Math.min(e.clientY + 12, window.innerHeight - tip.offsetHeight - 8) + 'px';
  }, true);
  setTimeout(() => window.dispatchEvent(new Event('pywebviewready')), 50);
});
</script>
"""
marker = "<script>\n(function(){"
assert marker in s
s = s.replace(marker, shim + marker, 1)
s = s.replace("$('#daily').querySelectorAll('[data-edit]').forEach(td => td.onclick = () => { const [k, d] = td.dataset.edit.split('|'); openModal(k, d); });", "")
s = s.replace("$('#btnRefresh').textContent = on ? '갱신 중…' : '실시간 업데이트';", "$('#btnRefresh').textContent = on ? '대행사 페이지 읽는 중…' : '실시간 업데이트';")
old = "setStatus((fails.length ? '수집 실패: ' + fails.join(', ') + ' (이전 값 유지)' : '갱신 완료 ' + mdhm(M.collected_at)) + (M.published ? ' · ' + M.published : ''), fails.length > 0 || (M.published || '').indexOf('실패') >= 0);"
new = "setStatus(M.live_error ? M.live_error + ' · 5분 뒤 다시 시도합니다' : (fails.length ? '실시간 조회 실패: ' + fails.join(', ') + ' (이전 값 표시) · 나머지는 ' + mdhm(M.collected_at) + ' 기준' : '실시간 조회 완료 ' + mdhm(M.collected_at) + (window.innerWidth > 700 ? ' · 서울 서버가 8개 대학 페이지를 즉시 읽어옴 (부담을 줄이려 1분에 한 번만 새로 읽음, 페이지 자체는 5~10분 단위 갱신)' : ' · 1분에 한 번 새로 읽음')), fails.length > 0 || !!M.live_error);"
assert old in s
s = s.replace(old, new)
s = s.replace('기록·로그 위치: 실행파일 옆 data 폴더 (<a href="#" id="openLog" style="color:#B0B8C4">app.log 열기</a>)', "자동 갱신 5분(GitHub) · 실시간 업데이트 버튼은 서울 서버가 대행사 페이지를 즉시 조회")
s = s.replace(" · 빈 칸은 클릭해서 직접 입력", "")
s = s.replace("(ed ? '클릭해서 직접 입력' : '')", "''").replace("(ed ? ' data-tip=\"클릭해서 직접 입력\"' : '')", "''")
s = s.replace("자동 갱신 5분(GitHub) · 실시간 업데이트 버튼은 서울 서버가 대행사 페이지를 즉시 조회", "5분마다 자동 수집 · 실시간 업데이트 버튼은 서울 서버가 대행사 페이지를 즉시 조회 · 이 페이지는 내부 참고용 비공식 자료이며 공식 경쟁률은 각 대학 입학처 발표 기준입니다")
s = s.replace("M.app_version = 'web · 실시간 조회 (서울 서버 경유)';", "M.app_version = '웹 버전';")
open(os.path.join(HERE, "index.html"), "w", encoding="utf-8").write(s)
print("index.html", len(s))
