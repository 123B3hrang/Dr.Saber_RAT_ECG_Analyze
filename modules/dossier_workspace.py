"""
Dr. Saber RAT ECG - Scientific References Dossier Workspace Module
=================================================================
Dedicated full-page workspace for browsing, searching, and opening all 50+
peer-reviewed international guidelines, biophysical standards, and publications
supporting the Dr. Saber Rat ECG Analysis Platform.
Features direct HTTPS links to DOI, PubMed, and publishers.
"""

from nicegui import ui
from modules.scientific_references import SCIENTIFIC_PAPERS


def build_scientific_dossier_workspace():
    """Builds the full dedicated Scientific References Dossier workspace."""
    with ui.column().classes('w-full h-full min-h-0 gap-3 p-3 overflow-hidden no-wrap'):
        # Header & Search Card
        with ui.card().classes('w-full bg-[#0E1524] border border-[#1E293B] p-3.5 rounded-xl shadow-md flex flex-col gap-2 shrink-0'):
            with ui.row().classes('w-full justify-between items-center'):
                with ui.row().classes('items-center gap-2.5'):
                    ui.icon('menu_book', color='cyan', size='md').classes('p-1.5 bg-cyan-950/60 rounded-lg border border-cyan-500/30')
                    with ui.column().classes('gap-0'):
                        ui.label('Scientific References & Evidence Dossier (50+ Peer-Reviewed Papers)').classes(
                            'text-base font-extrabold text-cyan-400 tracking-wide font-sans'
                        )
                        ui.label('International Guidelines, Biophysical Rat Standards & Literature Supporting Dr. Saber Platform').classes(
                            'text-xs text-slate-400'
                        )
                
                with ui.row().classes('items-center gap-3'):
                    dossier_count = ui.badge(f"{len(SCIENTIFIC_PAPERS)} papers", color='cyan-9').classes('text-xs px-2.5 py-1 font-bold font-mono')
                    search_box = ui.input(placeholder='Search authors, titles, guidelines, topics...').props(
                        'dense dark outlined clearable debounce="100"'
                    ).classes('w-[320px] text-xs font-sans')

        # Papers List Container (Scrollable)
        papers_container = ui.column().classes('w-full flex-grow min-h-0 gap-2.5 overflow-y-auto pr-2 no-wrap')

        def render_papers(filter_q=""):
            papers_container.clear()
            with papers_container:
                q = filter_q.strip().lower()
                count = 0
                for p in SCIENTIFIC_PAPERS:
                    if q:
                        match = (
                            q in p['category'].lower()
                            or q in p['authors'].lower()
                            or q in str(p['year'])
                            or q in p['title'].lower()
                            or q in p['journal'].lower()
                            or q in p['relevance'].lower()
                        )
                        if not match:
                            continue
                    count += 1
                    with ui.card().classes(
                        'w-full bg-[#0E1524] border border-slate-800 hover:border-cyan-500/50 p-3.5 rounded-xl flex flex-col gap-2 transition-all shadow'
                    ):
                        with ui.row().classes('w-full justify-between items-start gap-2'):
                            with ui.row().classes('items-center gap-2 flex-wrap'):
                                ui.badge(f"#{p['id']}", color='slate-800').classes('text-[10px] font-mono font-bold text-slate-400 px-2 py-0.5 border border-slate-700')
                                ui.badge(p['category'], color='blue-grey-9').classes('text-[10px] text-cyan-300 font-bold')
                                ui.badge(str(p['year']), color='grey-9').classes('text-[10px] text-amber-300 font-mono')
                                ui.label(p['title']).classes('text-sm font-bold text-white')
                            
                            url = p.get('url', '#')
                            if url and url != '#':
                                ui.button('OPEN ↗', on_click=lambda u=url: ui.open(u, new_tab=True)).props(
                                    'flat dense size=xs color=cyan icon=open_in_new no-caps'
                                ).classes('text-[11px] font-bold')

                        with ui.row().classes('w-full justify-between items-center text-xs text-slate-400'):
                            ui.label(f"{p['authors']} • {p['journal']}").classes('italic')

                        with ui.row().classes('w-full bg-slate-900/60 p-2 rounded-lg border border-cyan-950 text-xs gap-1 items-start'):
                            ui.label('💡 Biophysical Relevance:').classes('text-cyan-400 font-bold text-[11px] shrink-0')
                            ui.label(p['relevance']).classes('text-slate-300 text-[11px]')

                dossier_count.set_text(f"{count} / {len(SCIENTIFIC_PAPERS)} papers")

        render_papers()
        search_box.on_value_change(lambda e: render_papers(e.value or ""))
