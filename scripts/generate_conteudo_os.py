#!/usr/bin/env python3
"""Generate the current local conteudo_os dashboard."""

from __future__ import annotations

import os
import sys
import tempfile
from collections import Counter
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.conteudo_os_data import (
    ACTIVE_DASHBOARD_STATUSES,
    DashboardData,
    DashboardInputError,
    DashboardTopic,
    collect_dashboard_data,
    dashboard_artifact_relative_path,
    dashboard_backlog_relative_path,
    topic_openable_paths,
)
from scripts.generate_topics_html import PILLAR_LABELS, _card, _esc


STATUS_ORDER = list(ACTIVE_DASHBOARD_STATUSES)
STATUS_LABELS = {
    "candidate": "Candidatos",
    "ready_for_research": "Prontos para pesquisa",
    "researched": "Pesquisados",
    "drafted": "Drafts em revisão",
}


def _relative_href(target: Path, root: Path) -> str | None:
    relative_path = dashboard_artifact_relative_path(target, root)
    if relative_path is None:
        return None
    page_dir = root / "research/topics"
    relative = Path(os.path.relpath(root / relative_path, page_dir.resolve())).as_posix()
    return quote(relative, safe="/.")


def _topic_search_text(topic: DashboardTopic) -> str:
    raw = topic.raw
    values = [raw.get("id", ""), raw.get("title", ""), raw.get("status", ""),
              raw.get("possible_thesis", ""), raw.get("central_question", ""),
              raw.get("author_connection", ""), raw.get("novelty", {}),
              raw.get("diversity_gate", {}), raw.get("diversity_score", {})]
    values.extend(raw.get("pillars") or [])
    values.extend(signal.raw.get("title", "") for signal in topic.signals)
    values.extend(topic.artifact_issues)
    return " ".join(str(value) for value in values).lower()


def _topic_card(topic: DashboardTopic, data: DashboardData, root: Path) -> str:
    raw = topic.raw
    signal_map = {signal_id: value.raw for signal_id, value in data.all_signals.items()}
    signal_files = sorted({signal.signal_file for signal in topic.signals})
    signal_hrefs = [_relative_href(path, root) for path in signal_files]
    artifact_links: list[tuple[str, str | None]] = []
    if topic.brief_file:
        artifact_links.append(("brief", _relative_href(topic.brief_file, root)))
    if topic.draft_file:
        artifact_links.append(("draft", _relative_href(topic.draft_file, root)))
    artifact_links.append(("backlog", _relative_href(root / "content/backlog.md", root)))
    open_paths = {
        _relative_href(root / relative_path, root): relative_path
        for relative_path in topic_openable_paths(topic, root)
    }
    card = _card(
        raw,
        signal_map,
        _relative_href(topic.topic_file, root),
        signal_hrefs,
        artifact_links=artifact_links,
        searchable_text=_topic_search_text(topic),
        copy_id_button=True,
        open_paths=open_paths,
    )
    issues = "".join(f'<li>{_esc(issue)}</li>' for issue in topic.artifact_issues)
    if issues:
        marker = '<div class="links">'
        issue_block = f'<div class="artifact-issues"><b>Inconsistência de artefatos</b><ul>{issues}</ul></div>'
        card = card.replace(marker, issue_block + marker)
    return card


def _unassigned_signal(signal, root: Path) -> str:
    raw = signal.raw
    source = raw.get("source") or {}
    title = raw.get("title", "")
    sid = raw.get("id", "")
    publisher = source.get("publisher") or source.get("type") or ""
    url = source.get("url", "")
    source_link = (
        f'<a href="{_esc(url)}" target="_blank" rel="noopener">{_esc(publisher)}</a>'
        if url else _esc(publisher)
    )
    signal_path = dashboard_artifact_relative_path(signal.signal_file, root)
    signal_link = (
        f'<button type="button" class="artifact-open-button" '
        f'data-open-path="{_esc(signal_path)}">signals yaml</button>'
        if signal_path is not None
        else '<span class="artifact-unavailable">signals yaml indisponível</span>'
    )
    return f'''<article class="signal-item" data-status="unassigned" data-pillar="" data-search="{_esc(f"{sid} {title} {publisher}".lower())}">
      <code>{_esc(sid)}</code><div><b>{_esc(title)}</b><small>{source_link} · {_esc(signal.signal_file.name)}</small></div>
      {signal_link}
    </article>'''


