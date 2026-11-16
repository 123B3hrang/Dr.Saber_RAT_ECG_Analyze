"""
Scientific References & Evidence Dossier Modal (50+ Papers).
Single Responsibility: Host and present scientific references and bibliography.
"""

from nicegui import ui
from modules.dossier_workspace import build_scientific_dossier_workspace


class ScientificReferencesDialog(ui.dialog):
    """
    Dedicated Scientific References & Evidence Dossier modal (50+ Papers).
    """
    def __init__(self):
        super().__init__()
        with self, ui.card().classes(
            'w-[1300px] max-w-[98vw] h-[860px] max-h-[96vh] bg-[#1E293B] text-white '
            'border border-cyan-500/40 p-3 flex flex-col no-wrap gap-2 rounded-2xl shadow-2xl overflow-hidden'
        ):
            with ui.row().classes('w-full justify-between items-center border-b border-slate-700 pb-2 shrink-0'):
                with ui.row().classes('items-center gap-2.5'):
                    ui.icon('menu_book', color='cyan', size='md').classes('p-1.5 bg-cyan-950/70 rounded-lg border border-cyan-500/30')
                    with ui.column().classes('gap-0'):
                        ui.label('Scientific References & Evidence Dossier (50+ Papers)').classes(
                            'text-base font-black text-cyan-400 tracking-wide font-sans'
                        )
                        ui.label('International Guidelines & Peer-Reviewed Literature with Direct Links').classes(
                            'text-xs text-slate-400'
                        )
                ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            with ui.column().classes('w-full flex-grow min-h-0 overflow-hidden p-0 no-wrap'):
                build_scientific_dossier_workspace()
