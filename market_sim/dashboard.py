"""Standalone interactive HTML dashboard and command-line entry point."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
import sys
import webbrowser

from market_sim.config import load_market_config
from market_sim.dashboard_data import build_dashboard_data
from market_sim.models import load_firms
from market_sim.progress import add_progress_arguments
from market_sim.run import run_simulation
from market_sim.run_index import write_index
from market_sim.serve import load_dashboard_data


CHART_JS_URL = "https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.js"


def write_dashboard_html(data: dict, path: str | Path) -> Path:
    """Write one directly-openable HTML document containing all run data."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    filters = Path(__file__).with_name("dashboard_filters.js").read_text(encoding="utf-8")
    stocks = Path(__file__).with_name("dashboard_stocks.js").read_text(encoding="utf-8")
    etfs = Path(__file__).with_name("dashboard_etfs.js").read_text(encoding="utf-8")
    rnd = Path(__file__).with_name("dashboard_rnd.js").read_text(encoding="utf-8")
    trucks_file = Path(__file__).with_name("dashboard_trucks.js")
    trucks = trucks_file.read_text(encoding="utf-8") if trucks_file.exists() else ""
    fin_file = Path(__file__).with_name("dashboard_financials.js")
    financials = fin_file.read_text(encoding="utf-8") if fin_file.exists() else ""
    html = (_HTML.replace("__DATA__", payload).replace("__CHART_JS__", CHART_JS_URL)
            .replace("__TABLE_FILTERS__", filters).replace("__STOCK_COMPARE__", stocks).replace("__ETFS__", etfs)
            .replace("__RND__", rnd)
            .replace("__EXPORT__", Path(__file__).with_name("dashboard_export.js").read_text(encoding="utf-8"))
            .replace("__INSIGHTS__", Path(__file__).with_name("dashboard_insights.js").read_text(encoding="utf-8"))
            .replace("__BOTTLENECKS__", Path(__file__).with_name("dashboard_bottlenecks.js").read_text(encoding="utf-8"))
            .replace("__LOOK__", "\n".join(Path(__file__).with_name(name).read_text(encoding="utf-8") for name in (
                "dashboard_legend.js", "dashboard_stakes.js", "dashboard_holding_finance.js",
                "dashboard_commodity.js", "dashboard_chronicle.js", "dashboard_rndmodel.js", "dashboard_rndtree.js", "dashboard_state.js")))
            .replace("__SEARCH__", Path(__file__).with_name("dashboard_search.js").read_text(encoding="utf-8"))
            .replace("__CONTRACTS__", Path(__file__).with_name("dashboard_contracts.js").read_text(encoding="utf-8"))
            .replace("__HOLDINGS__", Path(__file__).with_name("dashboard_holdings.js").read_text(encoding="utf-8"))
            .replace("__TRUCKS__", trucks).replace("__FINANCIALS__", financials)
            .replace("__CARRIERS__", Path(__file__).with_name("dashboard_carriers.js").read_text(encoding="utf-8"))
            .replace("__GLOSSARY__", Path(__file__).with_name("dashboard_glossary.js").read_text(encoding="utf-8")))
    target.write_text(html, encoding="utf-8")
    return target