def build_conteudo_os_html(data: DashboardData, root: Path) -> str:
    root = Path(root).resolve()
    included = [topic for topic in data.topics if topic.raw.get("status") in STATUS_ORDER]
    counts = Counter(topic.raw.get("status") for topic in included)
    cards_by_status = {
        status: "\n".join(_topic_card(topic, data, root) for topic in included if topic.raw.get("status") == status)
        for status in STATUS_ORDER
    }
    sections = []
    for status in STATUS_ORDER:
        cards = cards_by_status[status]
        if cards:
            sections.append(
                f'<section class="status-section" data-section-status="{_esc(status)}">'
                f'<h2>{_esc(STATUS_LABELS[status])} <span>{counts[status]}</span></h2>{cards}</section>'
            )
    signal_cards = "\n".join(_unassigned_signal(signal, root) for signal in data.unassigned_signals)
    if not signal_cards:
        signal_cards = '<div class="note">Todos os signals ativos já estão vinculados a topics.</div>'
    generated = data.generated_at.astimezone().strftime("%Y-%m-%d %H:%M %Z")
    pillar_options = sorted({str(pillar) for topic in included for pillar in topic.raw.get("pillars", [])})
    options = "".join(f'<option value="{_esc(pillar)}">{_esc(PILLAR_LABELS.get(pillar, pillar))}</option>' for pillar in pillar_options)
    backlog_relative = dashboard_backlog_relative_path(root)
    backlog_href = _relative_href(root / backlog_relative, root) if backlog_relative else None
    backlog_link = (
        f'<button type="button" class="artifact-open-button" '
        f'data-open-path="{_esc(backlog_relative)}">content/backlog.md</button>'
        if backlog_href is not None and backlog_relative is not None
        else '<span class="artifact-unavailable">content/backlog.md indisponível</span>'
    )
    return f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<script>if(location.protocol==='file:'){{location.replace('http://127.0.0.1:8766/');}}</script>
<title>conteudo_os — painel operacional</title>
<style>
:root{{--bg:#0f1115;--panel:#171a21;--panel2:#1d2129;--line:#2a2f3a;--txt:#e6e9ef;--dim:#9aa3b2;--accent:#6ea8fe;--ok:#4ade80;--warn:#fbbf24;--bad:#f87171}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--txt);font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif}}
header.page{{padding:28px 32px 20px;border-bottom:1px solid var(--line)}} h1{{margin:0 0 6px;font-size:22px}} .sub{{color:var(--dim);font-size:13px}} a{{color:var(--accent);text-decoration:none}} a:hover{{text-decoration:underline}}
main{{padding:22px 32px 60px;max-width:1200px}} h2{{font-size:14px;text-transform:uppercase;letter-spacing:.06em;color:var(--dim);margin:30px 0 12px;font-weight:600}} h2 span{{color:var(--accent)}}
.overview{{display:flex;gap:8px;flex-wrap:wrap;margin-top:14px}} .count{{background:var(--panel2);border:1px solid var(--line);padding:7px 11px;border-radius:8px;font-size:12px;color:var(--dim)}}
.controls{{display:flex;gap:10px;flex-wrap:wrap;margin:18px 0}} .controls input,.controls select{{background:var(--panel);color:var(--txt);border:1px solid var(--line);border-radius:7px;padding:9px 11px;font:inherit}} .controls input{{flex:1;min-width:220px}}
.card{{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:18px 20px;margin-bottom:14px}} .card.ready{{border-left:3px solid var(--ok)}} .card.cand{{border-left:3px solid var(--warn);opacity:.9}} .card.blocked{{border-left:3px solid var(--bad);opacity:.9}} .card.researched{{border-left:3px solid var(--accent)}} .card.drafted{{border-left:3px solid #c084fc}}
 .card-head{{display:flex;gap:16px;align-items:flex-start}} .score{{font-size:26px;font-weight:700;min-width:62px;color:var(--accent)}} .head-main{{flex:1;min-width:0}} .head-main h3{{margin:0 0 6px;font-size:17px}} .ids{{display:flex;gap:7px;align-items:center;flex-wrap:wrap}} .topic-id{{font:13px ui-monospace,monospace;color:var(--accent);background:var(--panel2);border:1px solid var(--line);padding:2px 8px;border-radius:6px}}
 .copy-id{{display:inline-flex;align-items:center;justify-content:center;width:26px;height:26px;padding:4px;color:var(--dim);background:var(--panel2);border:1px solid var(--line);border-radius:6px;cursor:pointer}} .copy-id:hover{{color:var(--txt);border-color:var(--accent)}} .copy-id:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}} .copy-id svg{{width:16px;height:16px;fill:none;stroke:currentColor;stroke-width:1.5;stroke-linecap:round;stroke-linejoin:round}}
.status{{font-size:11px;padding:2px 8px;border-radius:999px;border:1px solid var(--line);color:var(--dim)}} .pillars{{margin:12px 0 0;display:flex;gap:6px;flex-wrap:wrap}} .pill{{font-size:11px;padding:2px 8px;border-radius:999px;background:var(--panel2);border:1px solid var(--line);color:var(--dim)}} .thesis{{margin:12px 0 0;color:#cfd6e2}} .q{{margin:8px 0 0;color:var(--dim);font-style:italic}}
.nov{{margin:12px 0 0;display:flex;gap:10px;align-items:center;flex-wrap:wrap}} .verdict{{font-size:11px;font-weight:600;padding:2px 9px;border-radius:999px}} .verdict.new{{background:#14351f;color:var(--ok)}} .verdict.revisited{{background:#3a2f14;color:var(--warn)}} .verdict.duplicate,.verdict.missing{{background:#3a1a1a;color:var(--bad)}} .vs,.delta{{font-size:12px;color:var(--dim)}} .diversity-gate{{margin-top:10px;padding:9px 11px;border:1px solid var(--line);border-radius:8px;background:var(--panel2);color:var(--dim);font-size:12.5px}} .bars{{margin-top:14px;display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:6px 16px;font-size:12px;color:var(--dim)}} .bar{{display:flex;align-items:center;gap:8px}} .bar span:first-child{{width:82px}} .track{{flex:1;height:5px;background:var(--panel2);border-radius:3px;overflow:hidden}} .fill{{height:100%;background:var(--accent)}}
.meta{{margin-top:14px;padding-top:12px;border-top:1px solid var(--line);display:flex;gap:18px;flex-wrap:wrap;font-size:12.5px;color:var(--dim)}} .origin{{margin-top:12px;border-top:1px solid var(--line);padding-top:10px}} .origin summary{{cursor:pointer;font-size:12.5px;color:var(--dim);text-transform:uppercase}} .src-list{{list-style:none;margin:10px 0 0;padding:0}} .src{{display:flex;gap:10px;padding:8px 0;border-bottom:1px dashed var(--line)}} .src code{{font:11.5px ui-monospace,monospace;color:var(--dim);min-width:150px}} .src-body{{flex:1}} .src-title{{font-size:13.5px}} .src-meta,.src-empty{{font-size:12px;color:var(--dim)}} .links{{margin-top:12px;display:flex;gap:14px;flex-wrap:wrap;font-size:12.5px}} .artifact-issues{{margin-top:12px;padding:9px 11px;border:1px solid #5f2f2f;color:var(--bad);border-radius:8px;font-size:12px}} .artifact-issues ul{{margin:3px 0 0;padding-left:20px}}
 .artifact-open-button{{border:0;padding:0;background:transparent;color:var(--accent);font:inherit;cursor:pointer}} .artifact-open-button:hover{{text-decoration:underline}} .artifact-open-button:disabled{{opacity:.6;cursor:wait}} .artifact-open-button:focus-visible{{outline:2px solid var(--accent);outline-offset:3px}}
.signal-item{{display:flex;gap:12px;align-items:center;background:var(--panel);border:1px solid var(--line);border-radius:9px;padding:12px;margin-bottom:8px}} .signal-item code{{min-width:160px;color:var(--dim)}} .signal-item div{{flex:1}} .signal-item small{{display:block;color:var(--dim)}} .note{{background:var(--panel2);border:1px solid var(--line);border-radius:10px;padding:14px 16px;color:var(--dim);font-size:13px}}
 .action-notice{{position:fixed;right:20px;bottom:20px;z-index:5;display:flex;align-items:flex-start;gap:12px;max-width:min(420px,calc(100vw - 32px));padding:10px 14px;background:var(--panel2);border:1px solid var(--line);border-radius:8px;color:var(--txt);box-shadow:0 8px 24px #0006;font-size:13px}} .action-notice:not(.visible){{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;clip-path:inset(50%);white-space:nowrap;border:0}} .notice-dismiss{{border:0;padding:0 2px;background:transparent;color:var(--dim);font:inherit;font-size:18px;line-height:1;cursor:pointer}} .notice-dismiss:hover{{color:var(--txt)}} .notice-dismiss:focus-visible{{outline:2px solid var(--accent);outline-offset:2px}}
@media(max-width:650px){{header.page,main{{padding-left:16px;padding-right:16px}}.signal-item{{align-items:flex-start;flex-wrap:wrap}}.signal-item code{{min-width:100%}}}}
</style></head><body>
<header class="page"><h1>conteudo_os — painel operacional</h1><div class="sub">Atualizado em {_esc(generated)} · Trabalho ativo até drafted · {backlog_link}</div>
<div class="overview">{''.join(f'<span class="count">{_esc(STATUS_LABELS[s])}: <b>{counts[s]}</b></span>' for s in STATUS_ORDER)}</div></header>
<main><div class="controls"><input id="searchInput" type="search" placeholder="Buscar em topics e signals…" aria-label="Buscar"><select id="statusFilter" aria-label="Filtrar por status"><option value="">Todos os status</option>{''.join(f'<option value="{s}">{_esc(STATUS_LABELS[s])}</option>' for s in STATUS_ORDER)}<option value="unassigned">Signals sem topic</option></select><select id="pillarFilter" aria-label="Filtrar por pilar"><option value="">Todos os pilares</option>{options}</select></div>
{''.join(sections)}<section id="unassigned-section"><h2>Signals descobertos / por agrupar <span>{len(data.unassigned_signals)}</span></h2>{signal_cards}</section></main>
 <div id="actionNotice" class="action-notice"><span id="actionNoticeText" role="status" aria-live="polite" aria-atomic="true"></span><button id="actionNoticeDismiss" class="notice-dismiss" type="button" aria-label="Fechar notificação" hidden>×</button></div>
<script>
(() => {{
  const search=document.getElementById('searchInput'), status=document.getElementById('statusFilter'), pillar=document.getElementById('pillarFilter');
  const notice=document.getElementById('actionNotice'),noticeText=document.getElementById('actionNoticeText'),noticeDismiss=document.getElementById('actionNoticeDismiss');
  let noticeTimer;
  const clearNotice=()=>{{window.clearTimeout(noticeTimer);noticeText.textContent='';notice.classList.remove('visible');noticeDismiss.hidden=true;}};
  const showNotice=(message,persistent=false)=>{{window.clearTimeout(noticeTimer);noticeText.textContent=message;notice.classList.add('visible');noticeDismiss.hidden=false;if(!persistent)noticeTimer=window.setTimeout(clearNotice,2600);}};
  noticeDismiss.addEventListener('click',clearNotice);
  const apply=()=>{{const q=search.value.trim().toLowerCase();const s=status.value;const p=pillar.value;
  document.querySelectorAll('.card,.signal-item').forEach(el=>{{const es=el.dataset.status||'';const ep=(el.dataset.pillar||'').split(',').filter(Boolean);const text=el.dataset.search||'';el.hidden=!!((q&&!text.includes(q))||(s&&es!==s)||(p&&!ep.includes(p)));}});
  document.querySelectorAll('.status-section').forEach(section=>{{section.hidden=!section.querySelector('.card:not([hidden])');}});
  document.getElementById('unassigned-section').hidden=!document.querySelector('.signal-item:not([hidden])')&&status.value!=='unassigned';
  }}; [search,status,pillar].forEach(el=>el.addEventListener('input',apply));[status,pillar].forEach(el=>el.addEventListener('change',apply));
  const fallbackCopy=(text,button)=>{{const field=document.createElement('textarea');field.value=text;field.setAttribute('readonly','');field.style.position='fixed';field.style.opacity='0';try{{document.body.appendChild(field);field.select();if(!document.execCommand('copy'))throw new Error('clipboard unavailable');}}finally{{field.remove();button.focus();}}}};
   document.querySelectorAll('.copy-id').forEach(button=>button.addEventListener('click',async()=>{{const id=button.dataset.copyId||'';try{{if(navigator.clipboard&&navigator.clipboard.writeText){{try{{await navigator.clipboard.writeText(id);}}catch{{fallbackCopy(id,button);}}}}else{{fallbackCopy(id,button);}}showNotice('ID copiado: '+id);}}catch{{showNotice('Não foi possível copiar o ID.',true);}}}}));
  document.querySelectorAll('.artifact-open-button').forEach(button=>button.addEventListener('click',async()=>{{const path=button.dataset.openPath||'';const inOrca=navigator.userAgent.includes('Electron/');button.disabled=true;showNotice(inOrca?'Abrindo no Orca…':'Abrindo no aplicativo padrão…',true);try{{const response=await fetch('/api/open',{{method:'POST',headers:{{'Content-Type':'application/json'}},body:JSON.stringify({{path}})}});if(!response.ok)throw new Error('open request failed');showNotice(inOrca?'Solicitação de abertura enviada ao Orca.':'Solicitação de abertura enviada ao aplicativo padrão.');}}catch{{showNotice('Não foi possível abrir. Abra o painel em http://127.0.0.1:8766/ e tente novamente.',true);}}finally{{button.disabled=false;}}}}));
}})();
</script></body></html>'''


def generate_dashboard(root: Path = ROOT) -> Path:
    root = Path(root).resolve()
    data = collect_dashboard_data(root)
    page = build_conteudo_os_html(data, root)
    destination = root / "research/topics/conteudo_os.html"
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=destination.parent,
            prefix=".conteudo_os.", suffix=".tmp", delete=False,
        ) as stream:
            temporary = Path(stream.name)
            stream.write(page)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, destination)
    except Exception:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
        raise
    return destination


def main() -> int:
    try:
        output = generate_dashboard(ROOT)
    except (DashboardInputError, OSError, ValueError) as error:
        print(f"erro ao gerar conteudo_os: {error}", file=sys.stderr)
        return 1
    print(f"escrito: {output.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