_HTML = r'''<!doctype html>
<html lang="de"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Getränkemarkt Schweiz – Simulation</title>
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 32 32'%3E%3Crect width='32' height='32' rx='7' fill='%23d92332'/%3E%3Cpath fill='white' d='M12 4h8v7l3 4v13H9V15l3-4z'/%3E%3Cpath stroke='%23d92332' stroke-width='3' d='M16 16v9m-4.5-4.5h9'/%3E%3C/svg%3E">
<script src="__CHART_JS__"></script>
<style>
:root{--bg:#f4f6f8;--panel:#fff;--ink:#16202a;--muted:#5b6876;--line:#dfe5ea;--soft:#eef2f5;--brand:#0b6b57;--brand-ink:#fff;--accent:#c2410c;--good:#15803d;--bad:#b42318;--focus:#2563eb;
--c1:#0b6b57;--c2:#d65f3c;--c3:#315ca8;--c4:#c48a12;--c5:#7b4fab;--c6:#168da3;--c7:#b3446c;--c8:#55752d;--c9:#8a5a2b;--c10:#7a8089;--c11:#14275c;--c12:#d670c2;--shadow:0 1px 2px #10203010,0 4px 14px #1020300c}
:root[data-theme=dark]{--bg:#0f1418;--panel:#171e24;--ink:#e6edf2;--muted:#9aa8b5;--line:#2a343d;--soft:#1e272e;--brand:#3fb68f;--brand-ink:#08130f;--accent:#f08a5d;--good:#4ade80;--bad:#f87171;--focus:#60a5fa;
--c1:#3fb68f;--c2:#f08a5d;--c3:#7aa2f7;--c4:#e0b04a;--c5:#b48ef0;--c6:#4cc3d9;--c7:#e07aa0;--c8:#9bc46a;--c9:#c79a6b;--c10:#a9b0bd;--c11:#5566c9;--c12:#f4ddf0;--shadow:none}
*{box-sizing:border-box}html{scroll-behavior:smooth}@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}*{transition:none!important}}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
a{color:var(--brand)}button,select,input{font:inherit;color:inherit}
:focus-visible{outline:2px solid var(--focus);outline-offset:2px}
.top{position:sticky;top:0;z-index:5;background:var(--panel);border-bottom:1px solid var(--line)}
.bar{max-width:1440px;margin:auto;padding:12px 20px;display:flex;gap:16px;align-items:center;flex-wrap:wrap}
.title h1{font-size:18px;margin:0}.title p{margin:0;color:var(--muted);font-size:12px}
.tools{margin-left:auto;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.tools label{color:var(--muted);font-size:12px;display:flex;gap:6px;align-items:center}
select,input[type=search]{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:6px 10px}
.btn{background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:6px 12px;cursor:pointer}
.btn:hover{background:var(--soft)}.btn.primary{background:var(--brand);color:var(--brand-ink);border-color:var(--brand)}
nav.tabs{max-width:1440px;margin:auto;padding:0 12px;display:flex;gap:2px;overflow-x:auto;scrollbar-width:thin}
nav.tabs button{border:0;background:none;padding:10px 14px;border-bottom:3px solid transparent;color:var(--muted);cursor:pointer;white-space:nowrap;font-weight:500}
nav.tabs button:hover{color:var(--ink)}nav.tabs button[aria-selected=true]{color:var(--ink);border-bottom-color:var(--brand)}
main{max-width:1440px;margin:auto;padding:20px 20px 100px}
section[role=tabpanel]{display:none}section[role=tabpanel].active{display:block}
.lead{color:var(--muted);margin:-4px 0 16px;max-width:900px}
h2{font-size:20px;margin:0 0 6px}h3{font-size:14px;margin:0 0 8px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:12px}
.kpi{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px;box-shadow:var(--shadow)}
.kpi span{display:block;color:var(--muted);font-size:12px}.kpi{container-type:inline-size}.kpi b{display:block;font-size:clamp(15px,12.5cqi,22px);margin-top:2px;font-variant-numeric:tabular-nums}
.kpi small{color:var(--muted)}.kpi small.up{color:var(--good)}.kpi small.down{color:var(--bad)}.up{color:var(--good)}.down{color:var(--bad)}
.grid,.kpis,.card:has(+ .grid),div:has(> .card:last-child):has(+ .grid){margin-bottom:16px}
.grid{display:flex;flex-wrap:wrap;gap:16px}
.grid>*{flex:1 1 calc(50% - 8px);min-width:0}
.grid>.wide{flex-basis:100%}
#trucks-box>.card+.card{margin-top:16px}
.grid>.wide:empty{display:none}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:16px;box-shadow:var(--shadow);min-width:0}
.chart{position:relative;height:270px}.card.wide .chart{height:300px}
.card p.hint{color:var(--muted);font-size:12px;margin:-4px 0 8px}
#tab-statements .table-wrap{max-height:none}
.table-wrap{overflow:auto;max-height:560px;border:1px solid var(--line);border-radius:10px}
.export-tools{position:relative;height:0;z-index:4}
.export-tools>span{position:absolute;right:0;bottom:0;display:flex;gap:3px;opacity:0}
.card:is(:hover,:focus-within) .export-tools>span,.export-tools:has(+.table-wrap:hover,+.filter-summary+.table-wrap:hover)>span,.export-tools:is(:hover,:focus-within)>span{opacity:1}
.export-tools button{display:grid;place-items:center;width:26px;height:26px;background:var(--panel);color:var(--muted);border:1px solid var(--line);border-radius:6px;cursor:pointer}
.export-tools button:hover,.export-tools button:focus-visible{color:var(--brand);background:var(--soft)}
@media (any-pointer:coarse),(hover:none){.export-tools>span{opacity:1;pointer-events:auto}.export-tools button{width:32px;height:32px}}
@media print{.export-tools{display:none}}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}
th,td{padding:8px 10px;border-bottom:1px solid var(--line);text-align:left;white-space:nowrap}
th{background:var(--soft);position:sticky;top:0;font-weight:600;font-size:12px;color:var(--muted)}
th.sort{cursor:pointer}th.sort::after{content:" ↕";opacity:.4}th.asc::after{content:" ↑";opacity:1}th.desc::after{content:" ↓";opacity:1}
td.num,th.num{text-align:right}tbody tr.click{cursor:pointer}tbody tr.click:hover{background:var(--soft)}tr.current{background:var(--soft)}
#fm-table th:first-child,#fm-table td:first-child{position:sticky;left:0;z-index:1;background:var(--panel)}#fm-table th:first-child{z-index:2;background:var(--soft)}#fm-table tr.current td:first-child,#fm-table tr.click:hover td:first-child{background:var(--soft)}
.kpi b{white-space:nowrap}#fm-detail .kpi b{font-size:clamp(15px,12.5cqi,20px)}
.chips{display:flex;gap:6px;flex-wrap:wrap}.chip{border:1px solid var(--line);background:var(--panel);border-radius:999px;padding:4px 12px;cursor:pointer;font-size:13px}
.chip{color:var(--muted)}.chip:hover{color:var(--ink)}.chip[aria-pressed=true]{background:var(--soft);border-color:var(--muted);color:var(--ink)}.chip[aria-pressed=false] .dot{opacity:.25}
#ev-themes .chip[aria-pressed=mixed]{border:1px dashed var(--brand);background:var(--soft)}
#ev-themes .chip[aria-pressed=mixed]::before{content:"− ";font-weight:bold}
#tab-events summary{cursor:pointer;margin:10px 0}#ev-types .chips{margin:5px 0 12px}
.chip .x{margin-left:6px;opacity:.7}
#sx-period{gap:0;display:inline-flex;border:1px solid var(--line);border-radius:8px;overflow:hidden}
#sx-period .chip{border:0;border-radius:0;padding:6px 18px}
.switch-line{display:inline-flex;align-items:center;gap:6px;margin:4px 14px 4px 0;font-size:13px}
#sx-period .chip:focus-visible{outline-offset:-3px}
#sx-search{display:block;width:min(100%,420px);margin:6px 0 12px}
#sx-selected{margin:12px 0}#tab-stocks summary{cursor:pointer;font-weight:600;margin-bottom:12px}
.filters{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-bottom:12px}
.badge{display:inline-block;border-radius:999px;padding:1px 8px;font-size:12px;background:var(--soft);color:var(--muted)}
.badge.ok{background:#15803d1a;color:var(--good)}.badge.off{background:#b423181a;color:var(--bad)}
.dot{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:6px;vertical-align:middle}
.empty{color:var(--muted);text-align:center;padding:28px;border:1px dashed var(--line);border-radius:10px}
.split{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1fr);gap:16px}
.sk-legend,.hl-legend{display:flex;flex-wrap:wrap;gap:6px 16px;margin:8px 0 14px;font-size:12px;color:var(--muted)}.sk-legend i{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:6px}
.sk-row{display:grid;grid-template-columns:minmax(110px,200px) 1fr 52px;gap:12px;align-items:center;padding:4px 0}.sk-name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;cursor:pointer;color:var(--ink);text-decoration:none}.sk-name:hover{text-decoration:underline}
.sk-bar{display:flex;height:24px;background:var(--soft);border-radius:6px;overflow:hidden}.sk-part{box-sizing:border-box;border-right:2px solid var(--panel);padding:0 8px;line-height:24px;font-size:12px;color:#0d1216;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;cursor:pointer}.sk-part:hover{filter:brightness(1.12)}:root[data-theme=light] .sk-part{color:#fff}
.sk-total{text-align:right;font-variant-numeric:tabular-nums}#sk-more{margin-top:12px}
.hc-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(270px,1fr));gap:14px}.hc-card{border:1px solid var(--line);border-radius:12px;padding:14px 16px}.hc-head{display:flex;justify-content:space-between;gap:10px;align-items:baseline}.hc-head a{color:var(--ink);font-weight:600;text-decoration:none}.hc-head a:hover{text-decoration:underline}.hc-head span,.hc-cash span,.hc-sub small{color:var(--muted);font-size:12px;white-space:nowrap}
.hc-cash{display:flex;justify-content:space-between;align-items:baseline;margin:6px 0 10px}.hc-cash b{font-size:17px;font-variant-numeric:tabular-nums}.hc-sub{display:grid;grid-template-columns:1fr auto;gap:2px 10px;padding:8px 0;border-top:1px solid var(--line);cursor:pointer;font-size:13px}.hc-sub:hover .hc-name{text-decoration:underline}.hc-name{overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.hc-profit{font-variant-numeric:tabular-nums}
.hc-bar{grid-column:1/-1;height:6px;background:var(--soft);border-radius:3px;overflow:hidden}.hc-bar i{display:block;height:100%;background:var(--c3);border-radius:3px}.hc-old{margin-top:14px;color:var(--muted)}.hc-old summary{cursor:pointer}
.hl-row{display:grid;grid-template-columns:minmax(120px,230px) 1fr;gap:14px;align-items:center;min-height:28px}.hl-row>a{color:var(--ink);text-decoration:none;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}.hl-row>a:hover{text-decoration:underline}.hl-track{position:relative;height:20px;margin-right:8px}.hl-head .hl-track{display:flex;justify-content:space-between;color:var(--muted);font-size:12px}
.hl-line{position:absolute;top:9px;height:2px;background:var(--line)}.hl-mark{position:absolute;top:5px;width:10px;height:10px;margin-left:-5px;border-radius:50%;box-sizing:border-box}.hl-legend .hl-mark{position:static;display:inline-block;margin:0 6px 0 0;vertical-align:-1px}.hl-mark.buy{background:var(--good)}.hl-mark.sell{background:var(--c4)}.hl-mark.support{width:4px;border-radius:2px;background:var(--c3);margin-left:-2px}.hl-mark.end{border:2px solid var(--bad)}
.fs-line{display:grid;grid-template-columns:minmax(120px,170px) 1fr 108px;gap:12px;align-items:center;min-height:28px;font-size:13px}.fs-line em{font-style:normal;text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}.fs-line.plain{grid-template-columns:1fr auto;border-bottom:1px solid var(--line);min-height:36px}.fs-line.plain:last-child{border:0}.fs-bar{position:relative;height:14px;background:var(--soft);border-radius:3px}.fs-bar b{position:absolute;top:0;bottom:0;border-radius:3px;background:var(--c3)}
.fs-line.cost{color:var(--muted)}.fs-line.cost .fs-bar b{background:var(--bad);opacity:.65}.fs-line.gain .fs-bar b,.fs-line.up .fs-bar b{background:var(--good)}.fs-line.down .fs-bar b{background:var(--bad)}.fs-line.sum{font-weight:600}.fs-line.up,.fs-line.down{color:var(--ink)}.fs-line.total em{color:var(--good)}.fs-line.total.down em{color:var(--bad)}.fs-bar.mid::before{content:"";position:absolute;left:50%;top:-3px;bottom:-3px;width:1px;background:var(--muted)}
.fs-bal{display:grid;grid-template-columns:1fr 1fr;gap:14px}.fs-col{display:flex;flex-direction:column;gap:3px;height:400px}.fs-col h4{margin:0 0 4px;font-size:13px;color:var(--muted);font-weight:500}.fs-part{flex-basis:0;min-height:26px;box-sizing:border-box;display:flex;justify-content:space-between;gap:8px;padding:4px 10px;border-left:4px solid var(--c);background:color-mix(in srgb,var(--c) 18%,transparent);border-radius:4px;font-size:13px;overflow:hidden}.fs-part b{white-space:nowrap;font-variant-numeric:tabular-nums}.fs-foot{color:var(--muted);margin:12px 0 0;font-size:13px}.fs-foot b{color:var(--ink)}
.fs-bottle{display:flex;gap:3px;height:56px}.fs-seg{flex-basis:0;min-width:58px;box-sizing:border-box;padding:8px 10px;border-top:4px solid var(--c);background:color-mix(in srgb,var(--c) 18%,transparent);border-radius:4px;overflow:hidden}.fs-seg b,.fs-seg span{display:block;white-space:nowrap}.fs-seg span{font-size:12px;color:var(--muted)}
@media(max-width:600px){.fs-line{grid-template-columns:110px 1fr 92px;gap:8px}.sk-row{grid-template-columns:100px 1fr 44px}.hl-row{grid-template-columns:110px 1fr}}
.bn th,.bn td{white-space:nowrap}.bn .bn-strip{width:100%;min-width:150px}.bn-span{display:flex;justify-content:space-between;font-weight:400}.bn-bars{display:flex;align-items:stretch;gap:1px;height:26px;background:linear-gradient(var(--line),var(--line)) 0 10%/100% 1px no-repeat}
.bn-bars i{flex:1;display:flex;align-items:flex-end}.bn-bars b{width:100%;background:var(--muted);opacity:.4;border-radius:1px 1px 0 0}.bn-bars i:hover b{opacity:.8}.bn-bars .tight b{background:var(--bad);opacity:1}.bn .bn-tight{color:var(--bad);font-weight:600}
.heat td,.heat th{text-align:center}.heat th:first-child{text-align:left}.heat td.lbl{text-align:left;color:var(--muted)}
.list{margin:0;padding:0;list-style:none}.list li{padding:8px 0;border-bottom:1px solid var(--line);display:flex;gap:10px}.list li:last-child{border:0}
.list .yr{color:var(--muted);min-width:56px;font-variant-numeric:tabular-nums}
.detail-head{display:flex;gap:12px;align-items:baseline;flex-wrap:wrap;margin-bottom:12px}.detail-head h2{margin:0}
.more{display:block;margin:10px auto 0}.more[hidden]{display:none}
.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0,0,0,0)}
@media(max-width:900px){.split{grid-template-columns:minmax(0,1fr)}.grid>*{flex-basis:100%}.split>*{min-width:0}main{padding:12px}.bar{padding:10px 12px}}@media(max-width:600px){.tool-text{display:none}.bar{gap:6px;padding:8px}.tools{gap:6px;margin-left:0;flex-wrap:nowrap}.tools label{gap:4px}.tools select,.tools .btn{padding:4px 3px;white-space:nowrap}}
#cp-relative-label:not([hidden]){display:inline-block;margin:8px 0 12px}.compare-layout{display:grid;grid-template-columns:280px minmax(0,1fr);gap:20px}.compare-layout>div{min-width:0}.compare-layout .table-wrap{max-height:none;margin-bottom:80px}.compare-layout aside{max-height:760px;overflow:auto}.compare-layout label.firm-choice{display:block;padding:7px 0}.compare-layout input[type=search]{width:100%;margin:8px 0}.best{font-weight:700;background:var(--soft)}.structure svg{min-width:900px;width:100%}.structure svg text{fill:var(--ink)}.structure [data-firm]{cursor:pointer}.structure [data-firm]:focus rect{stroke:var(--ink);stroke-width:3}@media(max-width:900px){.compare-layout{grid-template-columns:1fr}}
#structure{width:min(1100px,95vw);max-height:90vh;background:var(--panel);color:var(--ink);border:1px solid var(--line);border-radius:14px;padding:20px}#structure::backdrop{background:#0008}
body:has(dialog[open]){overflow:hidden}
#quick-search{width:min(540px,94vw);border:1px solid var(--line);border-radius:14px;background:var(--panel);color:var(--ink);padding:18px}#quick-search::backdrop{background:#0008}
#search-query{width:100%;margin:12px 0 6px}#search-results{max-height:50vh;overflow:auto}#search-results [role=option]{cursor:pointer;padding:8px 10px;border-radius:6px;overflow-wrap:anywhere}#search-results [aria-selected=false]:hover{background:var(--soft)}#search-results [aria-selected=true]{background:var(--brand);color:var(--brand-ink)}
.gl,.kpi span .gl{display:inline;font-size:inherit}.gl{text-decoration:underline dotted;text-decoration-thickness:1px;text-underline-offset:3px;cursor:help}
#glossary{width:min(640px,95vw);max-height:90vh;overflow:auto;background:var(--panel);color:var(--ink);border:1px solid var(--line);border-radius:14px;padding:20px}#glossary::backdrop{background:#0008}#glossary dt{font-weight:600;margin-top:12px}#glossary dd{margin:2px 0 0;color:var(--muted)}
#flow{width:min(1040px,96vw);max-height:94vh;overflow:auto;overscroll-behavior:contain;border:1px solid var(--line);border-radius:14px;background:var(--panel);color:inherit;padding:18px 22px;box-shadow:0 8px 30px #0003}
#firm-window{width:min(1240px,97vw);max-width:none;height:94vh;max-height:94vh;overflow:auto;overscroll-behavior:contain;border:1px solid var(--line);border-radius:14px;background:var(--bg);color:inherit;padding:0 18px 18px;box-shadow:0 12px 40px #0006}#firm-window::backdrop{background:#0009}#fm-detail>.card{border:0;box-shadow:none;background:none;padding:0}
#fm-detail .detail-head{position:sticky;top:0;z-index:5;background:var(--bg);padding:16px 0 12px;border-bottom:1px solid var(--line);margin-bottom:14px}.fw-nav{display:flex;gap:6px;align-items:center;color:var(--muted);white-space:nowrap}
#flow::backdrop{background:#0006}
.rt-bar{display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-bottom:12px}.rt-year{flex:1 1 180px;max-width:420px;accent-color:var(--brand)}.rt-year-out{min-width:58px;font-variant-numeric:tabular-nums;font-weight:600}.rt-play{min-width:44px}
.rt-body{display:grid;grid-template-columns:minmax(0,1fr) 290px;gap:16px;align-items:start}.rt-canvas{overflow-x:auto}.rt-svg{display:block;width:100%;height:auto;margin:auto}.rt-detail{border:1px solid var(--line);border-radius:12px;padding:14px 16px;font-size:13px;position:sticky;top:215px;max-height:calc(100vh - 235px);overflow:auto}#firm-window .rt-detail>.rt-head:has([data-rt-firm]){display:none}#firm-window .rt-detail{top:90px;max-height:calc(94vh - 110px)}
@media(max-width:1000px){.rt-body{grid-template-columns:1fr}.rt-detail{position:static;max-height:none}}
.rt-block{fill:var(--soft);fill-opacity:.45;stroke:var(--line);stroke-opacity:.7}.rt-title{fill:var(--muted);font-size:12px;font-weight:600}
.rt-link{fill:none;stroke:var(--line);stroke-width:3;stroke-linecap:round}.rt-link[data-done=true]{stroke:var(--good);stroke-opacity:.65}.rt-link.rt-onpath{stroke:var(--brand);stroke-width:4;stroke-opacity:1}
.rt-node{cursor:pointer;outline:none}.rt-disc{fill:var(--panel);stroke:var(--line);stroke-width:1.5}.rt-ring-bg{fill:none;stroke:var(--line);stroke-width:4}.rt-ring,.rt-ring2{fill:none;stroke-width:4}.rt-ring{stroke:var(--good)}.rt-ring2{stroke:var(--c4)}
.rt-icon{fill:none;stroke:var(--muted);stroke-width:1.7;stroke-linecap:round;stroke-linejoin:round}.rt-label{fill:var(--ink);font-size:11.5px;paint-order:stroke;stroke:var(--panel);stroke-width:5px;stroke-linejoin:round}.rt-count{fill:var(--muted);font-size:10px}
.rt-node[data-state=implemented] .rt-disc{fill:color-mix(in srgb,var(--good) 22%,var(--panel));stroke:var(--good)}.rt-node[data-state=implemented] .rt-icon{stroke:var(--good)}
.rt-node[data-state=researched] .rt-disc,.rt-node[data-state=running] .rt-disc{fill:color-mix(in srgb,var(--c4) 20%,var(--panel));stroke:var(--c4)}.rt-node[data-state=researched] .rt-icon,.rt-node[data-state=running] .rt-icon{stroke:var(--c4)}.rt-node[data-state=running] .rt-disc{stroke-dasharray:4 3}
.rt-node[data-state=ready] .rt-disc{stroke:var(--brand);stroke-width:2.5}.rt-node[data-state=ready] .rt-icon{stroke:var(--brand)}.rt-node[data-state=patent] .rt-disc{stroke:var(--accent);stroke-width:2.5}.rt-node[data-state=patent] .rt-icon{stroke:var(--accent)}
.rt-node[data-state=locked],.rt-node[data-state=open]{opacity:.62}.rt-node.rt-onpath{opacity:1}.rt-dim{opacity:.28!important}.rt-node:hover .rt-disc,.rt-node:focus-visible .rt-disc{stroke:var(--focus);stroke-width:3}.rt-sel .rt-ring-bg{stroke:var(--brand);stroke-width:5}
.rt-badge circle{fill:var(--accent)}.rt-badge text{fill:#0d1216;font-size:11px;font-weight:700}.rt-lock{font-size:12px}
.rt-head{display:flex;justify-content:space-between;gap:8px;align-items:start}.rt-head h4{margin:0;font-size:15px}.rt-effect{font-size:15px;font-weight:600;color:var(--good);margin:8px 0 12px}.rt-detail h5{margin:16px 0 6px;font-size:12px;color:var(--muted)}.rt-facts{display:grid;grid-template-columns:auto 1fr;gap:4px 12px;margin:0}.rt-facts dt{color:var(--muted)}.rt-facts dd{margin:0;text-align:right}
.rt-path{display:flex;flex-wrap:wrap;gap:6px;align-items:center}.rt-step{font-size:12px;padding:4px 10px}.rt-arrow{color:var(--muted)}.rt-spread{width:100%;height:auto}.rt-area{fill:var(--good);fill-opacity:.18}.rt-line{fill:none;stroke:var(--good);stroke-width:2}.rt-marker{stroke:var(--muted);stroke-dasharray:3 3}.rt-detail a{color:var(--brand)}.rt-top{margin:0;padding-left:18px}.rt-top li{margin:4px 0}.rt-top span,.rt-firms span{color:var(--muted)}.rt-firms{max-height:220px;overflow:auto}
.rt-legend,.sg-legend{display:flex;flex-wrap:wrap;gap:6px 16px;margin-top:12px;font-size:12px;color:var(--muted)}.rt-key[data-state]::before,.rt-step[data-state]::before,.sg-legend i{content:"";display:inline-block;width:9px;height:9px;border-radius:50%;margin-right:6px;background:var(--line)}[data-state=implemented]::before{background:var(--good)!important}[data-state=researched]::before,[data-state=running]::before{background:var(--c4)!important}[data-state=ready]::before{background:var(--brand)!important}[data-state=patent]::before{background:var(--accent)!important}
.sg-bar{display:flex;gap:2px;height:16px;border-radius:8px;overflow:hidden;margin:10px 0}.sg-legend{margin:0 0 14px}.sg-dot-filled{background:var(--muted)!important}.sg-dot-open{background:none!important;border:1.5px solid var(--muted);box-sizing:border-box}
.sg-cases{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:14px}.sg-case,.sg-law{border:1px solid var(--line);border-radius:12px;padding:14px 16px}.sg-case h3{margin:0 0 6px;font-size:14px;color:var(--muted);font-weight:500}.sg-case strong{font-size:19px}.sg-meter{height:6px;border-radius:3px;background:var(--soft);margin:8px 0 14px;overflow:hidden}.sg-meter span{display:block;height:100%;background:var(--bad)}
.sg-row{display:grid;grid-template-columns:62px 1fr auto;gap:10px;align-items:center;font-size:13px;margin:7px 0}.sg-row b{font-variant-numeric:tabular-nums;font-weight:500}.sg-row>span:first-child{color:var(--muted)}.sg-row-bar i{display:block;height:10px;min-width:2px;border-radius:3px;background:var(--good)}.sg-row-bar i[data-part=fine]{background:var(--bad)}.sg-row-bar i[data-part=damage]{background:var(--c4)}.sg-verdict{margin:12px 0 0;font-weight:600;color:var(--good)}.sg-verdict[data-good=true]{color:var(--accent)}
.sg-firm{display:grid;grid-template-columns:minmax(120px,190px) minmax(120px,1fr) 170px 110px;gap:14px;align-items:center;width:100%;text-align:left;background:none;border:0;border-top:1px solid var(--line);color:var(--ink);font:inherit;font-size:13px;padding:8px 6px;cursor:pointer}.sg-firm:hover{background:var(--soft)}.sg-firm>span:nth-of-type(2){color:var(--muted)}.sg-firm b{text-align:right;font-variant-numeric:tabular-nums}.sg-strip{width:100%;height:auto}@media(max-width:700px){.sg-firm{grid-template-columns:1fr auto}.sg-strip{grid-column:1/-1}}
.sg-time{position:relative;height:44px;margin:14px 8px 20px;border-bottom:2px solid var(--line)}.sg-pin{position:absolute;bottom:-13px;transform:translateX(-50%);width:24px;height:24px;border-radius:50%;background:var(--brand);color:var(--brand-ink);font-size:12px;font-weight:700;display:grid;place-items:center}.sg-axis-first,.sg-axis-last{position:absolute;top:0;color:var(--muted);font-size:12px}.sg-axis-first{left:0}.sg-axis-last{right:0}.sg-axis-first::before,.sg-axis-last::before{content:"Jahr "}
.sg-laws{display:grid;grid-template-columns:repeat(auto-fit,minmax(230px,1fr));gap:14px}.sg-law{position:relative;font-size:13px;padding-left:52px}.sg-law h3{margin:0;font-size:14px}.sg-law p{margin:2px 0 8px;color:var(--muted)}.sg-law-number{position:absolute;left:16px;top:14px;width:24px;height:24px;border-radius:50%;background:var(--brand);color:var(--brand-ink);font-weight:700;font-size:12px;display:grid;place-items:center}.sg-finding{display:grid;gap:2px;margin-top:10px}.sg-finding span:first-child{color:var(--muted)}
@media(min-width:601px) and (max-width:1280px){.tools .tool-text{display:none}.tools{gap:8px}.top .tabs button{padding-left:6px;padding-right:6px;font-size:13.5px}}@media(max-width:1280px){.top .tabs{scrollbar-width:none}}@media(max-width:600px){.top .tools{gap:3px}main .kpis,#firm-window .kpis{grid-template-columns:repeat(2,minmax(0,1fr));gap:10px}.kpi{padding:12px}}
#firm-window .detail-head{gap:8px 10px;align-items:center}#firm-window .detail-head h2{font-size:20px}#firm-window .detail-head .btn{padding:6px 11px;font-size:13.5px}#firm-window .kpis{grid-template-columns:repeat(auto-fit,minmax(138px,1fr))}
.cr-list{list-style:none;margin:14px 0 0;padding:0}.cr-year{display:grid;grid-template-columns:64px minmax(0,1fr);gap:18px;padding:16px 0;border-top:1px solid var(--line)}.cr-when{text-align:right;border-right:3px solid var(--line);padding-right:14px}.cr-year.good .cr-when{border-color:var(--good)}.cr-year.bad .cr-when{border-color:var(--bad)}.cr-when small{display:block;color:var(--muted);font-size:12px}.cr-when b{font-size:24px;line-height:1.1}
.cr-facts{display:flex;flex-wrap:wrap;gap:4px 16px;font-size:13px;color:var(--muted)}.cr-facts em{font-style:normal}.cr-facts .up{color:var(--good)}.cr-facts .down,.cr-facts .bad{color:var(--bad)}.cr-lead{margin:6px 0;font-weight:600;max-width:85ch}.cr-body ul{margin:0;padding-left:18px;max-width:85ch}.cr-body li{margin:3px 0}.cr-body a{color:inherit;text-decoration-color:var(--brand)}
#ev-table td:last-child{white-space:normal;min-width:280px}
.cm-tiles{display:grid;grid-template-columns:repeat(auto-fill,minmax(210px,1fr));gap:12px}.cm-tile{border:1px solid var(--line);border-radius:12px;padding:12px 14px}.cm-head{display:flex;justify-content:space-between;align-items:baseline;gap:8px}.cm-head h4{margin:0;font-size:14px}.cm-head b{font-variant-numeric:tabular-nums}.cm-tile small{display:block;min-height:17px;color:var(--muted);font-size:12px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.cm-svg{display:block;width:100%;height:auto;margin:6px 0}.cm-line{fill:none;stroke:var(--brand);stroke-width:1.8;stroke-linejoin:round}.cm-base{stroke:var(--muted);stroke-opacity:.5}.cm-min{fill:var(--good)}.cm-max{fill:var(--bad)}.cm-hit:hover{fill:var(--ink);fill-opacity:.12}.cm-foot{white-space:nowrap;display:flex;justify-content:space-between;font-size:11.5px;color:var(--muted)}
.sg-more summary{cursor:pointer;font-weight:600}.sg-more>div{margin-top:14px}.sg-more .card{border:0;padding:0;box-shadow:none}.flow-head{display:flex;gap:8px;align-items:center}.flow-head h3{margin:0;margin-right:auto}
#flow text:not([fill]){fill:currentColor}.flow-node[tabindex]{cursor:pointer}.flow-node.off{opacity:.4}.flow-node[tabindex]:hover rect,.flow-node:focus rect{stroke-width:3.5}.flow-node:focus{outline:none}
#flow-detail h4{margin:6px 0}.flow-row{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(80px,1fr) 7.5em;gap:12px;align-items:center;padding:5px 0;border-top:1px solid var(--line)}
.flow-bar{height:8px;border-radius:4px;background:var(--soft)}.flow-bar span{display:block;height:8px;border-radius:4px}.flow-row .num{font-variant-numeric:tabular-nums;white-space:nowrap;text-align:right}
#view-back{position:fixed;left:6px;bottom:8px;width:36px;height:36px;border-radius:999px;box-shadow:var(--shadow);z-index:20;font-size:20px;padding:0;opacity:.85}#view-back:hover,#view-back:focus-visible{opacity:1}#view-back:disabled{display:none}@media(min-width:901px){main{padding-left:48px;padding-right:48px}}#chat-open{position:fixed;right:8px;bottom:8px;height:36px;min-width:36px;border-radius:999px;padding:0 8px;box-shadow:var(--shadow);z-index:20;display:flex;align-items:center;justify-content:center}#chat-open[hidden]{display:none}#chat-open .label{display:none;margin-left:6px}#chat-open:hover .label,#chat-open:focus-visible .label{display:inline}#cp-filters{display:grid;gap:8px}#cp-filters label{display:grid;gap:3px}#cp-product-label[hidden]{display:none}.flow-row .num{white-space:normal}#market-people{margin-top:28px}@media(max-width:900px){main{padding-bottom:100px}}
.column-sort{font:inherit;font-weight:inherit;color:inherit;background:none;border:0;cursor:pointer;padding:4px}.column-filter-button{vertical-align:middle;border:1px solid transparent;border-radius:5px;background:none;color:var(--muted);padding:6px;cursor:pointer}.column-filter-button.active{color:var(--brand-ink);background:var(--brand);border-color:currentColor}.column-filter-panel{position:fixed;z-index:100;width:280px;max-height:320px;overflow:auto;box-sizing:border-box;padding:12px;border:1px solid var(--line);border-radius:10px;background:var(--panel);color:var(--ink);box-shadow:var(--shadow)}.column-filter-panel input[type=search],.column-filter-panel input[type=number]{width:100%;box-sizing:border-box;margin:4px 0 10px}.column-options{max-height:180px;overflow:auto;margin-bottom:10px}.column-options label{display:block;padding:5px}.column-options label[hidden],tr[hidden],.filter-summary[hidden]{display:none}.filter-summary{margin:10px 0;display:flex;gap:12px;align-items:center}button:focus-visible,input:focus-visible{outline:2px solid var(--brand);outline-offset:2px}
:root[data-theme=dark]{color-scheme:dark}:root[data-theme=light]{color-scheme:light}*{scrollbar-width:thin;scrollbar-color:var(--line) transparent}*::-webkit-scrollbar{height:8px;width:8px}*::-webkit-scrollbar-track{background:transparent}*::-webkit-scrollbar-thumb{background:var(--line);border-radius:4px}</style></head><body>
<header class="top">
 <div class="bar">
  <div class="title"><h1>Getränkemarkt Schweiz – Simulation</h1><p id="meta"></p></div>
  <div class="tools">
   <label><span class="tool-text">Zeitraum</span> <select id="from" aria-label="Erstes Jahr"></select> bis <select id="to" aria-label="Letztes Jahr"></select></label>
   <button class="btn" id="range-prev" title="Früherer Zeitraum" aria-label="Früherer Zeitraum">‹</button>
   <button class="btn" id="range-next" title="Späterer Zeitraum" aria-label="Späterer Zeitraum">›</button>
   <select id="range-quick" aria-label="Schnellwahl Zeitraum"><option value="">Schnellwahl</option><option value="all">Alle Jahre</option><option value="10">Letzte 10</option><option value="20">Letzte 20</option></select>
   <button class="btn" id="search-open" aria-haspopup="dialog" aria-controls="quick-search" aria-keyshortcuts="/ Control+k" title="Suchen (/ oder Strg+K)">⌕<span class="tool-text"> Suchen</span></button>
   <button class="btn" id="glossary-open" title="Begriffe erklärt" aria-label="Begriffe erklärt" aria-haspopup="dialog">?<span class="tool-text"> Begriffe</span></button>
   <button class="btn" id="theme" title="Hell oder dunkel" aria-label="Hell oder dunkel umschalten">◐<span class="tool-text"> Darstellung</span></button>
  </div>
 </div>
 <nav class="tabs" role="tablist" aria-label="Bereiche">
  <button role="tab" data-tab="overview">Überblick</button>
  <button role="tab" data-tab="market">Markt &amp; Kunden</button>
  <button role="tab" data-tab="map">Karte</button>
  <button role="tab" data-tab="firms">Firmen</button>
  <button role="tab" data-tab="compare">Vergleich</button>
  <button role="tab" data-tab="chain">Lieferkette</button>
  <button role="tab" data-tab="finance">Finanzen</button>
  <button role="tab" data-tab="statements">Abschlüsse</button>
  <button role="tab" data-tab="banks">Banken</button>
  <button role="tab" data-tab="stocks">Börse</button>
  <button role="tab" data-tab="state">Staat</button>
  <button role="tab" data-tab="rnd">F&amp;E</button>
  <button role="tab" data-tab="couriers">Kuriere</button>
  <button role="tab" data-tab="events">Ereignisse</button>
  <button role="tab" data-tab="chronicle">Chronik</button>
 </nav>
</header>
<main>
<section role="tabpanel" id="tab-overview">
 <h2>Überblick</h2><p class="lead">Wie hat sich der Markt im gewählten Zeitraum entwickelt? Kennzahlen beziehen sich auf den Zeitraum oben rechts.</p>
 <div class="kpis" id="ov-kpis"></div>
 <div class="card" id="ov-insights" style="margin-bottom:16px"><h3>Das Wichtigste in Kürze</h3><ul class="list" id="ov-insights-list"></ul></div>
 <div class="grid">
  <div class="card wide"><h3>Gewinn des ganzen Marktes und Service-Level</h3><p class="hint">Balken: Gewinn aller Firmen pro Jahr. Linie: Anteil der Nachfrage, die bedient wurde. Wer in einem zweiten Laden fündig wird, zählt als bedient.</p><div class="chart"><canvas id="ov-profit"></canvas></div></div>
  <div class="card"><h3>Aktive Firmen pro Stufe</h3><div class="chart"><canvas id="ov-firms"></canvas></div></div>
  <div class="card"><h3>Was getrunken wird</h3><div class="chart"><canvas id="ov-cats"></canvas></div></div>
  <div class="card"><h3>Gewinner (kumulierter Gewinn)</h3><div class="table-wrap"><table id="ov-top"></table></div></div>
  <div class="card"><h3>Verlierer</h3><div class="table-wrap"><table id="ov-flop"></table></div></div>
  <div class="card wide"><h3>Wichtige Ereignisse</h3><ul class="list" id="ov-events"></ul></div>
 </div>
</section>
<section role="tabpanel" id="tab-market">
 <h2>Markt &amp; Kunden</h2><p class="lead">Kategorien, Marken, Kundenklassen und das Umfeld (Teuerung, Bevölkerung, Wechselkurs, Trends).</p>
 <div class="grid">
  <div class="card wide" id="mk-wish-card"><h3>Gewünscht und gekauft</h3><p class="hint">Gekaufte Menge im Verhältnis zum Wunsch der Kunden. Unter 100 %: Das Getränk fehlte im Regal oder war zu teuer. Über 100 %: Kunden nahmen es als Ersatz.</p><div class="chart"><canvas id="mk-wish"></canvas></div></div>
  <div class="card"><h3>Marktanteil der Marken</h3><p class="hint">Die acht grössten Marken am Ende des Zeitraums, der Rest als «Übrige».</p><div class="chart"><canvas id="mk-brand-share"></canvas></div></div>
  <div class="card"><h3>Reputation der Marken</h3><div class="chart"><canvas id="mk-brand-rep"></canvas></div></div>
  <div class="card"><h3>Teuerung und Bevölkerung</h3><div class="chart"><canvas id="mk-index"></canvas></div></div>
  <div class="card"><h3>Wechselkurs und Export</h3><div class="chart"><canvas id="mk-fx"></canvas></div></div>
  <div class="card"><h3>Kunden ohne Kauf (letztes Jahr)</h3><p class="hint">Anteil der Nachfrage, die leer ausging, weil der Preis zu hoch oder das Regal leer war. Zeilen: Einkommen, Spalten: Alter.</p><div id="mk-heat"></div></div>
  <div class="card"><h3>Bezahlter Preis pro Einkommen (letztes Jahr)</h3><div class="chart"><canvas id="mk-price"></canvas></div></div>
  <div class="card"><h3>Gastronomie und Läden</h3><p class="hint">Anteil der Restaurants und Bars an Menge und Umsatz.</p><div class="chart"><canvas id="mk-channel"></canvas></div></div>
  <div class="card"><h3>Marketing und Bekanntheit</h3><p class="hint">Ausgaben aller Firmen und Bekanntheit der vier bekanntesten Marken.</p><div class="chart"><canvas id="mk-marketing"></canvas></div></div>
  <div class="card wide"><h3>Trends</h3><ul class="list" id="mk-trends"></ul></div>
 </div>
<div class="card"><h3>Was es zu kaufen gibt</h3><div id="ms-brands"></div></div>
<section id="market-people" aria-labelledby="people-title">
 <h2 id="people-title">Bevölkerung</h2><p class="lead">Die 30 Kundenklassen, Jahr wählbar (Voreinstellung: letztes Jahr des Zeitraums). Klicke auf eine Klasse, um zwei typische Personen kennenzulernen.</p>
 <div class="card" style="margin-bottom:16px"><p><label for="pp-year">Jahr: </label><select id="pp-year"></select> <span id="pp-total" class="hint"></span></p><div class="table-wrap" style="max-height:none"><table id="pp-grid" class="heat"></table></div><p class="hint" style="margin-top:8px">Zahl oben: Personen. Unten: Anteil der Nachfrage, die gekauft wurde, und Lieblingskategorie.</p></div>
 <div id="pp-detail"></div>
</section>
</section>
<section role="tabpanel" id="tab-map">
 <h2>Karte</h2><p class="lead">Die acht Regionen der Simulation, schematisch. Gezeigt wird das letzte Jahr des Zeitraums oben rechts.</p>
 <div class="filters"><div class="chips" id="map-layers" role="group" aria-label="Ebene"></div></div>
 <div class="split"><div class="card"><div id="map-svg"></div><div id="map-legend" class="hint" style="margin-top:8px"></div></div>
 <div class="card"><h3 id="map-title">Regionen</h3><div class="table-wrap"><table id="map-table"></table></div></div></div>
</section>

<section role="tabpanel" id="tab-firms">
 <button class="btn" id="structure-open" aria-haspopup="dialog" aria-controls="structure" style="float:right">Marktaufbau</button><h2>Firmen</h2><p class="lead">Alle Firmen, auch ausgeschiedene. Klicke auf eine Zeile, um die Firma in einem Fenster zu öffnen.</p>
 <div class="filters">
  <input type="search" id="fm-search" placeholder="Firma suchen …" aria-label="Firma suchen">
  <div class="chips" id="fm-stage" role="group" aria-label="Stufe"></div>
  <div class="chips" id="fm-status" role="group" aria-label="Status"></div>
 </div>
 <div class="table-wrap"><table id="fm-table"></table></div>
 <div id="hg-firms" style="margin-top:20px"></div>
</section>

<section role="tabpanel" id="tab-compare">
 <h2>Vergleich</h2><p class="lead">Wähle Firmen aus und vergleiche ihre Entwicklung.</p>
 <div class="compare-layout">
  <aside class="card" id="actor-selector">
   <label for="cp-search">Firmen suchen</label><input id="cp-search" type="search" placeholder="Name oder Kennung">
   <div id="cp-filters">
    <label for="cp-category">Kategorie<select id="cp-category"><option value="all">Alle</option><option value="retailer">Detailhandel</option><option value="restaurant">Gastronomie</option><option value="wholesaler">Grosshandel</option><option value="distributor">Verteilung</option><option value="factory">Hersteller</option><option value="truck_dealer">Lastwagenhandel</option><option value="bank">Banken</option><option value="courier">Kuriere</option></select></label>
    <label for="cp-product" id="cp-product-label" hidden>Produktart<select id="cp-product"><option value="all">Alle</option><option value="beer">Bier</option><option value="wine">Wein</option><option value="spirits">Spirituosen</option><option value="softdrinks">Softdrinks</option><option value="water">Wasser</option></select></label>
    <label for="cp-status">Status<select id="cp-status"><option value="all">Alle</option><option value="active">Aktiv</option><option value="exited">Ausgeschieden</option></select></label>
    <label for="cp-years"><span id="cp-years-label">Mindestens 0 Jahre im Markt</span><input id="cp-years" type="range" min="0" value="0" step="1"></label>
   </div><p id="cp-count" class="hint" role="status"></p>
   <div class="filters"><button class="btn" id="cp-top">Top 5 nach Gewinn</button><button class="btn" id="cp-all">Alle anzeigen (Treffer)</button><button class="btn" id="cp-clear">Leeren</button></div>
   <p class="hint" id="cp-limit" aria-live="polite"></p><div id="cp-firms"></div>
  </aside>
  <div><div class="chips" id="cp-metrics" role="group" aria-label="Kennzahl"></div>
   <label id="cp-relative-label"><input type="checkbox" id="cp-relative"> relativ zum Stufenschnitt</label>
   <div id="cp-charts"></div>
   <div id="hg-compare" style="margin-top:20px"></div>
  </div>
 </div>
</section>
<section role="tabpanel" id="tab-chain">
 <h2>Lieferkette</h2><p class="lead">Margen, Auslastung, Bestellschwankungen, Transportkosten, Rohstoffe und Strompreis pro Stufe. Post und Kuriere stehen im Reiter Kuriere.</p>
 <div class="grid">
  <div class="card wide"><h3>Engpässe</h3><p class="hint">Ein Balken pro Jahr, je höher, desto stärker ausgelastet. Rot heisst Engpass: über 90 % ausgelastet (Linie) oder mehr als 5 % der Pakete verspätet. Genaue Werte beim Darüberfahren.</p><div class="table-wrap" id="bn-grid"></div></div>
  <div class="card"><h3>Marge pro Stufe</h3><div class="chart"><canvas id="ch-margin"></canvas></div></div>
  <div class="card"><h3>Auslastung pro Stufe</h3><div class="chart"><canvas id="ch-util"></canvas></div></div>
  <div class="card"><h3>Verlorene Verkäufe</h3><div class="chart"><canvas id="ch-lost"></canvas></div></div>
  <div class="card"><h3>Bullwhip</h3><p class="lead">1 = so ruhig wie die Nachfrage, höhere Werte bedeuten stärkere relative Schwankungen der Bestellungen oder Produktionsstarts.</p><div class="chart"><canvas id="ch-bull"></canvas></div></div>
  <div class="card"><h3>Transportkosten und Treibstoff</h3><div class="chart"><canvas id="ch-transport"></canvas></div></div>
  <div class="card"><h3>Eigene Flotte oder Transportdienst</h3><div class="chart"><canvas id="ch-service"></canvas></div></div>
  <div class="card wide"><h3>Ausbau, neue Standorte und Stilllegungen</h3><div class="chart"><canvas id="ch-build"></canvas></div></div>
  <div class="card wide" id="cm-card"><h3>Rohstoffpreise</h3><p class="hint">Jährlicher Marktpreis in Prozent des Grundpreises. <span id="cm-bands"></span> Hohe Nachfrage erhöht die Preise leicht. Alle Bilder haben dieselbe Skala, die unruhigsten Rohstoffe stehen zuerst. Die gestrichelte Linie ist der Grundpreis.</p><p class="hint" id="cm-empty"></p><div class="cm-tiles" id="cm-tiles"></div></div>
  <div class="card wide" id="el-card"><h3>Strompreis</h3><p class="hint">Strompreisindex (Jahresmittel, 100 = Grundpreis, Monatsschwankung) und Stromkosten aller Firmen pro Jahr.</p><p class="hint" id="el-empty"></p><div class="chart"><canvas id="el-chart"></canvas></div></div>
 </div>
<section id="ct-section" hidden aria-labelledby="ct-title" style="margin-top:24px">
 <h2 id="ct-title">Lieferverträge</h2><p class="lead">Ein Liefervertrag legt Preis und Menge im Voraus fest: Der Kunde wird zuerst beliefert, und der Lieferant zahlt eine Vertragsstrafe, wenn er zu wenig liefert.</p>
 <div class="kpis" id="ct-kpis"></div>
 <div class="grid">
  <div class="card"><h3>Vertragsanteil pro Lieferantenstufe</h3><p class="hint">Anteil der gelieferten Flaschen, die unter Vertrag liefen.</p><div class="chart"><canvas id="ct-share"></canvas></div></div>
  <div class="card"><h3>Abschlüsse und Enden pro Jahr</h3><div class="chart"><canvas id="ct-flow"></canvas></div></div>
  <div class="card wide"><h3>Verträge im Zeitraum</h3><div class="filters"><input type="search" id="ct-search" style="width:min(320px,100%)" placeholder="Lieferant oder Kunde suchen …" aria-label="Verträge suchen"></div><div class="table-wrap"><table id="ct-table"></table></div><button class="btn more" id="ct-more" hidden></button></div>
 </div>
</section>
<style id="ct-limit"></style>
</section>
<section role="tabpanel" id="tab-finance">
 <h2>Finanzen</h2><p class="lead">Schulden, Zinsen, Ein- und Austritte. Banken und Leitzins stehen im Reiter Banken.</p>
 <div class="grid">
  <div class="card wide" id="fi-pd-card" hidden><h3>Gewinnverwendung (OR)</h3><p class="hint">Summe aller Firmen. Säulen (linke Achse): Verwendung pro Jahr für gesetzliche Reserve, Dividende netto und Verrechnungssteuer (35 %). Linie (rechte Achse): Gewinnvortrag, also der Kontostand Ende Jahr.</p><div class="chart"><canvas id="fi-pd"></canvas></div></div>
  <div class="card"><h3>Cash aller Firmen (ohne Banken)</h3><p class="hint">Summe des Bargelds aller Hersteller, Händler und Kuriere am Jahresende.</p><div class="chart"><canvas id="fi-firm-cash"></canvas></div></div>
  <div class="card"><h3>Negativzinsen pro Stufe</h3><div class="chart"><canvas id="fi-negative"></canvas></div></div>
  <div class="card"><h3>Verschuldung pro Stufe</h3><div class="chart"><canvas id="fi-debt"></canvas></div></div>
  <div class="card"><h3>Nettozinsen pro Stufe</h3><div class="chart"><canvas id="fi-interest"></canvas></div></div>
  <div class="card"><h3>Eintritte, Konkurse, Strategiewechsel</h3><div class="chart"><canvas id="fi-churn"></canvas></div></div>
  <div class="card"><h3>Konzentration (HHI der Händler)</h3><div class="chart"><canvas id="fi-hhi"></canvas></div></div>
  <div class="card"><h3>Arbeitsmarkt</h3><p class="hint">Offene Stellen, abgeworbene Arbeitskräfte und Lohnniveau (1 = ohne Knappheit).</p><div class="chart"><canvas id="fi-labor"></canvas></div></div>
  <div class="card wide"><h3>Forschung, Umsetzung, Patentgebühren und Schadenersatz</h3><p class="hint">Alle Firmen zusammen. Schadenersatz: was Patentverletzer an die Inhaber zahlen. Forschung und Umsetzung geschätzt aus den abgeschlossenen Projekten.</p><div class="chart"><canvas id="fi-rnd"></canvas></div></div>
  <div class="card"><h3>Beteiligungen und Dividenden</h3><div class="chart"><canvas id="fi-stakes"></canvas></div></div>
  <div class="card wide"><h3>Wem gehört wer? (Ende des Laufs)</h3><div id="fi-holdings"></div></div>
  <div class="card wide"><h3>Holdings und ihre Töchter (Ende der Simulation)</h3><p class="hint">Umsatz und Gewinn der Töchter im letzten Jahr, die Balken haben überall denselben Massstab. Die Börse handelt die Holding unter dem Kurs der Stammfirma.</p><div id="fi-groups"></div></div>
  <div class="card wide"><h3>Käufe, Verkäufe und Hilfe der Holdings</h3><div id="fi-group-log"></div></div>
 </div>
</section>
<section role="tabpanel" id="tab-statements">
 <h2>Abschlüsse</h2><p class="lead">Erfolgsrechnung, Bilanz, Geldfluss und Kennzahlen je Firma und Jahr (Abschluss am Jahresende). Der Reingewinn enthält auch Lagerveränderung, Wertverlust der Lastwagen, Bussen und Steuern. Der Gewinn in den anderen Reitern ist ohne diese Posten.</p>
 <div class="filters"><label for="fs-firm">Firma: </label><select id="fs-firm"></select> <label for="fs-year">Jahr: </label><button class="btn" id="fs-prev" aria-label="Vorheriges Jahr">‹</button> <select id="fs-year"></select> <button class="btn" id="fs-next" aria-label="Nächstes Jahr">›</button> <a id="fs-back" href="#firms">Zur Firmendetailansicht</a></div>
 <div class="kpis" id="fs-kpis" style="margin-bottom:16px"></div>
 <div class="grid">
  <div class="card"><h3>Erfolgsrechnung</h3><p class="hint">Vom Umsatz bis zum Reingewinn: Jeder Balken zeigt, was abgeht und was übrig bleibt.</p><div id="fs-income"></div></div>
  <div class="card"><h3>Bilanz</h3><p class="hint">Links, was der Firma gehört. Rechts, womit es bezahlt ist.</p><div id="fs-balance"></div></div>
  <div class="card wide"><h3>Preis pro Flasche</h3><div id="fs-bottle"></div></div>
  <div class="card"><h3>Geldfluss</h3><div id="fs-cash"></div></div>
  <div class="card"><h3>Kennzahlen</h3><div id="fs-ratios"></div></div>
  <div class="card wide"><h3>Umsatz, Betriebsgewinn und Reingewinn</h3><div class="chart"><canvas id="fs-chart"></canvas></div></div>
 </div>
</section>
<section role="tabpanel" id="tab-banks">
 <h2>Banken</h2><p class="lead">Eigenkapital, Kredite, Einlagen, Leitzins der SNB und Ereignisse der Banken.</p>
 <div class="kpis" id="ba-kpis"></div>
 <div class="grid">
  <div class="card"><h3>Leitzins und Teuerung</h3><p class="hint">Konjunkturlücke ist ein Modellindikator, kein BIP.</p><div class="chart"><canvas id="fi-policy"></canvas></div></div>
  <div class="card"><h3>Banken: Eigenkapital</h3><div class="chart"><canvas id="fi-bank-equity"></canvas></div></div>
  <div class="card"><h3>Banken: Kredite und Einlagen</h3><div class="chart"><canvas id="fi-bank-balances"></canvas></div></div>
  <div class="card"><h3>Investitionskredite nach Bank</h3><p class="hint">Ausstehende Kredite für Ausbau, Standorte, Lastwagen, Übernahmen und F&amp;E am Jahresende (ohne Überziehungen).</p><div class="chart"><canvas id="ba-loans"></canvas></div></div>
  <div class="card"><h3>Neukredite pro Jahr</h3><p class="hint">Neu vergebene Investitionskredite (Betrag) und Anzahl.</p><div class="chart"><canvas id="ba-new"></canvas></div></div>
  <div class="card"><h3>Kreditausfälle</h3><p class="hint">Abgeschriebene Restkredite konkursgegangener Firmen.</p><div class="chart"><canvas id="ba-defaults"></canvas></div></div>
  <div class="card"><h3>Zinsertrag aus Investitionskrediten</h3><div class="chart"><canvas id="ba-interest"></canvas></div></div>
  <div class="card wide"><h3>Einlagezins und Negativzins</h3><p class="hint">Einlagezins: Zins, den die Banken den Firmen auf Guthaben bis zur Schwelle bezahlen. Negativzins: was die Firmen auf Guthaben über der Schwelle bezahlen. Beide folgen dem Leitzins.</p><div class="chart"><canvas id="ba-deposit"></canvas></div></div>
  <div class="card wide"><h3>Banken im Vergleich</h3><p class="hint" id="fi-bank-year"></p><p class="hint">Eigenkapitalquote = Eigenkapital / Bilanzsumme. Bilanzsumme = grösserer Wert aus Krediten oder Einlagen + Eigenkapital.</p><div class="table-wrap"><table id="fi-banks"></table></div></div>
  <div class="card wide" id="ba-leasing-card" hidden><h3>Leasing</h3><p class="hint">Leasingverträge von Banken und Händlern: laufende Verträge, Ertrag der Leasinggeber und Ausfälle.</p><div class="chart"><canvas id="ba-leasing"></canvas></div><div class="table-wrap"><table id="ba-leasing-table"></table></div></div>
  <div class="card wide"><h3>Bank-Ereignisse</h3><ul class="list" id="ba-events" style="max-height:260px;overflow:auto"></ul></div>
 </div>
</section>
<section role="tabpanel" id="tab-stocks">
 <h2>Börse</h2><p class="lead">Kurse und Börsenwerte im gewählten Zeitraum.</p>
 <div class="kpis" id="sx-kpis"></div>
 <div class="filters"><div class="chips" id="sx-period" role="group" aria-label="Zeitschritte"><button class="chip" data-period="week">Woche</button><button class="chip" data-period="month">Monat</button></div></div>
 <p class="hint" id="fi-stock-empty" role="status"></p>
 <div class="grid">
  <div class="card wide"><h3>Börsenindex und SNB-Leitzins</h3><p class="hint">Wochen- und Jahresendkurse. Monat zeigt den letzten verfügbaren Stand. Leitzins: Jahresendstand auf der rechten Achse.</p><div class="chart"><canvas id="fi-stocks"></canvas></div></div>
  <div class="card wide"><h3>Entwicklung (Start des Zeitraums = 100)</h3><label for="sx-search">Firma vergleichen …</label><input id="sx-search" type="search" list="sx-options" placeholder="Firma vergleichen …" aria-describedby="sx-selection-hint"><datalist id="sx-options"></datalist><p class="hint" id="sx-selection-hint" role="status">Bis zu fünf Firmen. Bei späterem Börsengang gilt der erste verfügbare Kurs als Start.</p><div class="chips" id="sx-selected" aria-label="Ausgewählte Firmen"></div><div id="sx-index-switch"></div><div data-stock-win-slot></div><div class="chart"><canvas id="sx-compare"></canvas></div></div>
  <div class="card"><h3>Grösste Börsenwerte</h3><p class="hint">Top 10 am Ende des Zeitraums. Zeile: zum Vergleich hinzufügen. Name: Firmendetails.</p><div class="table-wrap"><table id="sx-top"></table></div></div>
  <div class="card"><h3>Grösste Gewinner / Verlierer im Zeitraum</h3><p class="hint">Je fünf noch kotierte Firmen mit Kurs am Anfang und Ende des Zeitraums.</p><div id="sx-movers"></div></div>
  <div class="card wide"><details><summary>Index pro Stufe (Start = 100)</summary><p class="hint">Nach Kurs gewichtet, gleiche Aktienzahl je Firma. Ein- und Austritte werden ohne Kurssprung verkettet.</p><div class="chart"><canvas id="sx-stages"></canvas></div></details></div>
  <div class="card wide"><h3>ETFs</h3><p class="hint">Körbe von Aktien, nur zur Anzeige (noch nicht kaufbar). Start = 100, nach Börsenwert gewichtet; Börsengänge und Austritte machen keinen Sprung. Zeile: Mitglieder mit Gewicht.</p><div class="chips" id="etf-kind" role="group" aria-label="ETF-Gruppe"></div><div class="chart"><canvas id="etf-chart"></canvas></div><div class="table-wrap"><table id="etf-table"></table></div><div id="etf-members"></div></div>
  <div id="hg-stocks" class="wide"></div>
  <div class="card wide"><h3>Börsen-Ereignisse</h3><ul class="list" id="sx-events" style="max-height:260px;overflow:auto"></ul></div>
 </div>
</section>
<section role="tabpanel" id="tab-state">
 <h2>Staat</h2><p class="lead">Womit der Staat Geld verdient, wer betrügt, welche Gesetze wirken und wo die Wettbewerbsaufsicht bremst.</p>
 <div class="kpis" id="st-kpis"></div>
 <div class="grid">
  <div class="card wide"><h3>Woher das Geld kommt</h3><div id="st-income"></div><div class="chart"><canvas id="st-money"></canvas></div></div>
  <div class="card wide"><h3>Lohnt sich Betrug?</h3><p class="hint">Alle Straftaten im Zeitraum. Der Schaden ist eine Schätzung aus Reputationsverlust und Vorjahresumsatz.</p><div class="sg-cases" id="st-crime"></div></div>
  <div class="card wide"><h3>Wer betrügt am häufigsten?</h3><p class="hint">Jeder Punkt ist eine Straftat. Klicke auf eine Zeile für die Firma.</p><div id="st-offenders"></div></div>
  <div class="card wide"><h3>Gesetze und ihre Wirkung</h3><p class="hint">Eine Folge wird erst gezeigt, wenn sie nach mindestens drei Jahren deutlich grösser ist als die normale Schwankung vor dem Gesetz.</p><div id="st-laws"></div></div>
  <div class="card"><h3>Wettbewerbsaufsicht und Skandale</h3><div id="st-control"></div></div>
  <div class="card"><h3>Straftaten pro Jahr</h3><div class="chart"><canvas id="st-off"></canvas></div><h3 style="margin-top:22px">Übernahmen pro Jahr</h3><div class="chart"><canvas id="st-tko"></canvas></div></div>
  <div class="card wide"><h3>Patentverletzungen</h3><p class="hint">Wer eine patentierte Stufe ohne Erlaubnis nutzt, zahlt bei Entdeckung eine Busse an den Staat und Schadenersatz an den Inhaber.</p><div id="st-patents"></div></div>
  <details class="card wide sg-more"><summary>Alle Straftaten einzeln</summary><div id="st-ledger"></div></details>
  <details class="card wide sg-more"><summary>Alle Urteile und Eingriffe einzeln</summary><div class="table-wrap"><table id="st-table"></table></div></details>
 </div>
</section>
<section role="tabpanel" id="tab-rnd">
 <h2>Forschung &amp; Entwicklung</h2><p class="lead">Forschung und Umsetzung pro Firma: was erforscht, umgesetzt und patentiert wurde.</p>
 <div class="kpis" id="rd-kpis"></div>
 <div class="grid">
  <div class="card wide"><h3>Forschungsbäume</h3><p class="hint">Klicke auf eine Stufe, um Wirkung, Kosten und Weg zu sehen. Wähle eine Firma, um ihren Stand und die nächsten Schritte zu sehen. Mit ▶ läuft die Verbreitung Jahr für Jahr ab.</p><div class="chips" id="rd-tree-chips" role="group" aria-label="Branche" style="margin-bottom:12px"></div><div id="rd-tree"></div></div>
  <div class="card"><h3>Projekte pro Jahr</h3><div class="chart"><canvas id="rd-count"></canvas></div></div>
  <div class="card"><h3>Ausgaben: Forschung, Umsetzung, Patente</h3><p class="hint">Aufteilung in Forschung und Umsetzung geschätzt aus den abgeschlossenen Projekten.</p><div class="chart"><canvas id="rd-spend"></canvas></div></div>
  <div class="card wide"><h3>Patente</h3><div class="table-wrap"><table id="rd-patents"></table></div></div>
  <div class="card wide"><h3>Alle abgeschlossenen Projekte</h3><div class="table-wrap"><table id="rd-table"></table></div></div>
 </div>
</section>
<section role="tabpanel" id="tab-couriers">
 <h2>Kuriere</h2><p class="lead">Wer die Ware transportiert: eigene Flotte, Post oder private Kuriere.</p>
 <div class="kpis" id="tr-kpis"></div>
 <div class="grid">
  <div class="card"><h3>Marktanteile (Einheiten x km)</h3><div class="chart"><canvas id="tr-shares"></canvas></div></div>
  <div class="card"><h3>Posttarif und Bundesbeitrag</h3><div class="chart"><canvas id="tr-post"></canvas></div></div>
  <div class="card"><h3>Mittlere Verspätung (Tage)</h3><div class="chart"><canvas id="tr-delay"></canvas></div></div>
  <div class="card" id="tr-fleet-card"><h3>Lastwagen der Post und Kuriere</h3><p class="hint">Anzahl Lastwagen (Säulen) und Kosten dafür (Linie, CHF).</p><div class="chart"><canvas id="tr-carrier-fleet"></canvas></div></div>
  <div class="card" id="tr-map-card" style="align-self:flex-start;max-width:660px"><h3>Kuriere pro Region</h3><svg id="tr-map" viewBox="24 24 448 228" width="100%" role="img" aria-label="Kuriere pro Region"></svg></div>
  <div class="card wide"><h3>Alle Transportanbieter</h3><div class="table-wrap"><table id="tr-table"></table></div></div>
 </div>
 <div id="trucks-box"></div>
</section>
<section role="tabpanel" id="tab-events">
 <h2>Ereignisse</h2><p class="lead">Alles, was passiert ist. Filtere nach Art oder Firma.</p>
 <div class="filters"><input type="search" id="ev-search" placeholder="Firma oder Text suchen …" aria-label="Ereignisse durchsuchen"><button class="btn" id="ev-none">Alle Arten abwählen</button><button class="btn" id="ev-all">Alle Arten</button></div>
 <div class="chips" id="ev-themes" role="group" aria-label="Themen"></div>
 <details><summary>Einzelne Ereignisarten auswählen</summary><div id="ev-types"></div></details>
 <div class="table-wrap"><table id="ev-table"></table></div>
 <button class="btn more" id="ev-more" hidden>Weitere anzeigen</button>
</section>
<section role="tabpanel" id="tab-chronicle">
 <h2>Chronik</h2><p class="lead">Jahresberichte, aus den Ereignissen und Kennzahlen jedes Jahres zusammengestellt.</p>
 <div id="ch-list"></div>
</section>
</main>
<dialog id="glossary" aria-labelledby="glossary-title"><div class="flow-head"><h3 id="glossary-title">Begriffe</h3><button class="btn" id="glossary-close" aria-label="Begriffe schliessen">✕</button></div><dl id="glossary-list"></dl></dialog>
<dialog id="structure" aria-labelledby="structure-title"><div class="flow-head"><h3 id="structure-title">Marktaufbau</h3><button class="btn" id="structure-close" aria-label="Marktaufbau schliessen">✕</button></div><p class="hint">Von der Gründung bis zum Austritt. Wähle einen Balken für die Details. Esc schliesst das Fenster.</p><p class="hint" id="ms-legend"></p><div class="table-wrap structure" id="ms-timeline" style="max-height:none"></div></dialog>
<dialog id="firm-window" aria-label="Firma im Detail"><div id="fm-detail"></div></dialog>
<dialog id="flow" aria-labelledby="flow-title"><div class="flow-head"><h3 id="flow-title"></h3><button class="btn" id="flow-prev" aria-label="Jahr davor">‹</button><button class="btn" id="flow-next" aria-label="Jahr danach">›</button><button class="btn" id="flow-close" aria-label="Schliessen">✕</button></div><div id="flow-body"></div><div id="flow-detail"></div><p class="hint" style="margin-top:10px">Schliessen mit Esc, Jahr wechseln mit den Pfeiltasten.</p></dialog>
<button id="view-back" class="btn primary" aria-label="Zurück" title="Zurück" disabled>←</button>
<button id="chat-open" class="btn primary" aria-haspopup="dialog" aria-controls="chat" aria-label="Fragen an die Daten" title="Fragen an die Daten"><span aria-hidden="true">💬</span><span class="label">Fragen</span></button>
<div id="chat" role="dialog" aria-label="Fragen an die Daten" hidden style="position:fixed;right:20px;bottom:52px;width:min(380px,calc(100vw - 40px));max-height:70vh;display:none;flex-direction:column;background:var(--panel);border:1px solid var(--line);border-radius:14px;box-shadow:0 8px 30px #0003;z-index:21">
 <div style="display:flex;align-items:center;padding:12px 14px;border-bottom:1px solid var(--line)"><b>Fragen an die Daten</b><button class="btn" id="chat-close" aria-label="Chat schliessen" style="margin-left:auto">✕</button></div>
 <div id="chat-log" aria-live="polite" style="padding:12px 14px;overflow:auto;overscroll-behavior:contain;flex:1;display:grid;gap:10px"><div class="hint">Frag zum Beispiel: «Warum ging Rigi Markt Konkurs?» oder «Was passierte in Jahr 20?». Die Antworten kommen vom lokalen Modell und stützen sich nur auf die Daten dieses Laufs.</div></div>
 <form id="chat-form" style="display:flex;gap:8px;padding:12px 14px;border-top:1px solid var(--line)"><input id="chat-input" type="text" placeholder="Deine Frage …" aria-label="Deine Frage" style="flex:1;background:var(--panel);border:1px solid var(--line);border-radius:8px;padding:8px 10px" maxlength="500"><button class="btn primary" id="chat-send">Senden</button></form>
</div>
<dialog id="quick-search" aria-labelledby="search-title">
 <div class="flow-head"><h3 id="search-title">Suchen</h3><button class="btn" id="search-close" aria-label="Suche schliessen">✕</button></div>
 <input id="search-query" type="search" role="combobox" aria-label="Suchbegriff" aria-autocomplete="list" aria-expanded="false" aria-controls="search-results" placeholder="Firma, Marke, Bereich oder Diagramm" autocomplete="off" autofocus>
 <div id="search-status" class="hint" role="status"></div>
 <div id="search-results" role="listbox" aria-label="Suchergebnisse"></div>
</dialog>
<script id="dashboard-data" type="application/json">__DATA__</script>
<script>
const D=JSON.parse(document.getElementById('dashboard-data').textContent);
const $=s=>document.querySelector(s),$$=s=>[...document.querySelectorAll(s)];
const STAGE={retailer:'Detailhandel',wholesaler:'Grosshandel',distributor:'Verteilung',factory:'Hersteller'};
const STAGES=Object.keys(STAGE);
STAGE.truck_dealer='Lastwagenhandel';
const CAT={beer:'Bier',wine:'Wein',spirits:'Spirituosen',softdrinks:'Softdrinks',water:'Wasser'};
const ARCH={low_cost:'Discount',standard:'Standard',premium:'Premium',reliable:'Zuverlässig',growth:'Wachstum'};
const EVENT={account_opened:'Zweitkonto eröffnet',bank_payout:'Bankausschüttung',policy_rate_changed:'Leitzins geändert',law_enacted:'Neues Gesetz',stake_bought:'Beteiligung gekauft',stake_sold:'Beteiligung verkauft',stake_lost:'Beteiligung verloren',bankruptcy:'Konkurs',market_entry:'Markteintritt',strategy_change:'Strategiewechsel',price_increase:'Preiserhöhung',price_cut:'Preissenkung',supplier_switch:'Lieferantenwechsel',capacity_limit:'Kapazitätsgrenze',heat_summer:'Hitzesommer',harvest_failure:'Ernteausfall',recall:'Rückruf',recession:'Rezession',raw_material_shortage:'Rohstoffknappheit',cost_shock:'Kostenschock',wage_push:'Lohnschub',inflation:'Teuerung',trend_change:'Trendwechsel',restructuring:'Sanierung',transport_switch:'Transportwechsel',expand_started:'Ausbau begonnen',expand_finished:'Ausbau fertig',capacity_reduced:'Kapazität stillgelegt',site_started:'Standort begonnen',site_finished:'Neuer Standort',offence_detected:'Straftat entdeckt',poisoning:'Vergiftung',takeover:'Übernahme',takeover_blocked:'Übernahme verboten',breakup:'Zerschlagung',spin_off:'Abspaltung',rnd_started:'F&E-Projekt gestartet',rnd_success:'F&E-Erfolg',rnd_implemented:'F&E umgesetzt',patent_granted:'Patent erteilt',patent_expired:'Patent beendet',rnd_failure:'F&E-Fehlschlag',truck_serviced:'Lastwagen gewartet',service_contract_free:'Servicevertrag frei',carrier_truck_bought:'Lastwagen von Post/Kurier gekauft'};
const TREND={none:'kein Trend',craft_welle:'Craft-Welle',alkoholfrei:'Alkoholfrei',sparwelle:'Sparwelle',tradition:'Tradition',wein_boom:'Wein-Boom'};
const trendText=d=>String(d).split(/->|→/).map(x=>TREND[x.trim()]||x.trim()).join(' → ');
const REGION={genfersee:'Genferseeregion',bern:'Bern',jura_freiburg:'Jura/Freiburg/Neuenburg',nordwestschweiz:'Nordwestschweiz',zuerich:'Zürich',ostschweiz:'Ostschweiz',zentralschweiz:'Zentralschweiz',tessin:'Tessin'};
// Firm ids and region keys in event texts become readable names.
const pretty=t=>String(t??'').replace(/\b(?:B\d+|[a-z]+(?:_[a-z0-9]+)*)\b/g,m=>D.firms[m]?.name||bankActors()['bank:'+m]?.name||(typeof courierName==='function'?courierName(m):'')||REGION[m]||m).replace(/(-?\d{1,3}(?:['’]\d{3})+|-?\d{4,}) Mio\. CHF/g,(m,x)=>{const v=+x.replace(/['’]/g,'');return Math.abs(v)>=1000?mia(v/1000):m});
const mia=x=>x.toFixed(2)+' Mia. CHF';
Object.assign(EVENT,{post_tariff:'Posttarif geändert',post_capacity:'Post am Limit',carrier_switch:'Transporteur gewechselt',bundesbeitrag:'Bundesbeitrag an die Post',courier_entry:'Neuer Kurier',courier_bankrupt:'Kurier pleite',courier_closed:'Kurier stellt Betrieb ein',courier_takeover:'Kurier übernommen',courier_takeover_blocked:'Kurierübernahme verboten',courier_region_closed:'Kurier verlässt Region',courier_region_opened:'Kurier in neuer Region'});
Object.assign(EVENT,{policy_rate_changed:'Leitzins geändert',credit_rejected:'Kredit abgelehnt',loan_granted:'Investitionskredit',account_opened:'Zweitkonto eröffnet',bank_switched:'Bankwechsel',bank_failed:'Bankpleite',bank_entry:'Neue Bank',bank_payout:'Bank schüttet aus',exchange_opened:'Börse eröffnet',listed:'Börsengang',delisted:'Dekotiert',stock_crash:'Börsencrash',lease_started:'Leasingvertrag abgeschlossen',lease_ended:'Leasingvertrag beendet',lease_default:'Leasingausfall',lease_transferred:'Leasing übernommen'});
const DELIST_REASON={holding:'Holding',merger:'Fusion',takeover:'Übernahme',bankruptcy:'Konkurs',exit:'Marktaustritt'};
const eventExtra=e=>e.event==='delisted'&&(e.reason||e.successor)?(e.reason?` <span class="badge">${esc(DELIST_REASON[e.reason]||e.reason)}</span>`:'')+(e.successor&&D.firms[e.successor]?` → Nachfolger <a href="#firms" data-firm="${esc(e.successor)}">${esc(fname(e.successor))}</a>`:''):'';
const KEY_EVENTS=new Set(['law_enacted','trend_change','recession','raw_material_shortage','cost_shock','poisoning','breakup','wage_push']);
const firm=id=>D.firms[id],fname=id=>firm(id)?.name||bankActors()[id]?.name||bankActors()['bank:'+id]?.name||courierName(id)||id||'Markt';
let _courierNames=null;const courierName=id=>{if(!id)return '';if(!_courierNames){_courierNames={};for(const r of D.carriers||[])if(r.kind==='courier'){_courierNames[r.carrier]=r.name;_courierNames['courier:'+r.carrier]=r.name}}return _courierNames[id]||''};
const stageLabel=f=>f?.channel==='restaurant'?'Gastronomie':STAGE[f?.stage]||'';
// Never print "-0": drop the sign when no digit is left after rounding.
const noNeg0=s=>/[1-9]/.test(s)?s:s.replace(/^[-−]/,'');
const nf=(v,d=0,min=0)=>v==null||isNaN(v)?'—':noNeg0((nf[d+'/'+min]||(nf[d+'/'+min]=new Intl.NumberFormat('de-CH',{minimumFractionDigits:min,maximumFractionDigits:Math.max(d,min)}))).format(v));
const pct=v=>v==null||isNaN(v)?'—':noNeg0((pct.f||(pct.f=new Intl.NumberFormat('de-CH',{style:'percent',maximumFractionDigits:1}))).format(v));
// Share prices: whole francs from 1'000, two decimals from 1 CHF, up to four below.
const price=v=>Math.abs(v)>=1000?nf(v):Math.abs(v)>=1?nf(v,2,2):nf(v,4);
// Changes above 1000 % read better as a factor (value is the relative change).
const growth=(v,fmt=pct)=>v!=null&&v>10?nf(v+1)+'-fach':fmt(v);
const chf=v=>{if(v==null||isNaN(v))return'—';const a=Math.abs(v);return a>=1e9?mia(v/1e9):a>=1e6?nf(v/1e6,1)+' Mio. CHF':nf(v,a<100?2:0)+' CHF'};
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const store={get(k,d){try{return JSON.parse(localStorage.getItem('bm-'+k))??d}catch{return d}},set(k,v){try{localStorage.setItem('bm-'+k,JSON.stringify(v))}catch{}}};
const css=n=>getComputedStyle(document.documentElement).getPropertyValue(n).trim();
const pal=()=>[1,2,3,4,5,6,7,8,9,10,11,12].map(i=>css('--c'+i));
const stageColor=()=>({...Object.fromEntries(STAGES.map((s,i)=>[s,pal()[i]])),restaurant:pal()[5],bank:pal()[7],courier:pal()[6],truck_dealer:pal()[4]});
// The firms tab shows restaurants as their own group next to the stores.
const FM_GROUPS=[...STAGES.slice(0,1),'restaurant',...STAGES.slice(1),'truck_dealer','bank','courier'];const fmGroup=f=>f?.channel==='restaurant'?'restaurant':f?.stage;
// Only producers make one category; traders, stores and restaurants carry everything.
const catLabel=f=>f.stage==='bank'||f.stage==='courier'||f.stage==='truck_dealer'?'–':f.stage==='factory'?CAT[f.category]||f.category:'alle Produkte';
const fmGroupLabel=g=>g==='bank'?'Banken':g==='courier'?'Kuriere':g==='restaurant'?'Gastronomie':STAGE[g];
const catColor=()=>({beer:pal()[3],wine:pal()[6],spirits:pal()[2],softdrinks:pal()[5],water:pal()[7]});

// --- state ---------------------------------------------------------------
const years=D.system.map(x=>x.year);
let range={from:years[0],to:years.at(-1)};
const S={tab:'overview',fmStage:new Set(FM_GROUPS),fmStatus:'all',fmSort:['profit',-1],fmFirm:null,cmp:store.get('cmp',null),evTypes:null,evLimit:200};
S.cmp=[...new Set(Array.isArray(S.cmp)?S.cmp:[])].filter(id=>firm(id)||bankActors()[id]||courierActors()[id]).slice(0,40);
// First visit (or a selection from another run): start with the five most profitable firms instead of an empty page.
if(!S.cmp.length&&store.get('cmp',null)?.length!==0){const total=f=>f.yearly.reduce((a,r)=>a+(+r.profit||0),0);S.cmp=Object.values(D.firms).sort((a,b)=>total(b)-total(a)).slice(0,5).map(f=>f.id)}
const inRange=y=>y>=range.from&&y<=range.to;
const sys=()=>D.system.filter(x=>inRange(x.year));

// --- theme ---------------------------------------------------------------
const theme=store.get('theme',matchMedia('(prefers-color-scheme: dark)').matches?'dark':'light');
document.documentElement.dataset.theme=theme;
$('#theme').onclick=()=>{const t=document.documentElement.dataset.theme==='dark'?'light':'dark';document.documentElement.dataset.theme=t;store.set('theme',t);render()};

// --- header --------------------------------------------------------------
$('#meta').textContent=`${D.meta.years} Jahre · Seed ${D.meta.seed} · ${Object.keys(D.firms).length} Firmen · erstellt ${new Date(D.meta.generated_at).toLocaleString('de-CH')}`;
for(const id of ['#from','#to'])$(id).innerHTML=years.map(y=>`<option value="${y}">Jahr ${y}</option>`).join('');
syncRange();
$('#from').onchange=e=>setRange(+e.target.value,Math.max(+e.target.value,range.to));
$('#to').onchange=e=>setRange(Math.min(+e.target.value,range.from),+e.target.value);
$('#range-prev').onclick=()=>shiftRange(-1);$('#range-next').onclick=()=>shiftRange(1);
$('#range-quick').onchange=e=>{const v=e.target.value;if(v)setRange(v==='all'?years[0]:Math.max(years[0],years.at(-1)-v+1),years.at(-1))};

// --- tabs ----------------------------------------------------------------
const tabs=$$('nav.tabs button');
// Keep the same view snapshots in our list and browser history. Scroll is updated
// before each action, and while scrolling so native Back restores the last position.
const viewHistory=[];let viewIndex=-1,restoringView=false,viewReady=false;
function viewSnapshot(){return {tab:S.tab,fmFirm:S.fmFirm,cmp:[...S.cmp],flow:S.flow?{...S.flow}:null,structure:!!S.structure,structureScroll:$('#structure').scrollTop,range:{...range},scroll:window.scrollY,flowScroll:$('#flow').scrollTop,firmScroll:$('#firm-window').scrollTop}}
function rememberView(){if(!viewReady||restoringView)return;viewHistory[viewIndex]=viewSnapshot();history.replaceState({dashboardView:viewIndex},'',viewHash())}
// Header year range.
function syncRange(){const first=years[0],last=years.at(-1),len=range.to-range.from+1;$('#from').value=range.from;$('#to').value=range.to;$('#range-prev').disabled=range.from<=first;$('#range-next').disabled=range.to>=last;
 $('#range-quick').value=range.from===first&&range.to===last?'all':range.to===last&&(len===10||len===20)?String(len):''}
function setRange(from,to){range={from,to};syncRange();render();rememberView()}
// Moves the window by its own length; at the ends it stops and keeps the length.
function shiftRange(dir){const len=range.to-range.from+1,from=Math.max(years[0],Math.min(years.at(-1)-len+1,range.from+dir*len));setRange(from,from+len-1)}
// Shareable address: #tab?von=11&bis=20&firma=id, only with parts that differ from the default.
function viewHash(){const q=[];if(range.from!==years[0])q.push('von='+range.from);if(range.to!==years.at(-1))q.push('bis='+range.to);if(S.fmFirm)q.push('firma='+encodeURIComponent(S.fmFirm));return '#'+S.tab+(q.length?'?'+q.join('&'):'')}
function readHash(){const [name,query='']=location.hash.slice(1).split('?'),p={};for(const part of query.split('&')){const [k,v='']=part.split('=');p[k]=v}
 const year=(v,fallback)=>/^\d+$/.test(v||'')&&years.includes(+v)?+v:fallback;let from=year(p.von,years[0]),to=year(p.bis,years.at(-1));if(from>to){from=years[0];to=years.at(-1)}
 let id='';try{id=decodeURIComponent(p.firma||'')}catch(e){}
 const known=[D.firms,bankActors(),courierActors()].some(actors=>Object.prototype.hasOwnProperty.call(actors,id));
 return {tab:name==='people'?'market':name,from,to,firm:known?id:null}}
function backState(){const button=$('#view-back'),parent=$('#structure').open?$('#structure'):$('#flow').open?$('#flow'):$('#firm-window').open?$('#firm-window'):document.body;if(button.parentElement!==parent)parent.appendChild(button);button.disabled=viewIndex<=0}
function navigateView(change){if(restoringView){change();return}rememberView();change();if(!viewReady)return;viewHistory.splice(viewIndex+1);viewHistory.push(viewSnapshot());viewIndex=viewHistory.length-1;history.pushState({dashboardView:viewIndex},'',viewHash());backState()}
function showTab(name,focus=false){if(name==='structure'){showTab('firms',focus);renderStructureDialog();return}if(name==='people')name='market';if(name==='transport')name='couriers';if(!tabs.some(b=>b.dataset.tab===name))name='overview';
 if(name==='statements'&&S.tab!==name)S.fsFirm=S.fsYear=null;
 S.tab=name;
 tabs.forEach(b=>{const on=b.dataset.tab===name;b.setAttribute('aria-selected',on);b.tabIndex=on?0:-1;if(on)document.title=b.textContent+' · Getränkemarkt Schweiz';if(on&&focus)b.focus();if(on&&window.innerWidth<=900){const n=b.parentElement,r=b.getBoundingClientRect(),nr=n.getBoundingClientRect();n.scrollLeft+=r.left-nr.left-(nr.width-r.width)/2}});
 $$('section[role=tabpanel]').forEach(p=>p.classList.toggle('active',p.id==='tab-'+name));render()}
function openTab(name,focus=false){navigateView(()=>{hideStructure();S.fmFirm=null;S.flow=null;if($('#flow').open)$('#flow').close();showTab(name,focus);window.scrollTo({top:0,behavior:'instant'})})}
function restoreView(index){const v=viewHistory[index];if(!v)return;restoringView=true;viewIndex=index;S.fmFirm=v.fmFirm;S.cmp=[...v.cmp];store.set('cmp',S.cmp);hideStructure();range={...v.range};syncRange();S.flow=null;if($('#flow').open)$('#flow').close();showTab(v.tab);if(v.flow)openFlow(v.flow.id,v.flow.year,v.flow.sel);if(v.structure)renderStructureDialog();backState();requestAnimationFrame(()=>{window.scrollTo({top:v.scroll,behavior:'instant'});$('#flow').scrollTop=v.flowScroll||0;$('#firm-window').scrollTop=v.firmScroll||0;$('#structure').scrollTop=v.structureScroll||0;restoringView=false})}
$('#view-back').onclick=()=>{if(viewIndex>0){rememberView();history.back()}};
window.addEventListener('scroll',()=>{if(viewReady&&!restoringView)viewHistory[viewIndex]=viewSnapshot()},{passive:true});
$('#firm-window').addEventListener('scroll',()=>{if(viewReady&&!restoringView)viewHistory[viewIndex]=viewSnapshot()},{passive:true});
$('#flow').addEventListener('scroll',()=>{if(viewReady&&!restoringView)viewHistory[viewIndex]=viewSnapshot()},{passive:true});
tabs.forEach((b,i)=>{b.id='t-'+b.dataset.tab;b.setAttribute('aria-controls','tab-'+b.dataset.tab);b.onclick=()=>openTab(b.dataset.tab);
 b.onkeydown=e=>{const k={ArrowRight:1,ArrowLeft:-1}[e.key];if(k&&!e.altKey){e.preventDefault();openTab(tabs[(i+k+tabs.length)%tabs.length].dataset.tab,true)}}});
window.addEventListener('popstate',e=>{if(Number.isInteger(e.state?.dashboardView)&&viewHistory[e.state.dashboardView])restoreView(e.state.dashboardView)});
window.addEventListener('hashchange',()=>{if(Number.isInteger(history.state?.dashboardView)&&viewHistory[history.state.dashboardView])return;const h=readHash();if(h.tab===S.tab&&h.from===range.from&&h.to===range.to&&h.firm===(S.fmFirm||null))return;rememberView();hideStructure();range={from:h.from,to:h.to};syncRange();S.fmFirm=h.firm;showTab(h.tab);S.flow=null;if($('#flow').open)$('#flow').close();window.scrollTo({top:0,behavior:'instant'});viewHistory.splice(viewIndex+1);viewHistory.push(viewSnapshot());viewIndex=viewHistory.length-1;history.replaceState({dashboardView:viewIndex},'',viewHash());backState()});

function hideStructure(){S.structure=false;if($('#structure').open)$('#structure').close()}
function renderStructureDialog(){S.structure=true;renderStructure();if(!$('#structure').open)$('#structure').showModal()}
function openStructure(){navigateView(()=>{showTab('firms');renderStructureDialog()})}
function closeStructure(){navigateView(hideStructure)}
$('#structure-open').onclick=openStructure;$('#structure-close').onclick=closeStructure;
$('#structure').addEventListener('cancel',e=>{e.preventDefault();closeStructure()});
$('#structure').addEventListener('scroll',()=>{if(viewReady&&!restoringView)viewHistory[viewIndex]=viewSnapshot()},{passive:true});

// --- charts --------------------------------------------------------------
const charts=[];
function destroy(){forgetCharts();while(charts.length)charts.pop().destroy()}
// Charts are built when they come near the screen: building all of a page at once made opening a firm slow.
const pendingCharts=new Map();
const chartWatcher=window.IntersectionObserver?new IntersectionObserver(seen=>seen.forEach(s=>{if(s.isIntersecting)buildPendingChart(s.target)}),{rootMargin:'400px',scrollMargin:'400px'}):null;
function buildPendingChart(el){const build=pendingCharts.get(el);if(!build)return;pendingCharts.delete(el);chartWatcher.unobserve(el);build()}
function forgetCharts(root){for(const el of [...pendingCharts.keys()])if(!root||root.contains(el)){pendingCharts.delete(el);chartWatcher.unobserve(el)}}
window.addEventListener('beforeprint',()=>[...pendingCharts.keys()].forEach(buildPendingChart));
function chart(id,cfg){const el=document.getElementById(id);if(!el)return;const old=window.Chart?.getChart(el);if(old){old.destroy();const k=charts.indexOf(old);if(k>=0)charts.splice(k,1)}
 // Skip cards that another view replaced and hid; animating thousands of points takes seconds.
 if(el.closest('.card')?.style?.display==='none')return;const heavy=cfg.data.datasets.reduce((n,d)=>n+(d.data?.length||0),0)>3000;el.setAttribute('role','img');el.setAttribute('aria-label',el.closest('.card')?.querySelector('h3')?.textContent||id);
 if(!window.Chart){charts.push(offlineChart(el,cfg));return}
 Chart.defaults.color=css('--muted');Chart.defaults.borderColor=css('--line');Chart.defaults.font.family='system-ui,-apple-system,Segoe UI,sans-serif';
 const o=cfg.options||{};Chart.defaults.locale='de-CH';cfg.options={responsive:true,maintainAspectRatio:false,animation:heavy||matchMedia('(prefers-reduced-motion: reduce)').matches?false:{duration:250},interaction:{mode:'index',intersect:false},...o,
  plugins:{...o.plugins,legend:{display:cfg.data.datasets.length>1,align:'start',...o.plugins?.legend,labels:{...legendLabels(),...o.plugins?.legend?.labels}},tooltip:{itemSort:(a,b)=>b.parsed.y-a.parsed.y,...o.plugins?.tooltip}}};
 applyUnits(id,cfg);const build=()=>charts.push(new Chart(el,cfg));if(!chartWatcher){build();return}pendingCharts.set(el,build);chartWatcher.unobserve(el);chartWatcher.observe(el)}
// Hover mode for side-by-side stacks: the bar nearest to the mouse decides which stack is shown.
if(window.Chart)Chart.Interaction.modes.stack=(chart,e,opts,useFinal)=>{const near=Chart.Interaction.modes.nearest(chart,e,{axis:'x',intersect:false},useFinal);if(!near.length)return[];
 const i=near[0].index,key=d=>d.stack??'',st=key(chart.data.datasets[near[0].datasetIndex]);
 return chart.data.datasets.flatMap((d,di)=>key(d)===st&&chart.isDatasetVisible(di)?[{element:chart.getDatasetMeta(di).data[i],datasetIndex:di,index:i}]:[])};
// Axis titles and tooltip units per chart. Spec 'Titel|Tooltip-Einheit'; '~' = plain number, CHF and (%) are formatted.
const CHART_UNITS={'ov-profit':{y:'CHF',y2:'Service-Level (%)'},'ov-firms':{y:'Anzahl Firmen'},'ov-cats':{y:'Marktanteil (%)'},
'mk-channel':{y:'Anteil (%)'},'mk-marketing':{y:'CHF',y2:'Bekanntheit (%)'},'mk-brand-share':{y:'Marktanteil (%)'},'mk-brand-rep':{y:'Reputation (%)'},
'mk-index':{y:'Index (Jahr 1 = 1)|'},'mk-fx':{y:'CHF pro EUR|CHF',y2:'Export (Einheiten)|Einheiten'},'mk-price':{y:'CHF pro Einheit',x:'Einkommensstufe'},
'cd-money':{y:'CHF'},'bd-equity':{y:'CHF'},'bd-share':{y:'Marktanteil (%)'},'bd-balances':{y:'CHF'},'bd-customers':{y:'Anzahl Kunden'},'bd-income':{y:'CHF'},
'fd-cost':{y:'CHF'},'fd-cash':{y:'CHF'},'fd-stock':{y:'Einheiten'},'fd-rep':{y:'Reputation / Qualität (%)'},
'ch-margin':{y:'Marge (%)'},'ch-util':{y:'Auslastung (%)'},'ch-lost':{y:'Verlorene Verkäufe (Einheiten)|Einheiten'},'ch-bull':{y:'Bullwhip-Faktor|'},
'ch-transport':{y:'CHF',y2:'Treibstoffindex|'},'ch-service':{y:'Anzahl Firmen',y2:'Geschädigte Einheiten|Einheiten'},'ch-build':{y:'Anzahl Ausbauten / Standorte'},
'fi-stakes':{y:'Anzahl Beteiligungen',y2:'Dividenden (CHF)'},'fi-policy':{y:'Zins, Teuerung, Lücke (%)'},'fi-bank-equity':{y:'CHF'},'fi-bank-balances':{y:'CHF'},'fi-firm-cash':{y:'CHF'},
'fi-labor':{y:'Anzahl Stellen / Arbeitskräfte|',y2:'Lohnindex|'},'fi-negative':{y:'CHF'},'fi-debt':{y:'CHF'},'fi-interest':{y:'CHF'},'fi-churn':{y:'Anzahl Firmen / Wechsel|'},'fi-hhi':{y:'HHI-Index|'},
'fi-rnd':{y:'CHF'},'rd-spend':{y:'CHF'},'rd-count':{y:'Anzahl Projekte'},'st-off':{y:'Anzahl Straftaten'},'st-money':{y:'CHF'},'st-tko':{y:'Anzahl Fälle'},
'ba-loans':{y:'CHF'},'ba-new':{y:'CHF',y2:'Anzahl Neukredite'},'ba-defaults':{y:'CHF'},'ba-interest':{y:'CHF'},'ba-deposit':{y:'CHF'},'fi-pd':{y:'CHF',y2:'Gewinnvortrag (CHF)'},'ba-leasing':{y:'CHF',y2:'Anzahl Leasingverträge'},
'ct-share':{y:'Anteil (%)'},'ct-flow':{y:'Anzahl Verträge'},
'el-chart':{y:'~Strompreisindex (%)',y2:'CHF'},'tr-shares':{y:'~Anteil am Transport (%)'},'tr-delay':{y:'Verzögerung (Tage)'},
'tr-fleet':{y:'Anzahl Lastwagen'},'tr-dealer-rev':{y:'CHF'},'tr-dealer-jobs':{y:'Anzahl Aufträge / Verträge'},'tr-carrier-fleet':{y:'Anzahl Lastwagen'},'tr-carrier-cost':{y:'CHF'},'tr-flow':{y:'Anzahl Lastwagen'},'tr-price':{y:'CHF'}};
// Decimals needed so that neighbouring ticks (spaced by step) never print the same text.
const stepDigits=s=>{let d=0;while(d<6&&Math.abs(s*10**d-Math.round(s*10**d))>1e-6*s*10**d)d++;return d};
// Common tick formatter. CHF ticks are short ("5 Mia.") because the axis title already says CHF.
const tickFmt=kind=>{const fn=(v,i,ticks)=>{if(kind==='int')return Number.isInteger(v)?nf(v):'';
 const gaps=(ticks||[]).slice(1).map((t,k)=>Math.abs(t.value-ticks[k].value)).filter(g=>g>0),step=gaps.length?Math.min(...gaps):Math.abs(v)||1;
 if(kind==='pct')return nf(v*100,stepDigits(step*100))+'%';
 const a=Math.abs(v),u=kind!=='chf'?1:a>=1e9?1e9:a>=1e6?1e6:1;return nf(v/u,stepDigits(step/u))+(u===1e9?' Mia.':u===1e6?' Mio.':'')};fn.kind=kind;return fn};
const unitFmt=spec=>{let [t,sfx]=String(spec).split('|');const raw=t[0]==='~';if(raw)t=t.slice(1);
 if(!raw&&/^(Mio\. )?CHF|\(CHF\)$/.test(t))return chf;if(!raw&&/\(%\)$|^%$/.test(t))return pct;
 if(sfx===undefined){const m=t.match(/\(([^)]+)\)$/);sfx=m?m[1]:/^Anzahl/.test(t)?'':t}
 return v=>nf(v,Number.isInteger(v)?0:Math.abs(v)<10?2:1)+(sfx?' '+sfx:'')};
function applyUnits(id,cfg){const u=cfg.units||CHART_UNITS[id],o=cfg.options,sc=o.scales=o.scales||{},lab=cfg.data.labels||[];
 if(u)for(const [ax,spec] of Object.entries(u)){const title=String(spec).split('|')[0].replace(/^~/,'');sc[ax]={...(sc[ax]||{}),title:{display:true,text:title}};
  if(ax!=='x'){const f=unitFmt(spec),t=sc[ax].ticks||{},kind=/^Anzahl/.test(title)?'int':f===chf?'chf':f===pct?'pct':'num';
   if(kind==='int')sc[ax].ticks={...t,precision:0,callback:tickFmt(kind)};
   else if(!t.callback||t.callback.kind==='num')sc[ax].ticks={...t,callback:tickFmt(kind)}}}
 for(const [k,a] of Object.entries(sc)){const kind=a.ticks?.callback?.kind;if(kind==='chf'&&!a.title)a.title={display:true,text:'CHF'};
  // Stacked shares that add up to 100 % (give or take rounding) must not open an axis up to 110 %.
  if(kind==='pct'&&a.stacked&&a.max==null){const sum={};for(const d of cfg.data.datasets||[])if((d.yAxisID||'y')===k)(d.data||[]).forEach((v,i)=>{const key=i+'|'+(d.stack??'');sum[key]=(sum[key]||0)+(+v||0)});
   const top=Math.max(0,...Object.values(sum));if(top>.995&&top<1.005)a.max=1}}
 if(!(u&&u.x)&&!sc.x?.title&&lab.length&&lab.every(l=>typeof l==='number'))sc.x={...(sc.x||{}),title:{display:true,text:'Jahr'}};
 if(u&&!o.plugins?.tooltip?.callbacks?.label){const p=o.plugins=o.plugins||{};p.tooltip={itemSort:(a,b)=>b.parsed.y-a.parsed.y,...(p.tooltip||{})};
  p.tooltip.callbacks={...(p.tooltip.callbacks||{}),label:c=>{const spec=u[c.dataset.yAxisID||'y'],v=c.parsed.y;return c.dataset.label+': '+(v==null?'–':spec?unitFmt(spec)(v):nf(v,2))}}}}
const fmtAxis=f=>({ticks:{callback:tickFmt(f==='chf'||f==='pct'?f:'num')}});
function lines(id,series,{fmt,stacked,area}={}){const s=sys();chart(id,{type:'line',data:{labels:s.map(x=>x.year),datasets:series.map((d,i)=>({label:d.label,data:s.map(d.get),borderColor:d.color||pal()[i%12],backgroundColor:(d.color||pal()[i%12])+(area?'55':'22'),fill:area?'stack':false,pointRadius:0,borderWidth:2,tension:.2,yAxisID:d.axis||'y'}))},
 options:{...(fmt==='chf'?{plugins:{tooltip:{callbacks:{label:c=>`${c.dataset.label}: ${chf(c.parsed.y)}`}}}}:{}),scales:{x:{grid:{display:false}},y:{stacked:!!stacked,...fmtAxis(fmt),...(stacked&&fmt==='pct'?{min:0}:{})},...(series.some(d=>d.axis==='y2')?{y2:{position:'right',grid:{display:false},...fmtAxis(series.find(d=>d.axis==='y2').fmt)}}:{})}}})}
const byStage=(prefix,fmt)=>STAGES.map(s=>({label:STAGE[s],get:x=>x[prefix+s],color:stageColor()[s],fmt}));
// Like byStage, but from the firms themselves so restaurants (Gastronomie) get their own line.
const inYear=(f,y,strict)=>f.entry_year<=y&&(!f.exit_year||(strict?f.exit_year>y:f.exit_year>=y));
const groupSum=(g,y,get,strict)=>Object.values(D.firms).filter(f=>fmGroup(f)===g&&inYear(f,y,strict)).reduce((a,f)=>{const r=f.yearly.find(r=>r.year===y);return a+(r?get(r):0)},0);
// Stage totals stay as booked; only the retail total is split by the restaurants' share of it.
const gastroShare=(y,get,strict)=>{const g=groupSum('restaurant',y,get,strict),a=g+groupSum('retailer',y,get,strict);return a?g/a:0};
const byGroup=(prefix,get,fmt,strict)=>FM_GROUPS.filter(g=>g!=='bank'&&g!=='courier').map(g=>({label:fmGroupLabel(g),color:stageColor()[g],fmt,
 get:x=>g==='restaurant'?x[prefix+'retailer']*gastroShare(x.year,get,strict):g==='retailer'?x[prefix+'retailer']*(1-gastroShare(x.year,get,strict)):x[prefix+g]}));

document.addEventListener('click',e=>{const link=e.target.closest('[data-bank]');if(link){e.preventDefault();e.stopPropagation();showActor('bank:'+link.dataset.bank)}},true);
// --- helpers -------------------------------------------------------------
const sumBy=(arr,k)=>arr.reduce((a,x)=>a+(+x[k]||0),0);
const kpi=(label,value,note='',cls='')=>`<div class="kpi"><span>${esc(label)}</span><b>${value}</b><small class="${cls}">${note}</small></div>`;
function trend(a,b,fmt=pct){if(a==null||b==null||!isFinite(a)||!a)return['',''];const d=(b-a)/Math.abs(a);return[`${d>=0?'▲':'▼'} ${d>=0?growth(d):pct(-d)} seit Jahr ${range.from}`,d>=0?'up':'down']}
const evs=()=>D.events.filter(e=>inRange(e.year));
const firmProfit=id=>firm(id).yearly.filter(y=>inRange(y.year)).reduce((a,y)=>a+(y.profit||0),0);
// Reference for a firm KPI: mean of the active firms of the same group in that year and the rank in it.
// Coloured only when the value is more than 10 % away from the mean.
function peerNote(f,year,get,fmt){const peers=Object.values(D.firms).filter(p=>fmGroup(p)===fmGroup(f)&&activeInYear(p,year)&&p.yearly.some(r=>r.year===year));
 const v=get(f),vals=peers.map(get).filter(x=>x!=null&&!isNaN(x));if(!peers.includes(f)||v==null||isNaN(v)||vals.length<2)return['',''];
 const mean=vals.reduce((a,x)=>a+x,0)/vals.length,gap=v-mean;
 return[`Schnitt ${fmt(mean)} · Rang ${1+vals.filter(x=>x>v).length} von ${vals.length}`,Math.abs(gap)>.1*Math.abs(mean)?(gap>0?'up':'down'):'']}
const status=f=>f.exit_year?`<span class="badge off">Jahr ${f.entry_year||1}–${f.exit_year}, ausgeschieden</span>`:`<span class="badge ok">aktiv seit Jahr ${f.entry_year||1}</span>`;
const empty=msg=>`<div class="empty">${esc(msg)}</div>`;
function firmRows(ids,cols){return ids.map(id=>`<tr class="click" data-firm="${esc(id)}">${cols(firm(id))}</tr>`).join('')}
function wireFirmLinks(root){root.querySelectorAll('[data-firm]').forEach(r=>{r.tabIndex=0;const go=e=>{e?.preventDefault();e?.stopPropagation?.();showActor(r.dataset.firm)};r.onclick=go;r.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();go()}}})}

__INSIGHTS__
__BOTTLENECKS__
__LOOK__
// --- Überblick -----------------------------------------------------------
function renderOverview(){const s=sys(),first=s[0],last=s.at(-1);const e=evs();
 const active=STAGES.reduce((a,st)=>a+(last['active_firms_'+st]||0),0);
 const [pt,pc]=trend(first.total_profit,last.total_profit);
 $('#ov-kpis').innerHTML=[kpi('Gewinn aller Firmen (Jahr '+last.year+')',chf(last.total_profit),pt,pc),kpi('Service-Level im Schnitt',pct(s.reduce((a,x)=>a+x.service_level,0)/s.length),'Anteil der bedienten Nachfrage'),
  kpi('Aktive Firmen am Ende',nf(active),[[(last.active_firms_retailer||0)-(last.active_restaurants||0),'Läden'],[last.active_restaurants,'Gastro'],[last.active_firms_wholesaler,'Grosshandel'],[last.active_firms_distributor,'Verteilung'],[last.active_firms_factory,'Hersteller']].map(([n,l])=>(n||0)+' '+l).join(', ')),kpi('Markteintritte',nf(sumBy(s,'market_entries')),'im Zeitraum'),
  kpi('Konkurse',nf(sumBy(s,'bankruptcies')),nf(sumBy(s,'takeovers'))+' Übernahmen'),kpi('Preisindex',nf(last.price_index,2,2),'Jahr 1 = 1.00')].join('');
 renderInsights();
 const ss=sys();chart('ov-profit',{type:'bar',data:{labels:ss.map(x=>x.year),datasets:[{label:'Gewinn (CHF)',data:ss.map(x=>x.total_profit),backgroundColor:ss.map(x=>x.total_profit>=0?pal()[0]+'aa':css('--bad')+'aa'),yAxisID:'y',order:2},{type:'line',label:'Service-Level (%)',data:ss.map(x=>x.service_level),borderColor:pal()[1],pointRadius:0,borderWidth:2,yAxisID:'y2',order:1}]},
  options:{scales:{x:{grid:{display:false}},y:fmtAxis('chf'),y2:{position:'right',min:0,max:1,grid:{display:false},...fmtAxis('pct')}}}});
 lines('ov-firms',byGroup('active_firms_',()=>1,undefined,true),{});
 lines('ov-cats',Object.keys(CAT).map(c=>({label:CAT[c],get:x=>x['share_'+c],color:catColor()[c]})),{fmt:'pct',stacked:true,area:true});
 const ranked=Object.keys(D.firms).map(id=>[id,firmProfit(id)]).sort((a,b)=>b[1]-a[1]);
 const head='<thead><tr><th>Firma</th><th>Stufe</th><th class="num">Gewinn</th><th>Status</th></tr></thead>';
 const row=([id,p])=>`<tr class="click" data-firm="${esc(id)}"><td><span class="dot" style="background:${stageColor()[fmGroup(firm(id))]}"></span>${actorLabel(id)}</td><td>${stageLabel(firm(id))}</td><td class="num" data-value="${p}">${chf(p)}</td><td>${status(firm(id))}</td></tr>`;
 $('#ov-top').innerHTML=head+'<tbody>'+ranked.slice(0,6).map(row).join('')+'</tbody>';
 $('#ov-flop').innerHTML=head+'<tbody>'+ranked.slice(-6).reverse().map(row).join('')+'</tbody>';
 wireFirmLinks($('#ov-top'));wireFirmLinks($('#ov-flop'));
 const key=e.filter(x=>KEY_EVENTS.has(x.event)).slice(-12).reverse();
 $('#ov-events').innerHTML=key.length?key.map(x=>`<li><span class="yr">Jahr ${x.year}</span><span><b>${esc(EVENT[x.event]||x.event)}</b>${x.firm?' · '+esc(fname(x.firm)):''} <span class="badge">${esc(x.event==='trend_change'?trendText(x.details):pretty(x.details))}</span></span></li>`).join(''):'<li>Im gewählten Zeitraum gab es keine grossen Ereignisse.</li>'}

// --- Markt & Kunden ------------------------------------------------------
function renderPhase10Market(){lines('mk-channel',[{label:'Anteil Menge',get:x=>x.restaurant_unit_share},{label:'Anteil Umsatz',get:x=>x.restaurant_revenue_share}],{fmt:'pct'});
 const rows=(D.brands||[]).filter(r=>inRange(r.year)&&r.awareness!=null);const s=sys();if(!rows.length)return;const last=Math.max(...rows.map(r=>r.year));
 const top=rows.filter(r=>r.year===last).sort((a,b)=>b.awareness-a.awareness).slice(0,4);const yrs=s.map(x=>x.year);
 chart('mk-marketing',{type:'bar',data:{labels:yrs,datasets:[{label:'Marketing (CHF)',data:s.map(x=>x.marketing_spend),backgroundColor:pal()[3]+'88',yAxisID:'y',order:2},...top.map((t,i)=>({type:'line',label:t.name,data:yrs.map(y=>(rows.find(r=>r.year===y&&r.brand===t.brand)||{}).awareness??null),borderColor:pal()[i],pointRadius:0,yAxisID:'y2',order:1}))]},
  options:{scales:{x:{grid:{display:false}},y:fmtAxis('chf'),y2:{position:'right',min:0,max:1,grid:{display:false},...fmtAxis('pct')}}}})}
function renderMarket(){renderPhase10Market();const rows=(D.brands||[]).filter(r=>inRange(r.year));const yrs=[...new Set(rows.map(r=>r.year))];
 if(rows.length){const last=yrs.at(-1);const top=rows.filter(r=>r.year===last).sort((a,b)=>b.market_share-a.market_share).slice(0,8).map(r=>r.brand);const nm=id=>rows.find(r=>r.brand===id).name;
  const val=(y,id,k)=>(rows.find(r=>r.year===y&&r.brand===id)||{})[k]??null;
  const shareSets=top.map((id,i)=>({label:nm(id),data:yrs.map(y=>val(y,id,'market_share')),borderColor:pal()[i],backgroundColor:pal()[i]+'55',fill:'stack',pointRadius:0}));
  shareSets.push({label:'Übrige',data:yrs.map(y=>1-top.reduce((a,id)=>a+(val(y,id,'market_share')||0),0)),borderColor:css('--muted'),backgroundColor:css('--muted')+'33',fill:'stack',pointRadius:0});
  chart('mk-brand-share',{type:'line',data:{labels:yrs,datasets:shareSets},options:{scales:{y:{stacked:true,min:0,max:1,...fmtAxis('pct')}}}});
  chart('mk-brand-rep',{type:'line',data:{labels:yrs,datasets:top.map((id,i)=>({label:nm(id),data:yrs.map(y=>val(y,id,'reputation')),borderColor:pal()[i],pointRadius:0,borderWidth:2}))},options:{scales:{y:fmtAxis('pct')}}})}
 const wished=sys().some(x=>x.wanted_beer>0);document.getElementById('mk-wish-card').hidden=!wished;
 if(wished)lines('mk-wish',Object.keys(CAT).map(c=>({label:CAT[c],get:x=>x['wanted_'+c]>0?x['share_'+c]/x['wanted_'+c]:null,color:catColor()[c]})),{fmt:'pct'});
 lines('mk-index',[{label:'Preisindex',get:x=>x.price_index},{label:'Bevölkerung',get:x=>x.population_index}]);
 lines('mk-fx',[{label:'CHF pro EUR',get:x=>x.fx_rate},{label:'Export (Einheiten)',get:x=>x.export_units,axis:'y2'}]);
 const cls=(D.classes||[]).filter(r=>inRange(r.year));
 if(cls.length){const last=Math.max(...cls.map(r=>r.year)),cur=cls.filter(r=>r.year===last);const ages=['18-34','35-64','65+'];
  const cell=(inc,age)=>{const m=cur.filter(r=>r.consumer_class.startsWith('income_'+inc+'_'+age));const d=sumBy(m,'demand'),n=sumBy(m,'no_purchase');return d?n/d:0};
  $('#mk-heat').innerHTML=`<table class="heat"><thead><tr><th>Einkommen</th>${ages.map(a=>`<th>${a} J.</th>`).join('')}</tr></thead><tbody>${[1,2,3,4,5].map(i=>`<tr><td class="lbl">Stufe ${i}${i===1?' (tief)':i===5?' (hoch)':''}</td>${ages.map(a=>{const v=cell(i,a);return`<td style="background:${css('--accent')}${Math.round(Math.min(1,v*1.5)*200).toString(16).padStart(2,'0')}">${pct(v)}</td>`}).join('')}</tr>`).join('')}</tbody></table>`;
  const price=[1,2,3,4,5].map(i=>{const m=cur.filter(r=>r.consumer_class.startsWith('income_'+i+'_'));const b=sumBy(m,'bought');return b?m.reduce((a,r)=>a+r.avg_price_paid*r.bought,0)/b:null});
  chart('mk-price',{type:'bar',data:{labels:['Stufe 1','Stufe 2','Stufe 3','Stufe 4','Stufe 5'],datasets:[{label:'CHF pro Einheit',data:price,backgroundColor:pal()[0]+'bb'}]},options:{scales:{y:fmtAxis()}}})}
 else $('#mk-heat').innerHTML=empty('Dieser Lauf nutzt das alte Nachfragemodell ohne Kundenklassen.');
 const tr=evs().filter(e=>e.event==='trend_change');
 $('#mk-trends').innerHTML=tr.length?tr.map(e=>`<li><span class="yr">Jahr ${e.year}</span><span>${esc(trendText(e.details))}</span></li>`).join(''):'<li>Kein Trendwechsel im gewählten Zeitraum.</li>'}

// --- Firmen --------------------------------------------------------------
// Bank keys are namespaced only in the UI; simulation IDs remain unchanged.
// D never changes, so the actor maps are built once (they are read in every table cell).
function bankActors(){if(bankActors.cache)return bankActors.cache;const actors={};for(const r of D.banks||[]){const key='bank:'+r.bank_id;
 if(!actors[key])actors[key]={id:key,bank_id:r.bank_id,name:r.name,stage:'bank',entry_year:Math.max(1,r.founded_year||r.year),exit_year:null,yearly:[]};
 const f=actors[key];f.yearly.push(r);if(!r.active)f.exit_year=f.exit_year==null?r.year:Math.min(f.exit_year,r.year)}
 for(const f of Object.values(actors))f.yearly.sort((a,b)=>a.year-b.year);return bankActors.cache=actors}
// A firm, bank or courier opens in a window above the current tab. S.fmFirm says which one, null = closed.
function showActor(id){navigateView(()=>{hideStructure();S.fmFirm=S.lastFirm=bankActors()['bank:'+id]?'bank:'+id:id;S.flow=null;if($('#flow').open)$('#flow').close();syncFirmWindow();$('#firm-window').scrollTop=0})}
function closeActor(){navigateView(()=>{S.fmFirm=null;syncFirmWindow()})}
function destroyIn(root){forgetCharts(root);for(let i=charts.length-1;i>=0;i--)if(charts[i].canvas&&root.contains(charts[i].canvas))charts.splice(i,1)[0].destroy()}
function syncFirmWindow(){const w=$('#firm-window'),id=S.fmFirm;
 $$('#fm-table tr[data-actor]').forEach(r=>r.classList.toggle('current',r.dataset.actor===id));
 if(!id){destroyIn(w);$('#fm-detail').innerHTML='';if(w.open)w.close();return}
 if(!w.open)w.showModal();renderFirmDetail()}
$('#firm-window').addEventListener('cancel',e=>{e.preventDefault();closeActor()});
$('#firm-window').addEventListener('click',e=>{if(e.target.id==='firm-window')closeActor()});
$('#firm-window').addEventListener('keydown',e=>{if(e.altKey||e.ctrlKey||e.metaKey||e.target.closest('input,select,textarea,[data-stage]'))return;
 const b=e.key==='ArrowLeft'?$('#fw-prev'):e.key==='ArrowRight'?$('#fw-next'):null;if(b&&!b.disabled){e.preventDefault();b.click()}});
function bankRatio(b){const assets=Math.max(b.loans||0,(b.deposits||0)+(b.equity||0));return assets>0?b.equity/assets:null}
function bankLink(id,name){return `<a href="#firms" data-bank="${esc(id)}">${esc(name)}</a>`}
function actorLabel(id){const bank=bankActors()[id]||bankActors()['bank:'+id];return bank?bankLink(bank.bank_id,bank.name):esc(fname(id))}
function wireBankLinks(root){root.querySelectorAll('[data-bank]').forEach(r=>{r.tabIndex=0;const go=e=>{e?.preventDefault();e?.stopPropagation();showActor('bank:'+r.dataset.bank)};r.onclick=go;r.onkeydown=e=>{if(e.key==='Enter'||e.key===' ')go(e)}})}
function eventList(rows){return rows.length?rows.slice().reverse().map(e=>`<li><span class="yr">Jahr ${e.year}</span><span><b>${esc(EVENT[e.event]||e.event)}</b> ${esc(pretty(e.details))}${eventExtra(e)}</span></li>`).join(''):'<li>Keine Ereignisse im Zeitraum.</li>'}
function renderFirms(){
 $('#fm-stage').innerHTML=FM_GROUPS.map(s=>`<button class="chip" data-s="${s}" aria-pressed="${S.fmStage.has(s)}"><span class="dot" style="background:${stageColor()[s]}"></span>${fmGroupLabel(s)}</button>`).join('');
 $('#fm-status').innerHTML=[['all','Alle'],['active','Aktiv'],['exited','Ausgeschieden']].map(([k,l])=>`<button class="chip" data-st="${k}" aria-pressed="${S.fmStatus===k}">${l}</button>`).join('');
 $$('#fm-stage .chip').forEach(c=>c.onclick=()=>{const s=c.dataset.s;S.fmStage.has(s)?S.fmStage.delete(s):S.fmStage.add(s);renderFirms()});
 $$('#fm-status .chip').forEach(c=>c.onclick=()=>{S.fmStatus=c.dataset.st;renderFirms()});
 const q=$('#fm-search').value.trim().toLowerCase(),actors={...D.firms,...bankActors(),...courierActors()};
 const cols=[['name','Firma / Bank / Kurier'],['stage','Stufe'],['category','Kategorie'],['region','Region'],['arch','Archetyp'],['revenue','Umsatz im Zeitraum',1],['profit','Gewinn im Zeitraum',1],['cash','Cash / Eigenkapital am Ende',1],['share','Marktanteil',1],['status','Status']];
 const exited=f=>f.exit_year!=null&&f.exit_year<=range.to;
 let ids=Object.keys(actors).filter(id=>{const f=actors[id];return f.entry_year<=range.to&&S.fmStage.has(fmGroup(f))&&(S.fmStatus==='all'||(S.fmStatus==='active')===!exited(f))&&(!q||f.name.toLowerCase().includes(q)||id.toLowerCase().includes(q))});
 const val=(id,k)=>{const f=actors[id],bank=f.stage==='bank',cour=f.stage==='courier',y=f.yearly.filter(r=>inRange(r.year)),l=y.at(-1)||{},gone=exited(f)&&f.exit_year<range.from;return{name:f.name,stage:FM_GROUPS.indexOf(fmGroup(f)),category:catLabel(f),region:f.region||'–',arch:bank||cour?'–':l.archetype||f.archetype,revenue:gone?null:sumBy(y,'revenue'),profit:gone?null:sumBy(y,'profit'),cash:bank?l.equity:l.cash,share:bank?l.deposit_share:l.market_share,status:exited(f)?f.exit_year:0}[k]};
 const [sk,sd]=S.fmSort;ids.sort((a,b)=>{const x=val(a,sk),y=val(b,sk);return x==null?y==null?0:1:y==null?-1:(x>y?1:x<y?-1:0)*sd});
 S.fmIds=ids;
 $('#fm-table').innerHTML=`<thead><tr>${cols.map(([k,l,n])=>`<th class="sort ${n?'num':''} ${sk===k?(sd>0?'asc':'desc'):''}" data-k="${k}" tabindex="0">${l}</th>`).join('')}</tr></thead><tbody>${ids.length?ids.map(id=>{const f=actors[id],bank=f.stage==='bank';return`<tr class="click ${S.fmFirm===id?'current':''}" data-actor="${esc(id)}"><td><span class="dot" style="background:${stageColor()[fmGroup(f)]}"></span>${esc(f.name)}</td><td>${esc(fmGroupLabel(fmGroup(f)))}</td><td>${esc(catLabel(f))}${f.importer?' (Import)':''}</td><td>${esc(REGION[f.region]||val(id,'region'))}</td><td>${esc(ARCH[val(id,'arch')]||val(id,'arch'))}</td><td class="num" data-value="${val(id,'revenue')}">${chf(val(id,'revenue'))}</td><td class="num" data-value="${val(id,'profit')}">${chf(val(id,'profit'))}</td><td class="num" data-value="${val(id,'cash')}">${chf(val(id,'cash'))}</td><td class="num" data-value="${val(id,'share')==null?'':(val(id,'share'))*100}">${pct(val(id,'share'))}${bank?'<small> Einlagen</small>':''}</td><td><span class="badge ${exited(f)?'off':'ok'}">${exited(f)?(bank?'pleite':'ausgeschieden')+' in Jahr '+f.exit_year:'aktiv'}</span><small> im Markt seit Jahr ${f.entry_year}</small></td></tr>`}).join(''):`<tr><td colspan="10">${empty('Keine Firma, Bank oder Kurier passt zu Suche und Filter.')}</td></tr>`}</tbody>`;
 $$('#fm-table th.sort').forEach(th=>{const go=()=>{const k=th.dataset.k;S.fmSort=[k,S.fmSort[0]===k?-S.fmSort[1]:(['name','stage','category','region','arch'].includes(k)?1:-1)];renderFirms()};th.onclick=go;th.onkeydown=e=>{if(e.key==='Enter')go()}});
 $$('#fm-table tr[data-actor]').forEach(r=>{r.tabIndex=0;const go=()=>{showActor(r.dataset.actor)};r.onclick=go;r.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();go()}}});}
// Couriers come from the carrier reports; keys are namespaced only in the UI.
function courierActors(){if(courierActors.cache)return courierActors.cache;const actors={},total={};for(const r of D.carriers||[])total[r.year]=(total[r.year]||0)+(+r.units||0);
 for(const r of (D.carriers||[]).filter(r=>r.kind==='courier')){const key='courier:'+r.carrier;
  if(!actors[key])actors[key]={id:key,courier_id:r.carrier,name:r.name,stage:'courier',entry_year:r.year,exit_year:null,yearly:[]};
  actors[key].yearly.push({...r,market_share:total[r.year]?(+r.units||0)/total[r.year]:null})}
 for(const f of Object.values(actors)){f.yearly.sort((a,b)=>a.year-b.year);f.entry_year=f.yearly[0].year;const last=f.yearly.at(-1).year;f.exit_year=last<D.meta.years?last+1:null}
 return courierActors.cache=actors}
function renderCourierDetail(id){const root=$('#fm-detail'),f=courierActors()['courier:'+id];if(!f){root.innerHTML=empty('Kein Kurier ausgewählt.');return}
 const y=f.yearly.filter(r=>inRange(r.year)),last=y.at(-1),gone=f.exit_year!=null&&f.exit_year<=range.to;
 if(!last){root.innerHTML=empty('Dieser Kurier war im gewählten Zeitraum nicht aktiv.');return}
 root.innerHTML=`<div class="card"><div class="detail-head"><button class="btn" data-close-actor aria-label="Detailansicht schliessen">✕</button><h2>${esc(f.name)}</h2><span class="badge">Kurier</span><span class="badge ${gone?'off':'ok'}">${gone?'ausgeschieden in Jahr '+f.exit_year:'aktiv'}</span></div><p class="hint">Im Markt seit Jahr ${f.entry_year} · Regionen: ${esc(String(last.regions||'').split(';').map(r=>REGION[r]||r).join(', ')||'–')}</p>
 <div class="kpis">${kpi('Umsatz',chf(last.revenue))}${kpi('Gewinn',chf(last.profit))}${kpi('Cash',chf(last.cash))}${kpi('Anteil am Transport',pct(last.market_share))}${kpi('Auslastung',pct(last.utilization))}</div>
 <div class="grid"><div class="card wide"><h3>Umsatz und Gewinn</h3><div class="chart"><canvas id="cd-money"></canvas></div></div></div></div>`;
 lines('cd-money',[['revenue','Umsatz'],['profit','Gewinn']].map(([key,label])=>({label,get:x=>y.find(r=>r.year===x.year)?.[key]??null})),{fmt:'chf'})}
function renderBankDetail(id){const root=$('#fm-detail'),f=bankActors()['bank:'+id];if(!f){root.innerHTML=empty('Keine Bank ausgewählt.');return}
 const y=f.yearly.filter(r=>inRange(r.year)),last=y.at(-1),failed=f.exit_year!=null&&f.exit_year<=range.to,latest=f.yearly.filter(r=>r.year<=range.to).at(-1);
 if(!latest){root.innerHTML=empty('Diese Bank war im gewählten Zeitraum noch nicht gegründet.');return}
 root.innerHTML=`<div class="card"><div class="detail-head"><button class="btn" data-close-actor aria-label="Detailansicht schliessen">✕</button><h2>${esc(f.name)}</h2><span class="badge">Bank</span><span class="badge ${failed?'off':'ok'}">${failed?'pleite seit Jahr '+f.exit_year:'aktiv'}</span></div><p class="hint">Gegründet in Jahr ${f.entry_year} · Zinsmarge ${pct(latest.margin)}${last?' · Letzter Bericht im Zeitraum: Jahr '+last.year:''}</p>
 <div class="kpis">${kpi('Eigenkapital',chf(last?.equity))}${kpi('Eigenkapitalquote',pct(last?bankRatio(last):null))}${kpi('Marktanteil Einlagen',pct(last?.deposit_share))}${kpi('Marktanteil Kredite',pct(last?.loan_share))}${kpi('Kunden',last?nf(last.customers):'–',last?nf(last.house_customers)+' davon Hausbank-Kunden':'')}${kpi('Gewinn im letzten Jahr',chf(y.find(r=>r.year===range.to)?.profit))}</div>
 <p class="hint">Eigenkapitalquote = Eigenkapital / Bilanzsumme. Bilanzsumme = grösserer Wert aus Krediten oder Einlagen + Eigenkapital. Marktanteile beziehen sich auf aktive Banken.</p>
 ${last?'':empty('Keine Bankberichte im gewählten Zeitraum.')}<div class="grid">
 ${[['bd-equity','Eigenkapital und Gewinn'],['bd-share','Marktanteil Einlagen und Kredite'],['bd-balances','Kredite und Einlagen'],['bd-income','Erfolgsrechnung'],['bd-customers','Anzahl Kunden']].map(([cid,title])=>`<div class="card"><h3>${title}</h3><div class="chart"><canvas id="${cid}"></canvas></div></div>`).join('')}
 <div class="card"><h3>Kunden im letzten Jahr des Zeitraums</h3><ul class="list" id="bd-customer-list" style="max-height:280px;overflow:auto"></ul></div>
 <div class="card wide"><h3>Ereignisse dieser Bank</h3><ul class="list" id="bd-events" style="max-height:280px;overflow:auto"></ul></div></div></div>`;
 const series=entries=>entries.map(([key,label])=>({label,get:x=>y.find(r=>r.year===x.year)?.[key]??null}));
 lines('bd-equity',series([['equity','Eigenkapital'],['profit','Gewinn']]),{fmt:'chf'});
 lines('bd-share',series([['deposit_share','Einlagen'],['loan_share','Kredite']]),{fmt:'pct'});
 lines('bd-balances',series([['loans','Kredite'],['deposits','Einlagen']]),{fmt:'chf'});
 lines('bd-customers',series([['customers','Kunden'],['house_customers','Davon Hausbank-Kunden']]));
 const costs=[['interest_income','Kreditzinsen',1],['fee_income','Gebühren',1],['interest_expense','Einlagezinsen',-1],['refinancing_cost','Refinanzierung SNB',-1],['operating_cost','Betriebskosten',-1],['write_offs','Abschreibungen',-1]];
 chart('bd-income',{type:'bar',data:{labels:y.map(r=>r.year),datasets:costs.map(([key,label,sign],i)=>({label,data:y.map(r=>sign*(r[key]||0)),backgroundColor:pal()[i],stack:'income'}))},options:{scales:{x:{stacked:true},y:{stacked:true,...fmtAxis('chf')}},plugins:{tooltip:{callbacks:{label:c=>c.dataset.label+': '+chf(c.parsed.y)}}}}});
 const end=y.find(r=>r.year===range.to),customers=end?.customer_ids||[];
 $('#bd-customer-list').innerHTML=customers.length?customers.map(fid=>`<li><a href="#firms" data-firm="${esc(fid)}">${actorLabel(fid)}</a><span class="badge">${(end.house_customer_ids||[]).includes(fid)?'Hausbank':'Zweitkonto'}</span></li>`).join(''):'<li>Keine Kunden im letzten Jahr des Zeitraums.</li>';wireFirmLinks($('#bd-customer-list'));
 $('#bd-events').innerHTML=eventList((D.bank_events||[]).filter(e=>e.bank_id===id&&inRange(e.year)))
}
function firmBankLine(id){const rows=(D.banks||[]).filter(b=>b.year===range.to&&(b.customer_ids||[]).includes(id));rows.sort((a,b)=>Number((b.house_customer_ids||[]).includes(id))-Number((a.house_customer_ids||[]).includes(id)));
 const role=h=>rows.filter(b=>(b.house_customer_ids||[]).includes(id)===h).map(b=>bankLink(b.bank_id,b.name)).join(', ')||'keine';
 return '<p>'+(rows.length?'Hausbank: '+role(true)+' · Zweitbank: '+role(false):'Bank: Keine Kontoverbindung im letzten Jahr des Zeitraums.')+'</p>'}
const DEC_GROUP={price_band:'Preis',wage_level:'Lohn',overtime_level:'Lohn',r_and_d_budget:'F&E',rnd_started:'F&E',offence:'Straftaten',expand_started:'Investitionen',site_started:'Investitionen',takeover_bought:'Investitionen',transport_mode:'Investitionen',transport_switch:'Investitionen',archetype:'Strategie',strategy_change:'Strategie',risk_tolerance:'Strategie',target_safety_stock_days:'Strategie'};
const DEC_LABEL={price_band:'Preisband',wage_level:'Lohn',overtime_level:'Überstunden',r_and_d_budget:'F&E-Budget',rnd_started:'F&E-Projekt',offence:'Straftat',expand_started:'Ausbau',site_started:'Neuer Standort',takeover_bought:'Übernahme',transport_mode:'Transport',transport_switch:'Transportwechsel',archetype:'Strategie',strategy_change:'Strategiewechsel',risk_tolerance:'Risikobereitschaft',target_safety_stock_days:'Lagerziel (Tage)'};
const OFFENCE={lohndumping:'Lohndumping',pfusch:'Pfusch bei Rohstoffen',steuerhinterziehung:'Steuerhinterziehung',patentverletzung:'Patentverletzung'};
const EXIT_TYPE={bankruptcy:'Konkurs',takeover:'Übernahme',poisoning:'Vergiftung',merger:'Fusion'};
S.decFilter=new Set(Object.values(DEC_GROUP));
function decText(d){const v=d.value;if(d.decision==='price_band')return`${nf(v.min,2)}–${nf(v.max,2)} CHF (Basis ${nf(v.base,2)})`;
 if(d.decision==='offence')return`${OFFENCE[v.offence]||v.offence}: begangen (erwarteter Vorteil ${chf(v.expected_gain)}, geschätzte Entdeckung ${pct(v.believed_detection_probability)})`;
 if(d.decision==='takeover_bought')return`kauft ${fname(v.target)} für ${chf(v.price)}`;
 if(d.decision==='archetype')return ARCH[v]||v;if(d.decision==='transport_mode')return v==='service'?'Transportdienst':'eigene Flotte';
 if(['wage_level','r_and_d_budget'].includes(d.decision))return chf(v);if(['overtime_level','risk_tolerance'].includes(d.decision))return pct(v);
 return pretty(typeof v==='object'?JSON.stringify(v):v)}
function decisionRows(id){const all=(D.decisions||[]).filter(d=>d.firm===id&&inRange(d.year));const last={},rows=[];
 for(const d of all){const key=d.decision;if(d.decision==='offence'&&!d.value.committed)continue;
  const val=JSON.stringify(d.value);const annual=['price_band','wage_level','overtime_level','r_and_d_budget','risk_tolerance','target_safety_stock_days','archetype','transport_mode'].includes(key);
  if(annual){const prev=last[key];last[key]=val;if(prev===val)continue;if(prev!==undefined&&key==='price_band'){const a=JSON.parse(prev),b=d.value;if(Math.abs(b.base-a.base)/a.base<0.02)continue}}
  rows.push(d)}
 return rows}
function renderDecisions(id){const groups=[...new Set(Object.values(DEC_GROUP))];
 $('#fd-dec-filter').innerHTML=groups.map(g=>`<button class="chip" data-g="${g}" aria-pressed="${S.decFilter.has(g)}">${g}</button>`).join('');
 $$('#fd-dec-filter .chip').forEach(c=>c.onclick=()=>{const g=c.dataset.g;S.decFilter.has(g)?S.decFilter.delete(g):S.decFilter.add(g);renderDecisions(id)});
 const rows=decisionRows(id).filter(d=>S.decFilter.has(DEC_GROUP[d.decision]||'Strategie'));const byYear={};rows.forEach(d=>(byYear[d.year]??=[]).push(d));
 const years=Object.keys(byYear).map(Number).sort((a,b)=>b-a);
 $('#fd-decisions').innerHTML=years.length?years.map(y=>`<li><span class="yr">Jahr ${y}</span><span>${byYear[y].map(d=>`<b>${esc(DEC_LABEL[d.decision]||d.decision)}:</b> ${esc(decText(d))}`).join('<br>')}</span></li>`).join(''):'<li>Keine Entscheidungen für diese Auswahl.</li>'}
function renderExit(id){const box=$('#fd-exit'),a=(D.exit_analysis||{})[id];if(!a){box.hidden=true;return}box.hidden=false;
 const max=Math.max(...a.drivers.map(d=>d.value),1);
 box.innerHTML=`<h3>Warum ausgeschieden? <span class="badge off">${EXIT_TYPE[a.exit_type]||a.exit_type} in Jahr ${a.exit_year}</span></h3><p>${esc(a.summary_de)}</p>
 ${a.drivers.length?`<div style="display:grid;gap:8px;max-width:640px">${a.drivers.map(d=>`<div><div style="display:flex;justify-content:space-between"><span>${esc(d.label_de)}</span><span>${chf(d.value)}</span></div><div style="height:8px;border-radius:4px;background:var(--soft)"><div style="height:8px;border-radius:4px;width:${Math.round(d.value/max*100)}%;background:var(--bad)"></div></div></div>`).join('')}</div>`:''}
 ${a.events.length?`<p class="hint" style="margin-top:10px">In derselben Zeit: ${a.events.slice(-6).map(e=>`Jahr ${e.year} ${esc(EVENT[e.event]||e.event)}${e.firm?' ('+esc(fname(e.firm))+')':''}`).join(' · ')}</p>`:''}
 <p class="hint">Die Treiber sind Buchhaltungszahlen der letzten Jahre, kein Beweis einer einzelnen Ursache.</p>`}
// Close button plus paging through the firm list as it is currently filtered and sorted.
function wireClose(){const root=$('#fm-detail'),close=root.querySelector('[data-close-actor]'),list=S.fmIds||[],i=list.indexOf(S.fmFirm);if(!close)return;close.onclick=closeActor;if(i<0)return;
 close.insertAdjacentHTML('afterend',`<span class="fw-nav"><button class="btn" id="fw-prev" aria-label="Vorherige Firma der Liste"${i?'':' disabled'}>‹</button><small>${i+1} von ${list.length}</small><button class="btn" id="fw-next" aria-label="Nächste Firma der Liste"${i<list.length-1?'':' disabled'}>›</button></span>`);
 $('#fw-prev').onclick=()=>showActor(list[i-1]);$('#fw-next').onclick=()=>showActor(list[i+1])}
function renderFirmDetail(){const root=$('#fm-detail');destroyIn(root);const id=S.fmFirm;
 if(id?.startsWith('bank:')){renderBankDetail(id.slice(5));wireClose();return}
 if(id?.startsWith('courier:')){renderCourierDetail(id.slice(8));wireClose();return}
 if(!id||!firm(id)){root.innerHTML=empty('Diese Firma gibt es in diesem Lauf nicht.');return}
 const f=firm(id),y=f.yearly.filter(r=>inRange(r.year)),l=y.at(-1)||{};const inCmp=(S.cmp||[]).includes(id);
 // KPI year: the last one in the range in which the firm was still active.
 const kl=[...y].reverse().find(r=>activeInYear(f,r.year))||l,rowOf=p=>p.yearly.find(r=>r.year===kl.year)||{};
 const ref=(label,key,fmt)=>kpi(label,fmt(kl[key]),...peerNote(f,kl.year,p=>rowOf(p)[key],fmt));
 root.innerHTML=`<div class="card"><div class="detail-head"><button class="btn" data-close-actor aria-label="Detailansicht schliessen">✕</button><h2>${esc(f.name)}</h2><span class="badge">${stageLabel(f)}</span><span class="badge">${esc(catLabel(f))}${f.importer?' · Import':''}</span><span class="badge">${esc(REGION[f.region]||f.region||'')}</span>${status(f)}<button class="btn" id="fd-statements" style="margin-left:auto">Abschluss öffnen</button><button class="btn ${inCmp?'':'primary'}" id="fd-cmp">${inCmp?'Aus Vergleich entfernen':'+ Vergleich'}</button></div>
 <div class="kpis">${kpi('Gewinn im Zeitraum',chf(firmProfit(id)),...peerNote(f,kl.year,p=>firmProfit(p.id),chf))}${ref('Cash am Ende','cash',chf)}${ref('Reputation','reputation',pct)}${ref('Qualität','average_quality',pct)}${ref('Auslastung','capacity_utilization',pct)}${ref('Marktanteil','market_share',pct)}${ref('Lieferquote','service_level',pct)}</div>
 ${firmBankLine(id)}<div class="grid"><div class="card wide"><h3>Umsatz und Kosten pro Jahr</h3><p class="hint">Fahre über eine Säule für die Kostenarten. Klicke auf ein Jahr, um zu sehen, wohin das Geld floss.</p><div class="chart"><canvas id="fd-cost"></canvas></div></div>
 <div class="card"><h3>Cash (Wochenschnitt)</h3><div class="chart"><canvas id="fd-cash"></canvas></div></div><div class="card"><h3>Lager und Rückstand (Wochenschnitt)</h3><div class="chart"><canvas id="fd-stock"></canvas></div></div>
 <div class="card"><h3>Reputation und Qualität</h3><div class="chart"><canvas id="fd-rep"></canvas></div></div><div class="card"><h3>Ereignisse dieser Firma</h3><ul class="list" id="fd-events" style="max-height:270px;overflow:auto"></ul></div>
 <div class="card wide" id="fd-pd" hidden></div>
 <div class="card wide" id="fd-contracts" hidden></div>
 <div class="card wide" id="fd-story" hidden></div>
 ${D.stocks?.prices?.[id]?'<div class="card wide"><h3>Börsenkurs</h3>'+etfMembership(id)+'<div id="fd-index-switch">'+stockIndexSwitch('fd',true)+'</div>'+stockWinControl()+'<p class="hint" id="fd-stock-empty"></p><div class="chart"><canvas id="fd-price"></canvas></div></div>':''}
 ${firmRndHtml(id)}
 ${firmCommodityHtml(id)}
 <div class="card wide" id="fd-exit" hidden></div>
 <div class="card wide"><h3>Entscheidungen</h3><p class="hint">Pro Jahr nur, was sich geändert hat, dazu Straftaten, Investitionen und Projekte.</p><div class="chips" id="fd-dec-filter" style="margin-bottom:10px"></div><ul class="list" id="fd-decisions" style="max-height:420px;overflow:auto"></ul></div></div></div>`;
 wireBankLinks(root);wireFirmRndTree(root);
 wireClose();
 $('#fd-statements').disabled=!D.financials?.[id]?.length;
 $('#fd-statements').onclick=()=>openTab('statements');
 $('#fd-cmp').disabled=!inCmp&&(S.cmp||[]).length>=6;
 root.insertAdjacentHTML('beforeend',ledgerHtml(id));
 $('#fd-cmp').onclick=()=>navigateView(()=>{const c=new Set(S.cmp||[]);c.has(id)?c.delete(id):(c.size<6&&c.add(id));S.cmp=[...c];store.set('cmp',S.cmp);renderFirmDetail()});
 const lbl=y.map(r=>r.year),costs={purchase_cost:'Einkauf/Rohstoffe',wage_cost:'Löhne',fixed_cost:'Fixkosten',handling_cost:'Handling & Transport',rnd_cost:'F&E',holding_cost:'Lager',backlog_cost:'Rückstand',hiring_cost:'Einstellung',interest_cost:'Zinsen'};
 chart('fd-cost',{type:'bar',data:{labels:lbl,datasets:[{label:'Umsatz',data:y.map(r=>r.revenue),backgroundColor:pal()[0],stack:'rev'},...Object.entries(costs).map(([k,n],j)=>({label:n,data:y.map(r=>r[k]),backgroundColor:pal()[(j+1)%12]+'cc',stack:'cost'}))]},
  options:{interaction:{mode:'stack'},onClick:(e,els,c)=>{const p=c.getElementsAtEventForMode(e,'index',{intersect:false},true);if(p.length)openFlow(id,+c.data.labels[p[0].index])},onHover:(e,els)=>{e.native.target.style.cursor=els.length?'pointer':'default'},plugins:{tooltip:{itemSort:(a,b)=>b.parsed.y-a.parsed.y,callbacks:{label:c=>`${c.dataset.label}: ${chf(c.parsed.y)}`,footer:it=>it.length>1?`Total Kosten: ${chf(it.reduce((a,c)=>a+c.parsed.y,0))}`:''}}},scales:{x:{stacked:true,grid:{display:false}},y:{stacked:true,...fmtAxis('chf')}}}});
 const weeks=D.meta.days_per_year/7,w=f.weekly,from=Math.floor((range.from-1)*weeks),to=Math.ceil(range.to*weeks);const wl=w.cash.slice(from,to).map((_,i)=>((from+i)/weeks+1).toFixed(1));
 chart('fd-cash',{type:'line',data:{labels:wl,datasets:[{label:'Cash',data:w.cash.slice(from,to),borderColor:pal()[2],pointRadius:0,borderWidth:1.5}]},options:{scales:{x:{ticks:{maxTicksLimit:10,callback:function(v){return'Jahr '+Math.floor(this.getLabelForValue(v))}}},y:fmtAxis('chf')}}});
 chart('fd-stock',{type:'line',data:{labels:wl,datasets:[{label:'Lager',data:w.inventory.slice(from,to),borderColor:pal()[0],pointRadius:0,borderWidth:1.5},{label:'Rückstand',data:w.backlog.slice(from,to),borderColor:pal()[1],pointRadius:0,borderWidth:1.5}]},options:{scales:{x:{ticks:{maxTicksLimit:10,callback:function(v){return'Jahr '+Math.floor(this.getLabelForValue(v))}}}}}});
 chart('fd-rep',{type:'line',data:{labels:lbl,datasets:[{label:'Reputation',data:y.map(r=>r.reputation),borderColor:pal()[4],pointRadius:0,borderWidth:2},{label:'Qualität',data:y.map(r=>r.average_quality),borderColor:pal()[5],pointRadius:0,borderWidth:2}]},options:{scales:{y:fmtAxis('pct')}}});
 const fe=f.events.filter(e=>inRange(e.year)&&e.event!=='inflation').slice().reverse();
 $('#fd-events').innerHTML=fe.length?fe.map(e=>`<li><span class="yr">Jahr ${e.year}</span><span><b>${esc(EVENT[e.event]||e.event)}</b> <span class="badge">${esc(pretty(e.details))}</span>${eventExtra(e)}</span></li>`).join(''):'<li>Keine Ereignisse im Zeitraum.</li>';renderFirmProfitUse(id);renderFirmContracts(id);
 if(D.stocks?.prices?.[id]){wireStockIndexSwitch($('#fd-index-switch'),'fd',renderFirmDetail);renderStockChart('fd-price',[id],stockIndexShown('fd',true),'week','fd-stock-empty')}
 renderExit(id);renderDecisions(id);
 const st=((D.texts||{}).stories||{})[id],sb=$('#fd-story');sb.hidden=!st;if(st)sb.innerHTML=`<h3>Geschichte ${st.checked?'<span class="badge ok">vom lokalen Modell, Zahlen geprüft</span>':'<span class="badge">Kurzfassung aus den Fakten</span>'}</h3><p style="margin:0">${esc(pretty(st.text))}</p>`}

// --- Vergleich -----------------------------------------------------------
const CMP_METRICS=[['profit','Gewinn','chf'],['revenue','Umsatz','chf'],['cash','Cash','chf'],['market_share','Marktanteil','pct'],['reputation','Reputation','pct'],['average_quality','Qualität','pct'],['average_sell_price','Preis',null],['capacity_utilization','Auslastung','pct'],['service_level','Lieferquote','pct']];
const savedCmpColors=store.get('cmp-colors',{});
const cmpColors=savedCmpColors&&typeof savedCmpColors==='object'&&!Array.isArray(savedCmpColors)?savedCmpColors:{};
function assignCompareColors(){for(const id of Object.keys(cmpColors)){if(!S.cmp.includes(id))delete cmpColors[id]}for(const id of S.cmp){if(cmpColors[id]==null||(S.cmp.length<=12&&S.cmp.some(other=>other!==id&&cmpColors[other]===cmpColors[id]))){const used=S.cmp.filter(x=>x!==id).map(x=>cmpColors[x]);cmpColors[id]=[0,1,2,3,4,5,6,7,8,9,10,11].find(c=>!used.includes(c))??(S.cmp.indexOf(id)%12)}}store.set('cmp-colors',cmpColors)}
function activeInYear(f,y){const first=f.entry_year||f.yearly?.[0]?.year||1;return y>=first&&(!f.exit_year||y<=f.exit_year)}
function renderCompare(){const actors={...D.firms,...bankActors(),...courierActors()},actor=id=>actors[id],actorName=id=>actor(id)?.name||id;S.cmp=[...new Set(Array.isArray(S.cmp)?S.cmp:[])].filter(id=>actors[id]).slice(0,40);assignCompareColors();
 const save=change=>navigateView(()=>{change();store.set('cmp',S.cmp);renderCompare()});
 const q=$('#cp-search').value.toLowerCase().trim(),category=$('#cp-category').value,status=$('#cp-status').value,minYears=+$('#cp-years').value,product=$('#cp-product').value;
 $('#cp-years').max=D.meta.years;$('#cp-years-label').textContent=`Mindestens ${minYears} Jahre im Markt`;
 $('#cp-product-label').hidden=category!=='factory';
 const matches=Object.values(actors).filter(f=>{const end=f.exit_year||D.meta.years;return(category==='all'||fmGroup(f)===category)&&(category!=='factory'||product==='all'||f.category===product)&&(status==='all'||(status==='active')===!f.exit_year)&&end-(f.entry_year||1)+1>=minYears&&(!q||(f.name+' '+f.id).toLowerCase().includes(q))});
 $('#cp-count').textContent=matches.length+' Treffer';
 $('#cp-limit').textContent=S.cmp.length>=40?`40 von 40 gewählt. Entferne eine Firma, um eine andere zu wählen.`:S.cmp.length+` von höchstens 40 Firmen gewählt.`;
 $('#cp-firms').innerHTML=FM_GROUPS.map(st=>{const rows=matches.filter(f=>fmGroup(f)===st);return rows.length?`<h3>${fmGroupLabel(st)}</h3>`+rows.map(f=>`<label class="firm-choice"><input type="checkbox" data-id="${esc(f.id)}" ${S.cmp.includes(f.id)?'checked':S.cmp.length>=40?'disabled':''}>${S.cmp.includes(f.id)?`<span class="dot" style="background:${pal()[cmpColors[f.id]]}"></span>`:''}${esc(f.name)} <small class="hint">${f.exit_year?'Jahr '+(f.entry_year||1)+'–'+f.exit_year:'seit Jahr '+(f.entry_year||1)}</small></label>`).join(''):''}).join('')||empty('Keine Firma passt zu Suche und Filter.');
 $$('#cp-firms input').forEach(c=>c.onchange=()=>save(()=>{S.cmp=c.checked?[...S.cmp,c.dataset.id]:S.cmp.filter(id=>id!==c.dataset.id)}));
 $('#cp-search').oninput=renderCompare;
 ['cp-category','cp-product','cp-status'].forEach(id=>$('#'+id).onchange=renderCompare);$('#cp-years').oninput=renderCompare;
 $('#cp-top').onclick=()=>save(()=>{S.cmp=matches.sort((a,b)=>sumBy(b.yearly.filter(r=>inRange(r.year)),'profit')-sumBy(a.yearly.filter(r=>inRange(r.year)),'profit')).slice(0,5).map(f=>f.id)});
 $('#cp-all').onclick=()=>save(()=>{S.cmp=matches.slice(0,40).map(f=>f.id)});
 $('#cp-clear').onclick=()=>save(()=>{S.cmp=[]});
 const metrics=[...(S.cmp.length&&S.cmp.every(id=>['bank','courier'].includes(actor(id).stage))?CMP_METRICS.slice(0,4):CMP_METRICS),...(S.cmp.some(hasStockPrices)?[['stock_price','Aktienkurs','stock']]:[])];if(!metrics.some(m=>m[0]===S.cmpMetric))S.cmpMetric='profit';const key=S.cmpMetric,relative=!!S.cmpRelative;
 $('#cp-metrics').innerHTML=metrics.map(([k,t])=>`<button class="chip" data-metric="${k}" aria-pressed="${k===key}">${t}</button>`).join('');
 $$('#cp-metrics button').forEach(b=>b.onclick=()=>{S.cmpMetric=b.dataset.metric;renderCompare()});
 $('#cp-relative-label').hidden=key==='stock_price';$('#cp-relative').checked=relative;$('#cp-relative').onchange=e=>{S.cmpRelative=e.target.checked;renderCompare()};
 destroy();const root=$('#cp-charts');if(!S.cmp.length){root.innerHTML=empty('Wähle links Firmen oder nutze «Top 5 nach Gewinn» bzw. «Alle anzeigen».');return}
 if(key==='stock_price'){renderCompareStock(root,S.cmp,actorName,id=>pal()[cmpColors[id]]);return}
 const [,title,fmt]=CMP_METRICS.find(x=>x[0]===key),labels=years.filter(inRange),format=v=>v==null?'–':fmt==='chf'?chf(v):fmt==='pct'?pct(v):nf(v,2);
 const rawValue=(f,y)=>{if(!activeInYear(f,y))return null;const r=f.yearly.find(r=>r.year===y);if(!r)return null;if(f.stage==='courier'){return['profit','revenue','cash','market_share'].includes(key)?r[key]??null:null}if(f.stage==='bank'){if(!['profit','revenue','cash','market_share'].includes(key))return null;return r[{cash:'equity',market_share:'deposit_share'}[key]||key]??null}return r[key]??null};
 const value=(id,y)=>{const f=actor(id),v=rawValue(f,y);if(v==null||!relative)return v;const peers=Object.values(actors).filter(p=>fmGroup(p)===fmGroup(f)).map(p=>rawValue(p,y)).filter(v=>v!=null);return peers.length?v-peers.reduce((a,b)=>a+b,0)/peers.length:null};
 root.innerHTML=`<div class="card"><h3>${title}${key==='cash'?' / Eigenkapital':''}${relative?' relativ zum Stufenschnitt':''}</h3><div class="chart" style="height:400px"><canvas id="cp-metric"></canvas></div></div><div class="table-wrap"><table id="cp-summary"></table></div>`;
 chart('cp-metric',{type:'line',data:{labels,datasets:S.cmp.map(id=>({label:actorName(id),data:labels.map(y=>value(id,y)),borderColor:pal()[cmpColors[id]],pointRadius:0,borderWidth:2,spanGaps:false}))},units:{y:fmt==='chf'?'CHF':fmt==='pct'?'Anteil (%)':title},options:{scales:{y:fmtAxis(fmt)}}});
 const stats=S.cmp.map(id=>{const pairs=labels.map(y=>[y,value(id,y)]).filter(p=>p[1]!=null),v=pairs.map(p=>p[1]);return{id,pairs,values:v.length?[value(id,labels.at(-1)),v.reduce((a,b)=>a+b,0)/v.length,Math.max(...v),Math.min(...v)]:[null,null,null,null]}});
 const best=[0,1,2,3].map(i=>Math.max(...stats.map(r=>r.values[i]).filter(v=>v!=null)));
 $('#cp-summary').innerHTML='<thead><tr><th>Firma</th><th>Letztes Jahr</th><th>Durchschnitt</th><th>Bestes Jahr</th><th>Schlechtestes Jahr</th></tr></thead><tbody>'+stats.map(r=>`<tr><td><span class="dot" style="background:${pal()[cmpColors[r.id]]}"></span>${esc(actorName(r.id))}</td>${r.values.map((v,i)=>`<td class="num ${v!=null&&v===best[i]?'best':''}">${v!=null&&v===best[i]?'<strong>':''}${format(v)}${i>=2&&v!=null?' (Jahr '+r.pairs.find(p=>p[1]===v)[0]+')':''}${v!=null&&v===best[i]?'</strong>':''}</td>`).join('')}</tr>`).join('')+'</tbody>'}

function ledgerHtml(id){const rows=(D.offence_ledger||[]).filter(r=>inRange(r.year)&&(!id||r.firm===id)),money=['gain','fine',...(rows.some(r=>r.compensation!=null)?['compensation']:[]),'damage','net'];
 return `<div class="card"><h3>Hat es sich gelohnt?</h3><div class="kpis">${kpi('Lohnende Straftaten',nf(rows.filter(r=>r.paid_off).length)+' von '+nf(rows.length))}</div><p class="hint">Schaden ist eine Schätzung aus Reputationsverlust und Vorjahresumsatz.</p>${rows.length?`<div class="table-wrap"><table id="ledger-${id||'state'}"><thead><tr><th>Firma</th><th>Straftat</th><th>Jahr</th><th>Gewinn</th><th>Busse</th>${money.includes('compensation')?'<th>Schadenersatz</th>':''}<th>Schaden</th><th>Netto</th><th>Urteil</th></tr></thead><tbody>${rows.map(r=>`<tr data-paid-off="${r.paid_off}"><td>${actorLabel(r.firm)}</td><td>${esc(OFFENCE[r.offence]||r.offence)}</td><td>${r.year}</td>${money.map(k=>`<td class="num" data-value="${r[k]??0}">${chf(r[k]??0)}</td>`).join('')}<td><span class="badge ${r.paid_off?'ok':'off'}">${r.paid_off?'lohnend':'nicht lohnend'}</span></td></tr>`).join('')}</tbody></table></div>`:empty('Keine Straftaten im Zeitraum.')}</div>`}

function renderStructure(){$('#ms-legend').innerHTML=['factory','distributor','wholesaler','retailer','restaurant','truck_dealer','bank','courier'].map(st=>`<span class="dot" style="background:${stageColor()[st]}"></span>${fmGroupLabel(st)}`).join(' · ')+' · Austritte: × Konkurs · ◆ Übernahme · ▲ Vergiftung · ⇄ Fusion';const brands=new Map();for(const r of D.brands||[]){if(r.year>range.to)continue;const old=brands.get(r.brand);brands.set(r.brand,{...r,first:old?Math.min(old.first,r.year):r.year})}
 $('#ms-brands').innerHTML=Object.entries(CAT).map(([cat,name])=>`<details><summary>${name}</summary><ul class="list">${[...brands.values()].filter(b=>b.category===cat).map(b=>`<li><b>${esc(b.name)}</b> · ${actorLabel(b.owner)} · seit Jahr ${b.first} · ${esc(({cheap:'Discount',standard:'Standard',premium:'Premium'})[b.positioning]||b.positioning)} · ${esc((b.traits||[]).map(t=>({wine:'Wein',spirits:'Spirituosen',softdrinks:'Softdrinks',water:'Wasser',lager:'Lager',craft:'Craft',discount:'Discount',import:'Import',alkoholfrei:'Alkoholfrei'})[t]||t).join(', '))}</li>`).join('')||'<li>Keine Marken vorhanden.</li>'}</ul></details>`).join('');
 const groups=[...Object.keys(CAT).map(c=>['Hersteller · '+CAT[c],f=>f.stage==='factory'&&!f.importer&&f.category===c]),['Hersteller · Import',f=>f.stage==='factory'&&f.importer],...['distributor','wholesaler','retailer','restaurant','truck_dealer'].map(st=>[fmGroupLabel(st),f=>fmGroup(f)===st]),['Banken',f=>f.stage==='bank'],['Kuriere',f=>f.stage==='courier']];
 const x=y=>290+(y-range.from)*650/Math.max(1,range.to-range.from+1),end=y=>x(y+1);let top=35,svg='';
 for(const y of years.filter(inRange).filter((y,i)=>i%Math.max(1,Math.ceil((range.to-range.from+1)/15))===0))svg+=`<text x="${x(y)}" y="18" font-size="12">${y}</text>`;
 for(const [title,predicate] of groups){svg+=`<text x="10" y="${top}" font-weight="bold">${title}</text>`;top+=25;
  for(const f of Object.values({...D.firms,...bankActors(),...courierActors()}).filter(predicate).filter(f=>f.entry_year<=range.to&&(!f.exit_year||f.exit_year>=range.from))){const start=Math.max(range.from,f.entry_year),last=Math.min(range.to,f.exit_year||D.meta.years),exit=D.events.find(e=>e.firm===f.id&&['bankruptcy','takeover','poisoning','merger'].includes(e.event)),marker={bankruptcy:'×',takeover:'◆',poisoning:'▲',merger:'⇄'}[exit?.event]||(f.stage==='bank'&&f.exit_year?'?':'');
   svg+=`<g data-firm="${esc(f.id)}" role="button" aria-label="${esc(f.name)}: Jahr ${f.entry_year} bis ${f.exit_year||D.meta.years}"><title>${esc(f.name)}${f.archetype?' · '+esc(ARCH[f.archetype]||f.archetype):''} · Jahr ${f.entry_year}–${f.exit_year||D.meta.years}${exit?' · '+EVENT[exit.event]:''}</title><text x="10" y="${top+14}" font-size="12">${esc(f.name)}</text><rect x="${x(start)}" y="${top}" width="${Math.max(3,end(last)-x(start)-3)}" height="20" rx="3" fill="${stageColor()[fmGroup(f)]}"/>${f.exit_year&&inRange(f.exit_year)?`<text x="${end(last)-12}" y="${top+16}" font-size="18">${marker}</text>`:''}</g>`;top+=28}
  top+=16}
 $('#ms-timeline').innerHTML=`<svg viewBox="0 0 970 ${top}" aria-label="Firmen nach Stufe und Lebensdauer">${svg}</svg>`;wireFirmLinks($('#ms-timeline'))}

// --- Lieferkette, Finanzen, Staat, F&E ----------------------------------
function renderChain(){renderBottlenecks();renderContracts();renderCommodities();lines('ch-margin',byStage('margin_'),{fmt:'pct'});lines('ch-util',byStage('utilization_'),{fmt:'pct'});
 lines('ch-lost',[{label:'Verlorene Verkäufe',get:x=>x.total_lost_sales,color:css('--bad')}]);lines('ch-bull',sys().some(x=>x.bullwhip_factory!=null)?byStage('bullwhip_'):[{label:'Bullwhip (alte Berechnung)',get:x=>x.bullwhip_ratio}]);
 lines('ch-transport',[{label:'Transportkosten',get:x=>x.transport_cost,fmt:'chf'},{label:'Treibstoffindex',get:x=>x.fuel_index,axis:'y2'}],{fmt:'chf'});
 lines('ch-service',[{label:'Firmen mit Transportdienst',get:x=>x.firms_using_service},{label:'Schäden (Einheiten)',get:x=>x.damaged_units,axis:'y2'}]);
 const s=sys();chart('ch-build',{type:'bar',data:{labels:s.map(x=>x.year),datasets:[{label:'Ausbauten',data:s.map(x=>x.expansions),backgroundColor:pal()[0]+'bb'},{label:'Neue Standorte',data:s.map(x=>x.new_sites),backgroundColor:pal()[2]+'bb'},{label:'Stilllegungen',data:s.map(x=>(D.events||[]).filter(e=>e.event==='capacity_reduced'&&e.year===x.year).length),backgroundColor:pal()[1]+'bb'}]},options:{scales:{x:{stacked:true,grid:{display:false}},y:{stacked:true}}}})}
function renderHoldings(){lines('fi-stakes',[{label:'Gehaltene Beteiligungen',get:x=>x.stakes_held},{label:'Dividenden',get:x=>x.dividends,axis:'y2',fmt:'chf'}]);
 renderStakes()}
function renderBanks(){
 lines('fi-policy',[{label:'Leitzins',get:x=>x.policy_rate},{label:'Teuerung',get:x=>x.inflation},{label:'Konjunkturlücke',get:x=>x.output_gap}],{fmt:'pct'});
 const history=D.banks||[],rows=history.filter(b=>inRange(b.year)),ids=[...new Set(rows.map(b=>b.bank_id))];
 lines('fi-bank-equity',ids.map(id=>({label:rows.find(b=>b.bank_id===id).name,get:x=>rows.find(b=>b.bank_id===id&&b.year===x.year)?.equity??null})),{fmt:'chf'});
 lines('fi-bank-balances',[{label:'Kredite',get:x=>x.total_loans},{label:'Einlagen',get:x=>x.total_deposits}],{fmt:'chf'});
 const year=sys().at(-1)?.year,last=rows.filter(b=>b.year===year);
 $('#fi-bank-year').textContent=year?'Stand: Jahr '+year:'';
 $('#fi-banks').innerHTML='<thead><tr>'+['Name','Kunden','Eigenkapital','Eigenkapitalquote','Kredite','Einlagen','Gewinn','Abschreibungen','Abgelehnte Kredite','Gebühren','Status'].map(n=>`<th>${n}</th>`).join('')+'</tr></thead><tbody>'+(last.length?last.map(b=>{
  const failed=history.filter(r=>r.bank_id===b.bank_id&&!r.active&&r.year<=year).map(r=>r.year),since=failed.length?Math.min(...failed):year;
  return `<tr><td>${bankLink(b.bank_id,b.name)}</td><td class="num" data-value="${b.customers}">${nf(b.customers)}</td><td class="num" data-value="${b.equity}">${chf(b.equity)}</td><td class="num" data-value="${bankRatio(b)==null?'':(bankRatio(b))*100}">${pct(bankRatio(b))}</td><td class="num" data-value="${b.loans}">${chf(b.loans)}</td><td class="num" data-value="${b.deposits}">${chf(b.deposits)}</td><td class="num" data-value="${b.profit}">${chf(b.profit)}</td><td class="num" data-value="${b.write_offs}">${chf(b.write_offs)}</td><td class="num" data-value="${b.credit_rejections||0}">${nf(b.credit_rejections||0)}</td><td class="num" data-value="${b.fee_income||0}">${chf(b.fee_income||0)}</td><td>${b.active?'aktiv':'pleite seit Jahr '+since}</td></tr>`
 }).join(''):`<tr><td colspan="11">${empty('Keine Bankberichte für dieses Jahr.')}</td></tr>`)+'</tbody>';wireBankLinks($('#fi-banks'))}
// Points are closes of calendar buckets within each simulation year.
function stockPoints(period){if(stockPoints.data!==D.stocks){stockPoints.data=D.stocks;stockPoints.cache=new Map()}
 const key=period+'|'+range.from+'|'+range.to+'|'+(typeof stockWin==='function'?JSON.stringify(stockWin()):'');let hit=stockPoints.cache.get(key);if(!hit)stockPoints.cache.set(key,hit=stockPointsRaw(period));return hit}
function stockPointsRaw(period){const s=D.stocks||{days:[],years:[]},inYears=s.days.map((_,i)=>i).filter(i=>inRange(s.years[i])),points=typeof stockWinFilter==='function'?stockWinFilter(inYears):inYears;
 if(period!=='month')return points;
 const key=i=>s.years[i]+':'+Math.min(11,Math.floor(((s.days[i]-1)%D.meta.days_per_year)*12/D.meta.days_per_year));
 return points.filter((i,j)=>j===points.length-1||key(i)!==key(points[j+1]))}
function stockLabel(i,period){const s=D.stocks,day=(s.days[i]-1)%D.meta.days_per_year;
 return `Jahr ${s.years[i]}, ${period==='month'?'Monat '+(Math.min(11,Math.floor(day*12/D.meta.days_per_year))+1):'Woche '+(Math.floor(day/7)+1)}`}
function stockNormal(values,base){base=base??values.find(v=>v!=null&&v>0);return values.map(v=>v==null||!base?null:100*v/base)}
function stockOptions(points,period,rate=false){return {plugins:{tooltip:{callbacks:{title:items=>items.length?stockLabel(points[items[0].dataIndex],period):'',label:c=>c.dataset.label+': '+(c.dataset.yAxisID==='y2'&&c.dataset.label!=='Börsenindex'?pct(c.parsed.y):nf(c.parsed.y,2)+(c.dataset.label==='Börsenindex'?' Punkte':''))}}},scales:{
 x:{grid:{display:false},title:{display:true,text:'Zeit (Jahr)'},ticks:{autoSkip:false,callback:(v,i)=>{const y=D.stocks.years[points[i]],step=Math.max(1,Math.ceil((range.to-range.from+1)/8));return (i===0||y!==D.stocks.years[points[i-1]])&&(y-range.from)%step===0?'Jahr '+y:null}}},
 y:{title:{display:true,text:rate?'Indexstand':'Start = 100'},...fmtAxis()},...(rate?{y2:{position:'right',grid:{display:false},title:{display:true,text:'SNB-Leitzins (%)'},...fmtAxis('pct')}}:{})}}}
function stockLineName(fid){const g=(D.holding_groups||[]).find(g=>g.listing_id===fid&&g.status!=='active'&&g.successor&&g.successor!==fid&&firm(g.successor));return g?fname(g.successor)+' (vorher '+fname(fid)+')':fname(fid)}
function stockDataset(label,data,color,width=2){return {label,data,borderColor:color,pointRadius:0,borderWidth:width,spanGaps:false}}
function renderStockChart(id,ids,withIndex=true,period='week',hint='fi-stock-empty'){
 const s=D.stocks||{days:[],years:[],index:[],prices:{}},points=stockPoints(period),all=stockPoints('week'),datasets=[];
 if(withIndex)datasets.push(stockDataset('Börsenindex',stockNormal(points.map(i=>s.index[i]),all.map(i=>s.index[i]).find(v=>v>0)),pal()[0],3));
 ids.forEach((fid,j)=>datasets.push(stockDataset(stockLineName(fid),stockNormal(points.map(i=>s.prices[fid]?.[i]??null),all.map(i=>s.prices[fid]?.[i]).find(v=>v>0)),pal()[(j+1)%12])));
 if(hint)$('#'+hint).textContent=datasets.some(d=>d.data.some(v=>v!=null))?'':'Keine Börsenkurse im gewählten Zeitraum.';
 chart(id,{type:'line',data:{labels:points.map(i=>stockLabel(i,period)),datasets},options:stockOptions(points,period)})}
function addStock(id){if(!D.stocks?.prices?.[id])return;S.stockFirms=S.stockFirms||[];
 if(!S.stockFirms.includes(id)&&S.stockFirms.length>=5){$('#sx-selection-hint').textContent='Fünf Firmen sind ausgewählt. Entferne zuerst eine Firma.';return}
 if(!S.stockFirms.includes(id))S.stockFirms.push(id);render()}
function stockStageSeries(group){const s=D.stocks,ids=Object.keys(s.prices).filter(id=>fmGroup(firm(id))===group);let level=100,started=false;
 return s.days.map((_,i)=>{const present=ids.filter(id=>s.prices[id][i]!=null&&s.prices[id][i]>0);if(!present.length)return null;
 const common=present.filter(id=>i>0&&s.prices[id][i-1]>0);if(started&&common.length){const before=common.reduce((v,id)=>v+s.prices[id][i-1],0),after=common.reduce((v,id)=>v+s.prices[id][i],0);level*=after/before}started=true;return level})}
function renderStocks(){const s=D.stocks||{days:[],years:[],index:[],prices:{}},all=stockPoints('week'),period=S.stockPeriod||'week',points=stockPoints(period),ids=Object.keys(s.prices).filter(id=>all.some(i=>s.prices[id][i]!=null));
 S.stockFirms=(S.stockFirms||[]).filter(id=>ids.includes(id)).slice(0,5);
 const last=sys().at(-1)||{},base=all.map(i=>s.index[i]).find(v=>v>0),end=last.stock_index,change=base&&end?end/base-1:null;
 $('#sx-kpis').innerHTML=[kpi('Indexstand',last.listed_firms?nf(end,2):'–'),kpi('Veränderung im Zeitraum',growth(change)),kpi('Kotierte Firmen',nf(last.listed_firms||0)),kpi('Gesamter Börsenwert',chf(last.market_cap))].join('');
 $$('#sx-period button').forEach(b=>{b.setAttribute('aria-pressed',b.dataset.period===period);b.onclick=()=>{S.stockPeriod=b.dataset.period;render()}});
 $('#fi-stock-empty').textContent=all.some(i=>s.index[i]>0)?'':'Keine Börsenkurse im gewählten Zeitraum.';
 chart('fi-stocks',{type:'line',data:{labels:points.map(i=>stockLabel(i,period)),datasets:[stockDataset('Börsenindex',points.map(i=>s.index[i]),pal()[0],3),{...stockDataset('SNB-Leitzins',points.map(i=>D.system.find(y=>y.year===s.years[i])?.policy_rate??null),pal()[4],1),yAxisID:'y2',stepped:true}]},options:stockOptions(points,period,true)});
 $('#sx-options').innerHTML=ids.filter(id=>!S.stockFirms.includes(id)).map(id=>`<option value="${esc(fname(id)+' ('+id+')')}"></option>`).join('');
 $('#sx-search').onchange=e=>{const v=e.target.value.trim().toLowerCase(),id=ids.find(id=>(fname(id)+' ('+id+')').toLowerCase()===v||id.toLowerCase()===v||fname(id).toLowerCase()===v);if(id){addStock(id);e.target.value=''}else $('#sx-selection-hint').textContent='Wähle eine Firma aus der Vorschlagsliste.'};
 $('#sx-selection-hint').textContent=`${S.stockFirms.length} von 5 Firmen ausgewählt. Bei späterem Börsengang gilt der erste verfügbare Kurs als Start.`;
 $('#sx-selected').innerHTML=S.stockFirms.map(id=>`<button class="chip" data-remove-stock="${esc(id)}" aria-label="${actorLabel(id)} aus Vergleich entfernen">${actorLabel(id)} ×</button>`).join('');
 $$('#sx-selected button').forEach(b=>b.onclick=()=>{S.stockFirms=S.stockFirms.filter(id=>id!==b.dataset.removeStock);render()});
 $('#sx-index-switch').innerHTML=stockIndexSwitch('sx',true);wireStockIndexSwitch($('#sx-index-switch'),'sx',render);renderEtfs();renderStockChart('sx-compare',S.stockFirms,stockIndexShown('sx',true),period,null);
 const first=all[0],final=all.at(-1),rows=ids.filter(id=>s.prices[id][final]!=null).map(id=>({id,price:s.prices[id][final],cap:s.prices[id][final]*(D.meta.shares_per_firm||1000000),change:s.prices[id][first]>0?s.prices[id][final]/s.prices[id][first]-1:null}));
 const name=r=>`<a href="#firms" data-firm="${esc(r.id)}">${actorLabel(r.id)}</a>`;
 $('#sx-top').innerHTML='<thead><tr><th>Name</th><th>Stufe</th><th>Kurs</th><th>Veränderung</th><th>Börsenwert</th></tr></thead><tbody>'+rows.sort((a,b)=>b.cap-a.cap).slice(0,10).map(r=>`<tr class="click" tabindex="0" data-stock-add="${esc(r.id)}"><td>${name(r)}</td><td>${esc(fmGroupLabel(fmGroup(firm(r.id))))}</td><td class="num" data-value="${r.price}">${price(r.price)} CHF</td><td class="num" data-value="${r.change==null?'':(r.change)*100}">${growth(r.change)}</td><td class="num" data-value="${r.cap}">${chf(r.cap)}</td></tr>`).join('')+(rows.length?'':'<tr><td colspan="5">Keine kotierten Firmen am Ende des Zeitraums.</td></tr>')+'</tbody>';
 $$('#sx-top [data-stock-add]').forEach(r=>{r.onclick=e=>{if(!e.target.closest('[data-firm]'))addStock(r.dataset.stockAdd)};r.onkeydown=e=>{if(e.target===r&&(e.key==='Enter'||e.key===' ')){e.preventDefault();addStock(r.dataset.stockAdd)}}});wireFirmLinks($('#sx-top'));
 const movers=rows.filter(r=>r.change!=null),list=(title,rs)=>'<h4>'+title+'</h4><ul class="list">'+(rs.length?rs.map(r=>`<li>${name(r)} <span>${growth(r.change)}</span></li>`).join(''):'<li>Keine Firmen mit passenden Kursen.</li>')+'</ul>';
 $('#sx-movers').innerHTML=list('Gewinner',movers.filter(r=>r.change>0).sort((a,b)=>b.change-a.change).slice(0,5))+list('Verlierer',movers.filter(r=>r.change<0).sort((a,b)=>a.change-b.change).slice(0,5));wireFirmLinks($('#sx-movers'));
 chart('sx-stages',{type:'line',data:{labels:points.map(i=>stockLabel(i,period)),datasets:FM_GROUPS.filter(g=>g!=='bank'&&g!=='courier').map(g=>{const values=stockStageSeries(g);return stockDataset(fmGroupLabel(g),stockNormal(points.map(i=>values[i]),all.map(i=>values[i]).find(v=>v>0)),stageColor()[g])})},options:stockOptions(points,period)});
 $('#sx-events').innerHTML=eventList((D.events||[]).filter(e=>inRange(e.year)&&['exchange_opened','listed','delisted'].includes(e.event)))
}
const CM_NAME={malt:'Gerste/Malz',hops:'Hopfen',packaging:'Glas',wheat:'Weizen',grapes:'Trauben',cork:'Korken',fruit:'Früchte',energy:'Strom',sugar:'Zucker',co2:'CO₂',pet:'PET/Dosen',trucks:'Lastwagen'};
function cmBandHint(bands){
 if(!bands?.default)return 'Die Preisgrenzen können je nach Rohstoff variieren.';
 const range=pair=>pair.map(v=>nf(v*100,2)).join('–')+' %';
 const special=Object.entries(bands).filter(([k])=>k!=='default').map(([k,v])=>(CM_NAME[k]||k)+' '+range(v));
 return 'Das Standardpreisband beträgt '+range(bands.default)+'.'+(special.length?' Eigene Preisbänder gelten für '+special.join(', ')+'.':'')}
function cmLabel(n){const use=Object.entries(D.commodity_by_category||{}).filter(([,a])=>n in a).map(([c])=>CAT[c]||c);return (CM_NAME[n]||n)+(use.length?' ('+use.join(', ')+')':'')}
function firmCommodityHtml(id){const rows=(D.commodities||[]).filter(r=>inRange(r.year)&&r.firms?.[id]);if(!rows.length)return'';
 const own=D.firms?.[id]&&D.commodity_by_category?.[D.firms[id].category],names=Object.keys(rows[0].prices).filter(n=>!own||n in own),pc=v=>v==null?'–':nf(v*100,0)+' %';
 const body=rows.map(r=>{const f=r.firms[id];return `<tr><td class="num">${r.year}</td>`+names.map(n=>`<td class="num" data-value="${f.stock[n]??0}">${nf(f.stock[n]??0,0)}</td><td class="num">${pc(f.avg_price?.[n])}</td><td class="num">${pc(r.prices[n])}</td>`).join('')+'</tr>'}).join('');
 return '<div class="card wide"><h3>Rohstofflager und Einkaufspreise</h3><p class="hint">Pro Rohstoff: Lagerbestand am Jahresende (Einheiten), durchschnittlicher Einkaufspreis und Marktpreis, jeweils in Prozent des Grundpreises.</p><div class="table-wrap"><table><thead><tr><th class="num">Jahr</th>'+names.map(n=>`<th class="num">${esc(CM_NAME[n]||n)}: Lager</th><th class="num">${esc(CM_NAME[n]||n)}: Ø Kauf</th><th class="num">${esc(CM_NAME[n]||n)}: Markt</th>`).join('')+'</tr></thead><tbody>'+body+'</tbody></table></div></div>'}
function renderCommodities(){const rows=(D.commodities||[]).filter(r=>inRange(r.year));
 $('#cm-bands').textContent=cmBandHint(D.meta?.commodity_bands);
 $('#cm-empty').textContent=rows.length?'':'Keine Rohstoffpreise im gewählten Zeitraum.';
 renderCommodityTiles(rows);
 const el=rows.filter(r=>r.electricity);$('#el-empty').textContent=el.length?'':'Kein Strompreis im gewählten Zeitraum.';
 const total=r=>Object.values(r.electricity.cost||{}).reduce((a,b)=>a+b,0);
 chart('el-chart',{type:'line',data:{labels:el.map(r=>r.year),datasets:[{label:'Strompreisindex (%)',data:el.map(r=>r.electricity.index*100),borderColor:pal()[0],pointRadius:0,borderWidth:2,tension:.2,yAxisID:'y'},{label:'Stromkosten aller Firmen (CHF)',data:el.map(total),borderColor:pal()[3],pointRadius:0,borderWidth:2,tension:.2,yAxisID:'y2'}]},options:{scales:{y:{suggestedMin:50,ticks:{callback:v=>v+' %'}},y2:{position:'right',grid:{display:false},...fmtAxis('chf')}}}})}
function renderBankLoans(rows){
 const yrs=[...new Set(rows.map(b=>b.year))].sort((a,b)=>a-b),ids=[...new Set(rows.map(b=>b.bank_id))],name=id=>rows.find(b=>b.bank_id===id).name,
  cell=(id,y,k)=>rows.find(b=>b.bank_id===id&&b.year===y)?.[k]||0,total=(y,k)=>ids.reduce((a,id)=>a+cell(id,y,k),0),tick=fmtAxis('chf').ticks;
 chart('ba-loans',{type:'bar',data:{labels:yrs,datasets:ids.map((id,i)=>({label:name(id),data:yrs.map(y=>cell(id,y,'term_loans')),backgroundColor:pal()[i%pal().length]+'cc'}))},options:{scales:{x:{stacked:true,grid:{display:false}},y:{stacked:true,ticks:tick}}}});
 chart('ba-new',{type:'bar',data:{labels:yrs,datasets:[{label:'Neukredite (CHF)',data:yrs.map(y=>total(y,'new_loans')),backgroundColor:pal()[0]+'bb',yAxisID:'y'},{type:'line',label:'Anzahl Neukredite',data:yrs.map(y=>total(y,'new_loan_count')),borderColor:pal()[3],pointRadius:2,yAxisID:'y2'}]},options:{scales:{x:{grid:{display:false}},y:{ticks:tick},y2:{position:'right',grid:{display:false}}}}});
 chart('ba-defaults',{type:'bar',data:{labels:yrs,datasets:[{label:'Ausgefallene Kredite (CHF)',data:yrs.map(y=>total(y,'loan_write_offs')),backgroundColor:css('--bad')+'bb'}]},options:{scales:{x:{grid:{display:false}},y:{ticks:tick}}}});
 chart('ba-interest',{type:'line',data:{labels:yrs,datasets:[{label:'Zinsertrag Kredite (CHF)',data:yrs.map(y=>total(y,'loan_interest')),borderColor:pal()[2],pointRadius:2,borderWidth:2,tension:.2}]},options:{scales:{y:{ticks:tick}}}});
 chart('ba-deposit',{type:'line',data:{labels:yrs,datasets:[{label:'Einlagezins erhalten (CHF)',data:yrs.map(y=>total(y,'deposit_interest_paid')),borderColor:pal()[0],pointRadius:2,borderWidth:2,tension:.2},{label:'Negativzins bezahlt (CHF)',data:yrs.map(y=>total(y,'negative_interest_income')),borderColor:css('--bad'),pointRadius:2,borderWidth:2,tension:.2}]},options:{scales:{y:{ticks:tick}}}})}
function renderLeasing(){const L=D.leasing,card=$('#ba-leasing-card');if(!card)return;
 const hist=((L&&L.history)||[]).filter(h=>inRange(h.year)),cons=((L&&L.contracts)||[]).filter(c=>c.start_year<=range.to);
 card.hidden=!(hist.length||cons.length);if(card.hidden)return;
 const yrs=hist.map(h=>h.year);
 chart('ba-leasing',{type:'bar',data:{labels:yrs,datasets:[{label:'Ertrag (CHF)',data:hist.map(h=>h.income),backgroundColor:pal()[0]+'bb',yAxisID:'y',order:3},{label:'Verluste aus Ausfällen (CHF)',data:hist.map(h=>h.losses),backgroundColor:css('--bad')+'bb',yAxisID:'y',order:3},
  {type:'line',label:'Laufende Leasingverträge (Anzahl)',data:hist.map(h=>h.active),borderColor:pal()[3],pointRadius:2,borderWidth:2,yAxisID:'y2',order:1},{type:'line',label:'Ausfälle (Anzahl)',data:hist.map(h=>h.defaults),borderColor:pal()[4],pointRadius:2,borderWidth:2,yAxisID:'y2',order:2}]},
  units:{y:'CHF',y2:'Anzahl Leasingverträge'},options:{scales:{x:{stacked:true,grid:{display:false}},y:{stacked:true},y2:{position:'right',grid:{display:false}}}}});
 const KIND={bank:'Bank',dealer:'Händler'},shown=cons.slice().sort((a,b)=>b.start_year-a.start_year);
 $('#ba-leasing-table').innerHTML='<thead><tr><th>Firma</th><th>Leasinggeber</th><th>Art</th><th>Typ</th><th class="num">Preis</th><th class="num">Start (Jahr)</th><th class="num">Laufzeit (Jahre)</th><th class="num">Zins</th><th>Status</th></tr></thead><tbody>'+(shown.length?shown.map(c=>`<tr class="click" data-firm="${esc(c.firm)}"><td>${actorLabel(c.firm)}</td><td>${esc(pretty(c.lessor))}</td><td>${esc(KIND[c.kind]||c.kind||'')}</td><td>${esc(c.type||'')}</td><td class="num" data-value="${c.price}">${chf(c.price)}</td><td class="num">${c.start_year}</td><td class="num">${c.years}</td><td class="num" data-value="${c.rate==null?'':c.rate*100}">${pct(c.rate)}</td><td>${esc(c.status||'')}</td></tr>`).join(''):`<tr><td colspan="9">${empty('Keine Leasingverträge im Zeitraum.')}</td></tr>`)+'</tbody>';
 wireFirmLinks($('#ba-leasing-table'))}
const pdRows=()=>((D.profit_distribution&&D.profit_distribution.rows)||[]);
function renderProfitUse(){const card=$('#fi-pd-card');if(!card)return;const rows=pdRows().filter(r=>inRange(r.year));card.hidden=!rows.length;if(!rows.length)return;
 const yrs=[...new Set(rows.map(r=>r.year))].sort((a,b)=>a-b),sum=(y,k)=>rows.filter(r=>r.year===y).reduce((a,r)=>a+(+r[k]||0),0);
 chart('fi-pd',{type:'bar',data:{labels:yrs,datasets:[['legal_reserve_add','Gesetzliche Reserve (CHF)'],['net_dividend','Dividende netto (CHF)'],['withholding_tax','Verrechnungssteuer 35 % (CHF)']].map(([k,label],i)=>({label,data:yrs.map(y=>sum(y,k)),backgroundColor:pal()[i]+'cc',stack:'pd',order:2})).concat({type:'line',label:'Gewinnvortrag (Stand Ende Jahr)',data:yrs.map(y=>sum(y,'retained')),borderColor:pal()[3],backgroundColor:pal()[3],pointRadius:0,borderWidth:2,yAxisID:'y2',order:1})},options:{scales:{x:{stacked:true,grid:{display:false}},y:{stacked:true},y2:{position:'right',grid:{display:false}}}}})}
function renderFirmProfitUse(id){const box=$('#fd-pd');if(!box)return;const rows=pdRows().filter(r=>r.firm===id&&inRange(r.year)),acc=((D.profit_distribution||{}).accounts||{})[id];box.hidden=!rows.length;if(!rows.length){box.innerHTML='';return}
 const keys=['profit','loss_offset','legal_reserve_add','dividend','withholding_tax','net_dividend','retained','loss_carryforward'];
 box.innerHTML='<h3>Gewinnverwendung (OR)</h3>'+(acc?'<p class="hint">Stand Konten: gesetzliche Reserve '+chf(acc.legal_reserve)+' · Gewinnvortrag '+chf(acc.retained)+' · Verlustvortrag '+chf(acc.loss_carryforward)+'</p>':'')+'<div class="table-wrap"><table id="fd-pd-table"><thead><tr><th class="num">Jahr</th><th class="num">Gewinn</th><th class="num">Verlustverrechnung</th><th class="num">Gesetzliche Reserve</th><th class="num">Dividende</th><th class="num">Verrechnungssteuer</th><th class="num">Dividende netto</th><th class="num">Gewinnvortrag (Stand Ende Jahr)</th><th class="num">Verlustvortrag (Stand Ende Jahr)</th></tr></thead><tbody>'+rows.map(r=>'<tr><td class="num">'+r.year+'</td>'+keys.map(k=>'<td class="num" data-value="'+(r[k]??'')+'">'+chf(r[k])+'</td>').join('')+'</tr>').join('')+'</tbody></table></div>'}
function renderBankTab(){renderBanks();renderLeasing();renderBankLoans((D.banks||[]).filter(b=>inRange(b.year)));
 const rows=(D.banks||[]).filter(b=>inRange(b.year)),year=sys().at(-1)?.year,last=rows.filter(b=>b.year===year),sum=k=>last.reduce((a,b)=>a+(+b[k]||0),0);
 const policy=sys().at(-1)?.policy_rate,infl=sys().at(-1)?.inflation;
 $('#ba-kpis').innerHTML=[kpi('Banken aktiv',nf(last.filter(b=>b.active!==false).length)),kpi('Einlagen total',chf(sum('deposits'))),kpi('Kredite total',chf(sum('loans'))),kpi('Leitzins aktuell',pct(policy)),kpi('Teuerung aktuell',pct(infl))].join('');
 $('#ba-events').innerHTML=eventList((D.events||[]).filter(e=>inRange(e.year)&&(/^bank_|^credit_|^account_|^loan_|^lease_/.test(e.event)||e.event==='policy_rate_changed')))}
function renderFirmCash(){const firms=Object.values(D.firms||{}).filter(f=>f.stage!=='bank');
 lines('fi-firm-cash',[{label:'Cash aller Firmen',get:x=>firms.filter(f=>inYear(f,x.year,true)).reduce((a,f)=>a+((f.yearly||[]).find(r=>r.year===x.year)?.cash||0),0)}],{fmt:'chf'})}
function renderFinance(){renderProfitUse();renderFirmCash();renderHoldings();renderFinanceHoldings();renderRndMoney('fi-rnd');lines('fi-labor',[{label:'Offene Stellen',get:x=>x.open_positions},{label:'Abgeworben',get:x=>x.poached_workers},{label:'Lohnniveau',get:x=>x.wage_index_mean,axis:'y2'}]);lines('fi-negative',byGroup('negative_interest_',r=>r.negative_interest_cost||0,'chf'),{fmt:'chf'});lines('fi-debt',byGroup('debt_',r=>Math.max(0,-(r.cash||0)),'chf',true),{fmt:'chf'});lines('fi-interest',byGroup('interest_cost_',r=>r.interest_cost||0,'chf'),{fmt:'chf'});
 const s=sys(),restr=y=>D.events.filter(e=>e.year===y&&e.event==='restructuring').length;
 chart('fi-churn',{type:'bar',data:{labels:s.map(x=>x.year),datasets:[{label:'Eintritte',data:s.map(x=>x.market_entries),backgroundColor:pal()[0]+'bb'},{label:'Konkurse',data:s.map(x=>x.bankruptcies),backgroundColor:css('--bad')+'bb'},{label:'Sanierungen',data:s.map(x=>restr(x.year)),backgroundColor:pal()[3]+'bb'},{type:'line',label:'Strategiewechsel',data:s.map(x=>x.strategy_changes),borderColor:pal()[4],pointRadius:0}]},options:{scales:{x:{grid:{display:false}}}}});
 lines('fi-hhi',[{label:'HHI',get:x=>x.market_concentration}])}
function renderState(){renderStatePage();renderPatentOffences();$('#st-ledger').innerHTML=ledgerHtml();const s=sys();
 chart('st-off',{type:'bar',data:{labels:s.map(x=>x.year),datasets:[{label:'Begangen',data:s.map(x=>x.offences),backgroundColor:pal()[3]+'99'},{label:'Entdeckt',data:s.map(x=>x.offences_detected),backgroundColor:css('--bad')+'cc'}]},options:{scales:{x:{grid:{display:false}}}}});
 chart('st-tko',{type:'bar',data:{labels:s.map(x=>x.year),datasets:[{label:'Übernahmen',data:s.map(x=>x.takeovers),backgroundColor:pal()[0]+'bb'},{label:'Verboten',data:s.map(x=>x.takeovers_blocked),backgroundColor:pal()[1]+'bb'},{label:'Zerschlagungen',data:s.map(x=>x.breakups),backgroundColor:pal()[4]+'bb'}]},options:{scales:{x:{grid:{display:false}}}}});
 const e=evs().filter(x=>['offence_detected','poisoning','takeover','breakup'].includes(x.event)).reverse();
 $('#st-table').innerHTML='<thead><tr><th>Jahr</th><th>Art</th><th>Firma</th><th>Details</th></tr></thead><tbody>'+(e.length?e.map(x=>`<tr class="click" data-firm="${esc(x.firm)}"><td>${x.year}</td><td>${esc(EVENT[x.event])}</td><td>${actorLabel(x.firm)}</td><td>${esc(pretty(x.details))}</td></tr>`).join(''):`<tr><td colspan="4">${empty('Keine Urteile oder Eingriffe im Zeitraum.')}</td></tr>`)+'</tbody>';wireFirmLinks($('#st-table'))}
function renderRnd(){const s=sys(),r=(D.rnd||[]).filter(x=>inRange(x.end_year));const counts=rndCounts(s,r),ok=sumBy(counts,'researched'),failed=sumBy(s,'rnd_failures');
 $('#rd-kpis').innerHTML=[kpi('Forschung gestartet',nf(sumBy(s,'rnd_started'))),kpi('Erforscht',nf(ok),failed?'Erfolgsquote: '+pct(ok/(ok+failed)):''),kpi('Umgesetzt',nf(sumBy(counts,'implemented'))),...(failed?[kpi('Fehlschläge',nf(failed))]:[]),kpi('Ausgaben',chf(sumBy(s,'rnd_project_spend'))),kpi('Neue Marken',nf(r.filter(x=>x.success&&/^(new brand|neue Marke)/.test(String(x.result))).length))].join('');
 chart('rd-count',{type:'bar',data:{labels:s.map(x=>x.year),datasets:[{label:'Erforscht',data:counts.map(x=>x.researched),backgroundColor:css('--good')+'bb'},{label:'Umgesetzt',data:counts.map(x=>x.implemented),backgroundColor:pal()[0]+'bb'},...(failed?[{label:'Fehlschläge',data:s.map(x=>x.rnd_failures),backgroundColor:css('--bad')+'bb'}]:[]),{type:'line',label:'Forschung gestartet',data:s.map(x=>x.rnd_started),borderColor:pal()[2],pointRadius:0}]},options:{scales:{x:{grid:{display:false}},y:{beginAtZero:true}}}});
 renderRndMoney('rd-spend');renderRndTrees();renderPatentTable();
 const P=D.project_labels||{leichtere_flaschen:'Leichtere Flaschen',waermerueckgewinnung:'Wärmerückgewinnung',ausbeute_optimierung:'Ausbeute-Optimierung',routenplanung:'Routenplanung',lagerautomation:'Lagerautomation',robotik:'Robotik',prozessautomation:'Prozessautomation',rezeptur_optimierung:'Rezeptur-Optimierung',neue_marke:'Neue Marke',alkoholfreies_bier:'Alkoholfreies Bier',prognose_software:'Prognose-Software',smart_factory:'Smart Factory',hefezucht:'Eigene Hefezucht',mehrwegsystem:'Mehrwegsystem',klimaneutrale_brauerei:'Klimaneutrale Brauerei',alkoholfreies_produkt:'Alkoholfreies Produkt',neue_geschmacksrichtung:'Neue Geschmacksrichtung',kuerzere_reifezeit:'Kürzere Reifezeit',kuehlkette:'Kühlkette',kommissionier_roboter:'Kommissionier-Roboter',bestellprognose:'Bestellprognose',self_checkout:'Self-Checkout',kundenkarte:'Kundenkarte',onlineshop:'Onlineshop mit Lieferdienst',kassensystem:'Kassen- und Reservationssystem',kuechenautomation:'Küchenautomation',hausbier:'Hausbier und Signature-Drinks'};
 $('#rd-table').innerHTML='<thead><tr><th>Firma</th><th>Projekt</th><th>Schritt</th><th class="num">Start</th><th class="num">Ende</th><th class="num">Kosten</th><th>Ergebnis</th></tr></thead><tbody>'+(r.length?r.slice().reverse().map(x=>`<tr class="click" data-success="${x.success}" data-firm="${esc(x.firm)}"><td>${actorLabel(x.firm)}</td><td>${esc(P[x.project]||x.project)}</td><td>${rndStep(x)}</td><td class="num">${x.start_year}</td><td class="num">${x.end_year}</td><td class="num" data-value="${x.cost}">${chf(x.cost)}</td><td>${x.success?'<span class="badge ok">'+esc(pretty(x.result))+'</span>':'<span class="badge off">kein Ergebnis</span>'}</td></tr>`).join(''):`<tr><td colspan="7">${empty('Im Zeitraum wurde kein Projekt abgeschlossen.')}</td></tr>`)+'</tbody>';wireFirmLinks($('#rd-table'))}

// --- Ereignisse ----------------------------------------------------------
Object.assign(EVENT,{truck_returned:'Lastwagen zurückgegeben',holding_request:'Finanzierung bei der Holding beantragt'});
const EVENT_THEMES={
 'Markt & Preise':['price_increase','price_cut','inflation','trend_change'],
 'Firmen':['market_entry','bankruptcy','restructuring','strategy_change','supplier_switch','capacity_limit','expand_started','expand_finished','capacity_reduced','site_started','site_finished'],
 'Übernahmen & Holdings':['takeover','takeover_blocked','breakup','spin_off','merger','merger_formed','merger_blocked','holding_formed','holding_acquisition','holding_sweep','holding_cover','holding_no_cover','holding_request','holding_sold','holding_takeover','holding_dissolved','holding_daughter_lost'],
 'Finanzen & Banken':['account_opened','bank_payout','bank_entry','bank_failed','bank_switched','policy_rate_changed','policy_rate_emergency','credit_rejected','loan_granted','lease_started','lease_ended','lease_default','lease_transferred'],
 'Börse':['exchange_opened','listed','delisted','stock_crash','stake_bought','stake_sold','stake_lost'],
 'Transport':['transport_switch','carrier_switch','post_tariff','post_capacity','courier_entry','courier_bankrupt','courier_takeover','courier_takeover_blocked','courier_region_closed','courier_region_opened','truck_serviced','service_contract_free','carrier_truck_bought','truck_bought','truck_sold_used','truck_returned','truck_repaired','truck_scrapped','truck_cleared','truck_dealer_entry','truck_dealer_exit'],
 'Forschung':['rnd_started','rnd_success','rnd_failure','rnd_implemented','rnd_inherited','patent_granted','patent_expired'],
 'Staat & Recht':['law_enacted','offence_detected','bundesbeitrag'],
 'Schocks':['heat_summer','harvest_failure','recall','recession','raw_material_shortage','cost_shock','wage_push','poisoning']
};
function renderEvents(){const all=evs();const counts=Object.create(null);all.forEach(e=>counts[e.event]=(counts[e.event]||0)+1);
 if(S.evTypes==null)S.evTypes=new Set(Object.keys(counts).filter(k=>k!=='inflation'));
 const types=Object.keys(counts).sort((a,b)=>counts[b]-counts[a]);
 const groups=new Map([...Object.keys(EVENT_THEMES),'Weitere'].map(name=>[name,[]]));
 for(const t of types)groups.get(Object.keys(EVENT_THEMES).find(name=>EVENT_THEMES[name].includes(t))||'Weitere').push(t);
 const themes=[...groups].filter(([,members])=>members.length);
 $('#ev-themes').innerHTML=themes.map(([name,members],i)=>{
  const n=members.filter(t=>S.evTypes.has(t)).length,total=members.reduce((sum,t)=>sum+counts[t],0);
  return `<button class="chip" data-group="${i}" aria-pressed="${n===0?'false':n===members.length?'true':'mixed'}">${esc(name)} <span class="badge">${nf(total)}</span></button>`
 }).join('');
 $$('#ev-themes .chip').forEach(c=>c.onclick=()=>{const members=themes[c.dataset.group][1],remove=members.every(t=>S.evTypes.has(t));
  members.forEach(t=>remove?S.evTypes.delete(t):S.evTypes.add(t));S.evLimit=200;renderEvents()});
 $('#ev-types').innerHTML=themes.map(([name,members])=>`<strong>${esc(name)}</strong><div class="chips" role="group" aria-label="${esc(name)}">`+
  members.map(t=>`<button class="chip" data-t="${esc(t)}" aria-pressed="${S.evTypes.has(t)}">${esc(EVENT[t]||t)} <span class="badge">${counts[t]}</span></button>`).join('')+'</div>').join('');
 $$('#ev-types .chip').forEach(c=>c.onclick=()=>{const t=c.dataset.t;S.evTypes.has(t)?S.evTypes.delete(t):S.evTypes.add(t);S.evLimit=200;renderEvents()});
 $('#ev-all').onclick=()=>{S.evTypes=new Set(types);renderEvents()};$('#ev-none').onclick=()=>{S.evTypes=new Set();renderEvents()};
 const q=$('#ev-search').value.trim().toLowerCase();
 const rows=all.filter(e=>S.evTypes.has(e.event)&&(!q||fname(e.firm).toLowerCase().includes(q)||String(e.details).toLowerCase().includes(q))).reverse();
 $('#ev-table').innerHTML='<thead><tr><th class="num">Jahr</th><th class="num">Tag</th><th>Art</th><th>Firma</th><th>Details</th></tr></thead><tbody>'+(rows.length?rows.map((e,i)=>`<tr${i>=S.evLimit?' hidden':''}${e.firm?` class="click" data-firm="${esc(e.firm)}"`:''}><td class="num">${e.year}</td><td class="num">${e.day}</td><td>${esc(EVENT[e.event]||e.event)}</td><td>${actorLabel(e.firm)}</td><td>${esc(pretty(e.details))}${eventExtra(e)}</td></tr>`).join(''):`<tr><td colspan="5">${empty('Keine Ereignisse für diese Auswahl. Wähle mehr Arten oder ändere die Suche.')}</td></tr>`)+'</tbody>';
 $('#ev-more').hidden=rows.length<=S.evLimit;$('#ev-more').textContent=`Weitere anzeigen (${nf(rows.length-S.evLimit)} übrig)`;$('#ev-more').onclick=()=>{S.evLimit+=200;renderEvents()};wireFirmLinks($('#ev-table'))}
$('#ev-search').oninput=()=>{S.evLimit=200;renderEvents()};$('#fm-search').oninput=()=>renderFirms();

// --- render --------------------------------------------------------------
// Schematic Switzerland: a rough outline in Swiss grid km, split into Voronoi cells around the region centres.
const CH_OUTLINE=[[485,118],[497,128],[506,136],[520,153],[537,168],[553,187],[565,203],[575,220],[570,240],[590,252],[606,262],[612,268],[625,270],[640,272],[660,276],[680,283],[700,287],[720,280],[735,276],[750,270],[760,264],[770,250],[780,240],[790,230],[800,224],[815,220],[830,210],[834,195],[825,180],[815,170],[812,155],[800,145],[790,140],[775,140],[760,130],[745,118],[730,112],[722,100],[718,80],[705,77],[700,90],[690,105],[670,115],[650,112],[630,100],[610,92],[590,90],[570,96],[555,105],[540,112],[525,115],[510,113],[495,112]];
function clipHalf(poly,a,b){const out=[],mx=(a[0]+b[0])/2,my=(a[1]+b[1])/2,nx=b[0]-a[0],ny=b[1]-a[1],side=p=>(p[0]-mx)*nx+(p[1]-my)*ny;
 for(let i=0;i<poly.length;i++){const p=poly[i],q=poly[(i+1)%poly.length],sp=side(p),sq=side(q);if(sp<=0)out.push(p);if((sp<0)!==(sq<0)){const t=sp/(sp-sq);out.push([p[0]+t*(q[0]-p[0]),p[1]+t*(q[1]-p[1])])}}return out}
function regionCells(){const regs=D.regions||[];return Object.fromEntries(regs.map(r=>{let poly=CH_OUTLINE;for(const o of regs)if(o!==r)poly=clipHalf(poly,[r.x,r.y],[o.x,o.y]);return[r.name,poly]}))}
const MAP_LAYERS={population:'Bevölkerung',firms:'Firmen',capacity:'Händler pro Kopf',margin:'Händlermarge',revenue:'Umsatz pro Region',wage:'Lohnniveau',labor:'Arbeitsmarkt'};
S.mapLayer='population';
function renderMap(){const regs=D.regions||[];const root=$('#map-svg');
 $('#map-layers').innerHTML=Object.entries(MAP_LAYERS).map(([k,l])=>`<button class="chip" data-l="${k}" aria-pressed="${S.mapLayer===k}">${l}</button>`).join('');
 $$('#map-layers .chip').forEach(c=>c.onclick=()=>{S.mapLayer=c.dataset.l;renderMap()});
 if(!regs.length){root.innerHTML=empty('Dieser Lauf hat keine Regionen.');return}
 const year=range.to,rows=Object.fromEntries((D.region_reports||[]).filter(r=>r.year===year).map(r=>[r.region,r]));
 const val={population:r=>r?.population_share,firms:r=>r?.population_share,capacity:r=>r&&r.population?r.retail_capacity/r.population*1e6:null,margin:r=>r?.mean_retail_margin,revenue:r=>r?.consumer_revenue,wage:r=>r?.wage_index,labor:r=>r?.labor_tightness}[S.mapLayer];
 const fmt={population:pct,firms:pct,capacity:v=>nf(v,1)+' pro Mio.',margin:pct,revenue:chf,wage:v=>v==null?'—':'Index '+nf(v,2),labor:v=>v==null?'—':pct(v)+' belegt'}[S.mapLayer];
 const vals=regs.map(r=>val(rows[r.name])).filter(Number.isFinite),lo=Math.min(...vals),hi=Math.max(...vals);
 const shade=v=>v==null?css('--soft'):S.mapLayer==='margin'&&v<0?css('--bad'):css('--brand');
 const alpha=v=>v==null?1:0.15+0.75*(S.mapLayer==='margin'?Math.abs(v)/(Math.max(Math.abs(lo),Math.abs(hi))||1):hi===lo?0.5:(v-lo)/(hi-lo));
 const scale=vals.length?fmt(lo)+' '+Array.from({length:16},(_,i)=>{const v=i===15?hi:lo+(hi-lo)*i/15;return`<span style="display:inline-block;width:6px;height:10px;background:${shade(v)};opacity:${alpha(v).toFixed(2)}"></span>`}).join('')+' '+fmt(hi):'Keine Daten';
 const cells=regionCells(),Y=y=>300-y,pts=p=>p.map(q=>`${q[0].toFixed(1)},${Y(q[1]).toFixed(1)}`).join(' ');
 let svg=`<svg viewBox="475 5 370 230" role="img" aria-label="Schematische Karte der Schweiz, Ebene ${MAP_LAYERS[S.mapLayer]}" style="width:100%;height:auto">`;
 for(const r of regs){const v=val(rows[r.name]);svg+=`<polygon points="${pts(cells[r.name])}" fill="${shade(v)}" fill-opacity="${S.mapLayer==='firms'?0.12:alpha(v).toFixed(2)}" stroke="${css('--panel')}" stroke-width="1.5" tabindex="0"><title>${esc(REGION[r.name]||r.name)}: ${fmt(v)}</title></polygon>`}
 const loc=S.mapLayer==='firms'?(D.firm_locations||[]).filter(l=>l.year===year):[];
 if(S.mapLayer==='firms'){const offs={factory:[-7,-6],distributor:[7,-6],wholesaler:[-7,6],retailer:[7,6]};
  for(const r of regs)for(const st of STAGES){const here=loc.filter(l=>l.region===r.name&&l.stage===st);if(!here.length)continue;const cap=here.reduce((a,l)=>a+l.capacity,0);const [dx,dy]=offs[st];
   svg+=`<circle cx="${r.x+dx}" cy="${Y(r.y)+dy}" r="${(2+Math.sqrt(cap)/2.2).toFixed(1)}" fill="${stageColor()[st]}" fill-opacity=".85"><title>${STAGE[st]} in ${esc(REGION[r.name])}: ${here.length} Firmen, Kapazität ${nf(cap)}</title></circle>`}}
 const labels={genfersee:['Genfersee',551,161],bern:['Bern',607,110],jura_freiburg:['Jura/FR/NE',567,110,-60],nordwestschweiz:['Nordwest',619,51],zuerich:['Zürich',682,45],ostschweiz:['Ost',759,87],zentralschweiz:['Zentral',676,115],tessin:['Tessin',713,162]};
 for(const r of regs){const [name,x,y,angle=0]=labels[r.name]||[r.name,r.x,Y(r.y)],v=val(rows[r.name]);
  const value=S.mapLayer==='firms'?nf(loc.filter(l=>l.region===r.name).length):Number.isFinite(v)?fmt(v):'—';
  svg+=`<text transform="translate(${x} ${y}) rotate(${angle})" text-anchor="middle" font-size="${angle?5.6:7}" font-weight="600" fill="${css('--ink')}" stroke="${css('--panel')}" stroke-width="1.6" stroke-linejoin="round" style="paint-order:stroke;pointer-events:none">${esc(name)}<tspan x="${angle?-3:0}" dy="7" font-size="${angle?5:5.8}" font-weight="400"${angle&&value.length>10?' textLength="29" lengthAdjust="spacingAndGlyphs"':''}>${esc(value)}</tspan></text>`}
 root.innerHTML=svg+'</svg>';
 $('#map-legend').innerHTML=(S.mapLayer==='firms'?STAGES.map(st=>`<span class="dot" style="background:${stageColor()[st]}"></span>${STAGE[st]}`).join(' · ')+' · Kreisgrösse = Kapazität':scale+(S.mapLayer==='margin'?' · rot = negative Marge':''))+` · Jahr ${year} · schematische Karte`;
 $('#map-title').textContent=`${MAP_LAYERS[S.mapLayer]} · Jahr ${year}`;
 $('#map-table').innerHTML='<thead><tr><th>Region</th><th class="num">Bevölkerung</th><th class="num">Händler</th><th class="num">Umsatz</th><th class="num">Marge Händler</th></tr></thead><tbody>'+regs.map(r=>{const x=rows[r.name]||{};return`<tr><td>${esc(REGION[r.name]||r.name)}</td><td class="num" data-value="${x.population_share==null?'':(x.population_share)*100}">${pct(x.population_share)}</td><td class="num" data-value="${x.retailers}">${nf(x.retailers)}</td><td class="num" data-value="${x.consumer_revenue}">${chf(x.consumer_revenue)}</td><td class="num" data-value="${x.mean_retail_margin==null?'':(x.mean_retail_margin)*100}">${pct(x.mean_retail_margin)}</td></tr>`}).join('')+'</tbody>'}
const HABIT={light:'gelegentlich',regular:'regelmässig'};
S.ppClass=null;
function renderPeople(){const rows=(D.classes||[]).filter(r=>r.year<=range.to);if(!rows.length){$('#pp-grid').innerHTML=`<tr><td>${empty('Keine Kundenklassen in diesem Lauf.')}</td></tr>`;return}
 const years=[...new Set(rows.map(r=>r.year))].sort((a,b)=>a-b),sel=$('#pp-year');
 if(S.ppYear==null||!years.includes(S.ppYear))S.ppYear=years[years.length-1];
 sel.innerHTML=years.map(y=>`<option value="${y}"${y===S.ppYear?' selected':''}>Jahr ${y}</option>`).join('');sel.onchange=()=>{S.ppYear=+sel.value;renderPeople()};
 const year=S.ppYear;$('#pp-total').textContent='Total: '+nf(rows.filter(r=>r.year===year).reduce((s,r)=>s+(r.persons||0),0))+' Personen';
 const cur=Object.fromEntries(rows.filter(r=>r.year===year).map(r=>[r.consumer_class,r]));
 const ages=['18-34','35-64','65+'],habits=['light','regular'];
 const cell=(i,a,h)=>{const r=cur[`income_${i}_${a}_${h}`];if(!r)return'<td>—</td>';const fav=Object.entries(r.category_shares||{}).sort((x,y)=>y[1]-x[1])[0];const sel=S.ppClass===r.consumer_class;
  return`<td class="click" data-c="${esc(r.consumer_class)}" tabindex="0" style="cursor:pointer;${sel?'outline:2px solid var(--brand);':''}background:${css('--brand')}${Math.round(40+150*(r.purchase_rate||0)).toString(16).padStart(2,'0')}"><b>${nf((r.persons||0)/1000)}k</b><br><small>${pct(r.purchase_rate)} · ${fav?esc(CAT[fav[0]]||fav[0]):''}</small></td>`};
 $('#pp-grid').innerHTML=`<thead><tr><th>Einkommen</th>${ages.map(a=>habits.map(h=>`<th>${a} J., ${HABIT[h]}</th>`).join('')).join('')}</tr></thead><tbody>${[1,2,3,4,5].map(i=>`<tr><td class="lbl">Stufe ${i}${i===1?' (tief)':i===5?' (hoch)':''}</td>${ages.map(a=>habits.map(h=>cell(i,a,h)).join('')).join('')}</tr>`).join('')}</tbody>`;
 $$('#pp-grid td[data-c]').forEach(td=>{const go=()=>{S.ppClass=td.dataset.c;renderPeople();$('#pp-detail').scrollIntoView({block:'nearest'})};td.onclick=go;td.onkeydown=e=>{if(e.key==='Enter')go()}});
 const det=$('#pp-detail');if(!S.ppClass||!cur[S.ppClass]){det.innerHTML=empty('Wähle oben eine Klasse, um ihre Personas zu sehen.');return}
 const r=cur[S.ppClass],ps=(D.personas||[]).filter(p=>p.consumer_class===S.ppClass);
 const shares=Object.entries(r.category_shares||{}).map(([c,v])=>`${CAT[c]||c} ${pct(v)}`).join(' · ');
 det.innerHTML=`<div class="card"><h3>Klasse: Einkommen ${r.income_level}, ${esc(r.age_group)} Jahre, trinkt ${HABIT[r.drinking_habit]||r.drinking_habit}</h3>
 <div class="kpis">${kpi('Personen',nf(r.persons))}${kpi('Einheiten pro Person und Jahr',nf(r.units_per_person,0))}${kpi('Höchstpreis',nf(r.max_price,2)+' CHF')}${kpi('Gekauft',pct(r.purchase_rate))}${kpi('Bezahlter Preis',nf(r.avg_price_paid,2)+' CHF')}</div><p class="hint">Kategorien: ${esc(shares)}</p>
 <div class="grid">${ps.map(p=>`<div class="card"><div style="display:flex;gap:12px;align-items:center"><div aria-hidden="true" style="width:48px;height:48px;border-radius:50%;background:${p.gender==='woman'?pal()[6]:pal()[2]};color:#fff;display:grid;place-items:center;font-weight:700">${esc(p.first_name[0]+p.surname[0])}</div><div><b>${esc(p.first_name)} ${esc(p.surname)}</b>, ${p.age}<br><small>${esc(p.job)} · ${esc(REGION[p.region]||p.region||'')}</small></div></div>
 <p style="margin:10px 0 4px">«${esc(p.priority_de)}»</p><p class="hint">Einkommen ${nf(p.monthly_income_range[0])}–${nf(p.monthly_income_range[1])} CHF pro Monat · trinkt ${HABIT[p.drinking_habit]||p.drinking_habit} · kauft oft ${esc(pretty(p.typical_brand))}</p></div>`).join('')}</div></div>`}
// Money flow of one firm in one year as a circular flow: the firm in the middle, its partners around it.
const FLOW_REASON={Zuckersteuer:'Zuckersteuer auf Softdrinks, steckt im Stückpreis',Pfandsystem:'Pfand auf Flaschen und Dosen',Gewinnsteuer:'Gewinnsteuer auf den Jahresgewinn',Alkoholsteuer:'Alkoholsteuer, steckt im Rohstoffpreis',Zoll:'Zoll auf importierte Ware',Schuldenschnitt:'Die Bank erlässt Schulden, damit die letzte Firma der Stufe bleibt',Patentgebühr:'Gebühr für ein Patent (einmalig)',Verrechnungssteuer:'Verrechnungssteuer (35 %) auf die Dividende, geht an den Bund'};
const FLOW_CF={dividende_an:'Anteil am Gewinn für Beteiligte',dividende_von:'Anteil am Gewinn einer Beteiligung',kapital_von:'neues Eigenkapital',beteiligung:'Kauf eines Anteils',beteiligung_verkauft:'Verkauf eines Anteils',uebernahme:'Kaufpreis samt übernommenen Schulden',uebernommen:'Kasse geht an den Käufer'};
const flowName=k=>{const [g,r]=k.split(':');if(k==='rohstoffe')return'Rohstoffe & Produktion';if(r===undefined)return D.firms[k]?fname(k):k;if(g==='staat')return r.startsWith('Busse')?'Busse: '+(OFFENCE[r.slice(6)]||r.slice(6)):r;
 return({uebernahme:'Übernahme von ',uebernommen:'Kasse an ',dividende_an:'Dividende an ',dividende_von:'Dividende von ',beteiligung:'Beteiligung an ',beteiligung_verkauft:'Beteiligung verkauft: ',kapital_von:'Kapital von ',vertragsstrafe:'Vertragsstrafe: ',bank:''}[g]??'')+(D.firms[r]?fname(r):r)};
// Partners around the firm: position in the picture, colour and the arrow labels.
const FLOW_NODES=[
 {k:'kunden',label:'Kunden',x:120,y:300,c:3,lin:'Umsatz'},
 {k:'lieferanten',label:'Lieferanten',x:840,y:300,c:6,lout:'Einkauf'},
 {k:'staat',label:'Staat',x:480,y:62,c:4,lout:'Steuern, Zoll, Bussen'},
 {k:'beteiligungen',label:'Beteiligungen',x:180,y:92,c:5,lin:'Dividenden, Kapital',lout:'Dividenden, Käufe'},
 {k:'forschung',label:'Forschung',x:780,y:92,c:8,lin:'Schadenersatz',lout:'F&E, Schadenersatz'},
 {k:'personal',label:'Mitarbeitende',x:180,y:508,c:1,lout:'Löhne'},
 {k:'bank',label:'Bank',x:480,y:540,c:7,lin:'Schuldenschnitt',lout:'Zinsen'},
 {k:'betrieb',label:'Betrieb & Logistik',x:780,y:508,c:2,lout:'Fixkosten, Transport, Lager'}];
function flowGroups(id,year){const r=firm(id).yearly.find(x=>x.year===year)||{},paid=r.paid_to||{},cf=r.cash_flows||{};
 const G=Object.fromEntries(FLOW_NODES.map(n=>[n.k,{in:[],out:[]}]));
 const put=(g,dir,n,v,info,firmId)=>{if(v>0.5)G[g][dir].push({n,v,info,firm:firmId||null})};
 const itemRows=(items,group,dir)=>{for(const [key,item] of Object.entries(items||{})){const split=key.lastIndexOf('|'),partner=key.slice(0,split),category=key.slice(split+1);if(partner.startsWith('staat:'))continue;const f=D.firms[partner],name=partner==='konsumenten'?'Konsumenten':partner==='export'?'Export':flowName(partner);put(group,dir,name,item.chf,[f?stageLabel(f):'',CAT[category]||category].filter(Boolean).join(' · '),f?partner:null);const row=G[group][dir].at(-1);if(item.chf>0.5&&row)row.units=item.units}}
 if(Object.keys(r.sold_items||{}).length){itemRows(r.sold_items,'kunden','in');put('kunden','in','Weitere Verkäufe',(r.revenue||0)-Object.values(r.sold_items).reduce((n,x)=>n+x.chf,0),'Ohne Produktangabe')}else put('kunden','in','Umsatz',r.revenue,'Verkäufe an Kunden');
 itemRows(r.paid_items,'lieferanten','out');
 for(const [k,v] of Object.entries(paid)){const known=Object.entries(r.paid_items||{}).filter(([key])=>key.slice(0,key.lastIndexOf('|'))===k).reduce((n,[,x])=>n+x.chf,0);k.startsWith('staat:')?put('staat','out',flowName(k),v,FLOW_REASON[k.slice(6)]||''):put('lieferanten','out',flowName(k),v-known,D.firms[k]?stageLabel(firm(k)):'eigene Produktion',D.firms[k]?k:null)}
 put('lieferanten','out','Ohne Zuordnung',(r.purchase_cost||0)-Object.values(paid).reduce((a,v)=>a+v,0),'Lauf ohne Empfängerdaten');
 put('personal','out','Löhne',r.wage_cost,'');put('personal','out','Einstellung',r.hiring_cost,'Kosten für neue Mitarbeitende');
 put('betrieb','out','Fixkosten',r.fixed_cost,'Miete, Maschinen, Abschreibungen');put('betrieb','out','Handling & Transport',r.handling_cost,'');
 put('betrieb','out','Lager',r.holding_cost,'');put('betrieb','out','Rückstand',r.backlog_cost,'Strafkosten für offene Aufträge');
 const rs=rndSplit((D.rnd||[]).filter(x=>x.firm===id),year,r.rnd_cost||0);put('forschung','out','Forschung',rs.research,'Forschungsprojekte');put('forschung','out','Umsetzung',rs.implementation,'Umsetzung erforschter Stufen');put('bank','out','Zinsen',r.interest_cost,'');
 for(const [k,v] of Object.entries(cf)){const [g,other='']=k.split(':'),grp=g==='staat'?'staat':g==='schadenersatz'?'forschung':g==='vertragsstrafe'?(v>0?'lieferanten':'kunden'):['bank','bankpleite'].includes(g)?'bank':Object.hasOwn(FLOW_CF,g)?'beteiligungen':'betrieb';
  const info=g==='schadenersatz'?'Schadenersatz wegen Patentverletzung':g==='vertragsstrafe'?'Vertragsstrafe wegen zu wenig gelieferter Ware':g==='staat'?(FLOW_REASON[other]||(other.startsWith('Busse')?'Straftat wurde entdeckt':'')):g==='bankpleite'?'Verlust bei Bankpleite (nur 30 % gesichert)':g==='bank'?(FLOW_REASON[other]||''):FLOW_CF[g]||'';
  put(grp,v>0?'in':'out',g==='schadenersatz'?(v>0?'Schadenersatz von ':'Schadenersatz an ')+(D.firms[other]?fname(other):other):g==='vertragsstrafe'?(v>0?'Vertragsstrafe von ':'Vertragsstrafe an ')+(D.firms[other]?fname(other):other):flowName(k),Math.abs(v),info,D.firms[other]?other:null)}
 for(const g of Object.values(G)){g.in.sort((a,b)=>b.v-a.v);g.out.sort((a,b)=>b.v-a.v)}
 return G}
const sumV=a=>a.reduce((s,x)=>s+x.v,0);
function flowSvg(id,year,G,sel){const W=960,H=600,C={x:480,y:300,w:250,h:124},NW=176,NH=58;
 const tin=Object.values(G).reduce((a,g)=>a+sumV(g.in),0),tout=Object.values(G).reduce((a,g)=>a+sumV(g.out),0),net=tin-tout;
 const max=Math.max(1,...Object.values(G).flatMap(g=>[sumV(g.in),sumV(g.out)]));
 const edge=(b,tx,ty)=>{const dx=tx-b.x,dy=ty-b.y,s=Math.min(b.w/2/Math.abs(dx||1e-9),b.h/2/Math.abs(dy||1e-9));return[b.x+dx*s,b.y+dy*s]};
 const halo='paint-order:stroke;stroke:var(--panel);stroke-width:5px;stroke-linejoin:round';let arrows='',labels='',nodes='';
 for(const n of FLOW_NODES){const g=G[n.k],nb={x:n.x,y:n.y,w:NW,h:NH},both=g.in.length&&g.out.length;
  for(const [dir,items] of [['in',g.in],['out',g.out]]){if(!items.length)continue;const v=sumV(items),w=2+15*Math.sqrt(v/max);
   // Two arrows between the same pair bend to opposite sides.
   const off=both?(dir==='in'?-14:14):0,[ax,ay]=edge(C,n.x,n.y),[bx,by]=edge(nb,C.x,C.y),len=Math.hypot(bx-ax,by-ay),px=-(by-ay)/len,py=(bx-ax)/len;
   let [sx,sy,ex,ey]=dir==='out'?[ax,ay,bx,by]:[bx,by,ax,ay];sx+=px*off;sy+=py*off;ex+=px*off;ey+=py*off;
   const bend=(both?off*1.6:18),cx=(sx+ex)/2+px*bend,cy=(sy+ey)/2+py*bend,dl=Math.hypot(ex-cx,ey-cy),ux=(ex-cx)/dl,uy=(ey-cy)/dl,head=Math.max(11,w*1.5);
   const tx=ex-ux*head,ty=ey-uy*head,col=dir==='in'?'var(--good)':'var(--c2)';
   arrows+=`<path d="M${sx},${sy}Q${cx},${cy} ${tx},${ty}" fill="none" stroke="${col}" stroke-width="${w}" stroke-opacity=".85"><title>${esc(n.label)}: ${chf(v)}</title></path>`+
    `<polygon points="${ex},${ey} ${tx-uy*head*.6},${ty+ux*head*.6} ${tx+uy*head*.6},${ty-ux*head*.6}" fill="${col}"/>`;
   let nx=px,ny=py;if(ny>0||(Math.abs(ny)<1e-6&&nx<0)){nx=-nx;ny=-ny}
   // Labels sit beside the arrow, above it when the arrow runs sideways.
   const side=Math.abs(ny)>.5?w/2+22:0,mx=.25*sx+.5*cx+.25*tx+nx*side,my=.25*sy+.5*cy+.25*ty+ny*side,name=items.length===1?items[0].n:(dir==='in'?n.lin:n.lout)||n.label;
   labels+=`<text x="${mx}" y="${my-4}" text-anchor="middle" font-size="13" style="${halo}"><tspan font-weight="600">${esc(name)}</tspan><tspan x="${mx}" dy="16" fill="var(--muted)">${chf(v)}</tspan></text>`}
  const active=g.in.length||g.out.length,on=sel===n.k;
  nodes+=`<g class="flow-node${active?'':' off'}${on?' on':''}" data-k="${n.k}" ${active?`tabindex="0" role="button" aria-pressed="${on}" aria-label="${esc(n.label)} anzeigen"`:''}>`+
   `<rect x="${n.x-NW/2}" y="${n.y-NH/2}" width="${NW}" height="${NH}" rx="14" fill="var(--c${n.c})" fill-opacity="${on?.32:.14}" stroke="var(--c${n.c})" stroke-width="${on?3:2}"/>`+
   `<text x="${n.x}" y="${n.y-3}" text-anchor="middle" font-size="15" font-weight="700">${esc(n.label)}</text>`+
   `<text x="${n.x}" y="${n.y+16}" text-anchor="middle" font-size="12" fill="var(--muted)">${active?[g.in.length?'+'+chf(sumV(g.in)):'',g.out.length?'−'+chf(sumV(g.out)):''].filter(Boolean).join(' · '):'kein Geldfluss'}</text></g>`}
 const center=`<rect x="${C.x-C.w/2}" y="${C.y-C.h/2}" width="${C.w}" height="${C.h}" rx="16" fill="var(--panel)" stroke="currentColor" stroke-width="2.5"/>`+
  `<text x="${C.x}" y="${C.y-24}" text-anchor="middle" font-size="17" font-weight="700">${esc(firm(id).name.length>26?firm(id).name.slice(0,25)+'…':firm(id).name)}</text>`+
  `<text x="${C.x}" y="${C.y}" text-anchor="middle" font-size="13" fill="var(--muted)">rein ${chf(tin)} · raus ${chf(tout)}</text>`+
  `<text x="${C.x}" y="${C.y+28}" text-anchor="middle" font-size="15" font-weight="700" fill="${net>=0?'var(--good)':'var(--bad)'}">${net>=0?'Bleibt in der Kasse +':'Aus der Kasse −'}${chf(Math.abs(net))}</text>`;
 return`<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Geldfluss Jahr ${year}">${arrows}${center}${nodes}${labels}</svg>`}
function flowDetail(id,year,G,k){const box=$('#flow-detail');if(!k){box.innerHTML=`<p class="hint">Grün fliesst Geld zur Firma, orange fliesst es weg. Die Dicke zeigt den Betrag. Klicke auf einen Partner für die Einzelheiten, ‹ und › wechseln das Jahr.</p>`;return}
 const n=FLOW_NODES.find(x=>x.k===k),g=G[k],max=Math.max(...[...g.in,...g.out].map(x=>x.v));
 const rows=(items,dir)=>items.map(x=>`<div class="flow-row"><div><b>${x.firm?`<a href="#" data-go="${esc(x.firm)}">${esc(x.n)}</a>`:esc(x.n)}</b>${x.info?`<span class="hint"> · ${esc(x.info)}</span>`:''}</div>`+
  `<div class="flow-bar"><span style="width:${Math.max(1,x.v/max*100)}%;background:${dir==='in'?'var(--good)':'var(--c2)'}"></span></div><div class="num">${dir==='in'?'+':'−'}${chf(x.v)}${x.units!=null?`<br><small>${nf(x.units)} Einheiten</small>`:''}</div></div>`).join('');
 box.innerHTML=`<h4>${esc(n.label)}</h4>${g.in.length?`<p class="hint">Fliesst zur Firma: ${chf(sumV(g.in))}</p>${rows(g.in,'in')}`:''}${g.out.length?`<p class="hint">Fliesst weg: ${chf(sumV(g.out))}</p>${rows(g.out,'out')}`:''}`;
 $$('#flow-detail [data-go]').forEach(a=>a.onclick=e=>{e.preventDefault();showActor(a.dataset.go)})}
function openFlow(id,year,sel=null){navigateView(()=>renderFlow(id,year,sel))}
function renderFlow(id,year,sel=null){S.flow={id,year,sel};const dlg=$('#flow'),years=firm(id).yearly.map(r=>r.year).filter(inRange),G=flowGroups(id,year);
 $('#flow-title').textContent=`Geldfluss ${firm(id).name} – Jahr ${year}`;
 const i=years.indexOf(year);$('#flow-prev').disabled=i<=0;$('#flow-next').disabled=i<0||i>=years.length-1;
 $('#flow-prev').onclick=()=>openFlow(id,years[i-1],sel);$('#flow-next').onclick=()=>openFlow(id,years[i+1],sel);
 if(sel&&!(G[sel].in.length||G[sel].out.length))sel=null;
 $('#flow-body').innerHTML=flowSvg(id,year,G,sel);flowDetail(id,year,G,sel);
 $$('#flow-body .flow-node[tabindex]').forEach(el=>{const go=()=>openFlow(id,year,sel===el.dataset.k?null:el.dataset.k);el.onclick=go;el.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();go()}}});
 dlg.onkeydown=e=>{if(e.altKey)return;if(e.key==='ArrowLeft'&&!$('#flow-prev').disabled)$('#flow-prev').click();if(e.key==='ArrowRight'&&!$('#flow-next').disabled)$('#flow-next').click()};
 $('#flow-close').onclick=closeFlow;if(!dlg.open)dlg.showModal()}
function closeFlow(){navigateView(()=>{S.flow=null;$('#flow').close()})}
$('#flow').addEventListener('cancel',e=>{e.preventDefault();closeFlow()});
$('#flow').addEventListener('click',e=>{if(e.target.id==='flow')closeFlow()});

// Chat with the local model through python -m market_sim.serve.
(function(){const box=$('#chat'),log=$('#chat-log'),input=$('#chat-input');
 const open=v=>{box.hidden=!v;box.style.display=v?'flex':'none';$('#chat-open').setAttribute('aria-expanded',v);if(v)input.focus()};
 // Opened as a file there is no chat server, so do not offer the chat.
 $('#chat-open').hidden=location.protocol==='file:';
 $('#chat-open').onclick=()=>open(box.hidden);$('#chat-close').onclick=()=>open(false);
 box.addEventListener('keydown',e=>{if(e.key==='Escape')open(false)});
 const add=(who,html)=>{const d=document.createElement('div');d.style.cssText=who==='me'?'justify-self:end;background:var(--brand);color:var(--brand-ink);padding:8px 12px;border-radius:12px 12px 2px 12px;max-width:85%':'background:var(--soft);padding:8px 12px;border-radius:12px 12px 12px 2px;max-width:92%';d.innerHTML=html;log.appendChild(d);log.scrollTop=log.scrollHeight;return d};
 $('#chat-form').onsubmit=async e=>{e.preventDefault();const q=input.value.trim();if(!q)return;input.value='';add('me',esc(q));
  if(location.protocol==='file:'){add('bot','Der Chat braucht den lokalen Server. Starte im Projektordner <code>python -m market_sim.serve</code> und öffne dann <code>http://localhost:8770/dashboard.html</code>.');return}
  const wait=add('bot','<span class="hint">Das Modell denkt nach …</span>');$('#chat-send').disabled=true;
  try{const r=await fetch('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({question:q})});if(!r.ok)throw new Error(r.status);const a=await r.json();
   wait.innerHTML=esc(pretty(a.answer)).replace(/\n/g,'<br>')+(a.sources&&a.sources.length?`<div class="hint" style="margin-top:6px">Quellen: ${a.sources.map(esc).join(' · ')}</div>`:'')}
  catch(err){wait.innerHTML='Keine Antwort vom Chat-Server. Läuft <code>python -m market_sim.serve</code> und ist das Sprachmodell erreichbar?'}
  finally{$('#chat-send').disabled=false;input.focus()}}})();
const VIEWS={chronicle:renderChronicle,map:renderMap,overview:renderOverview,market:()=>{renderMarket();renderPeople();renderStructure()},firms:renderFirms,compare:renderCompare,chain:renderChain,finance:renderFinance,statements:renderStatements,banks:renderBankTab,stocks:renderStocks,state:renderState,rnd:renderRnd,couriers:renderCouriers,events:renderEvents};
function render(){destroy();VIEWS[S.tab]();syncFirmWindow()}
const start=readHash();range={from:start.from,to:start.to};syncRange();S.fmFirm=S.lastFirm=start.firm;showTab(start.tab||'overview');viewHistory.push(viewSnapshot());viewIndex=0;viewReady=true;history.replaceState({dashboardView:0},'',viewHash());history.scrollRestoration='manual';backState();
__SEARCH__
__TABLE_FILTERS__
__EXPORT__
installExports();
__STOCK_COMPARE__
__ETFS__
__RND__
__CARRIERS__
__GLOSSARY__
__TRUCKS__
__HOLDINGS__
__FINANCIALS__
__CONTRACTS__
</script></body></html>'''


def _texts(data: dict, config, out: Path, seed: int, years: int) -> dict:
    """Stories and chronicle from templates (Phase 49): fast and deterministic, no cache needed."""
    from market_sim.texts import generate_texts

    # The text generator writes decimal commas (fact check of the game); the dashboard uses points.
    text = json.dumps(generate_texts(data, None, seed=seed), ensure_ascii=False)
    return json.loads(re.sub(r"(\d),(\d\d) (?=Mia\.|Prozent)", r"\1.\2 ", text))


def main(argv: list[str] | None = None) -> Path:
    config = load_market_config()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--years", type=int, default=config.simulation.years)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--days-per-year", type=int)
    parser.add_argument("--out", help="output folder (default: runs, with --rebuild the folder of PATH)")
    parser.add_argument("--rebuild", metavar="PATH",
                        help="write an existing dashboard.html again with the current template, without a simulation")
    parser.add_argument("--open", action="store_true", dest="open_browser")
    parser.add_argument("--no-texts", action="store_false", dest="texts",
                        help="Chronik und Firmengeschichten weglassen")
    parser.add_argument("--texts", action="store_true", help=argparse.SUPPRESS)
    add_progress_arguments(parser)
    args = parser.parse_args(argv)
    if args.rebuild:
        source = Path(args.rebuild)
        try:
            data = load_dashboard_data(source)
        except OSError:
            parser.error(f"Die Datei {source} kann nicht gelesen werden.")
        except ValueError:
            parser.error(f"Die Datei {source} enthält keine lesbaren Dashboard-Daten.")
        return _publish(data, Path(args.out or source.parent), args.open_browser)
    args.out = args.out or "runs"
    days = args.days_per_year or config.simulation.days_per_year
    effective = config.model_copy(update={"simulation": config.simulation.model_copy(
        update={"years": max(1, args.years), "days_per_year": days}
    )})
    network = load_firms()
    result = run_simulation(args.years, args.seed, days, effective, network, progress=args.progress)
    data = build_dashboard_data(result, network, effective, args.seed)
    if args.texts:
        data["texts"] = _texts(data, effective, Path(args.out), args.seed, args.years)
    return _publish(data, Path(args.out), args.open_browser)


def _publish(data: dict, out: Path, open_browser: bool) -> Path:
    path = write_dashboard_html(data, out / "dashboard.html").resolve()
    print(path)
    runs = next((folder for folder in path.parents if folder.name == "runs"), None)
    if runs is not None:
        try:
            write_index(runs)
        except OSError as error:  # the dashboard itself is already written
            print(f"Startseite nicht aktualisiert: {error}", file=sys.stderr)
    if open_browser:
        webbrowser.open(path.as_uri())
    return path


if __name__ == "__main__":
    main()
