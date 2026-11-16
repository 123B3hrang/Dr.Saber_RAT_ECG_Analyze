"""
Footer Status Bar Component (34px Fixed).
Single Responsibility: Construct the application status bar and scientific references trigger.
"""

from typing import Callable
from nicegui import ui
from modules.ui.state import _ui


def create_footer(on_references_clicked: Callable[[], None]):
    """
    Renders bottom status bar with operational status, official Persian swarm motto,
    and scientific references dialog trigger.
    """
    with ui.footer().classes(
        'bg-[#0F172A] border-t border-[#334155] text-slate-300 text-[11px] px-4 py-0 flex justify-between items-center h-[34px] z-50'
    ):
        _ui['status'] = ui.label('Initializing Dr. Saber Suite…').classes('text-xs font-mono text-slate-300')

        # Official Swarm Motto (Requested by Commander Behrang)
        ui.label('«به احترام هر مغز فعالی، چه ماهیچه‌ای چه دیجیتالی»').classes(
            'font-vazir text-cyan-300 font-bold text-xs tracking-wide'
        )

        with ui.row().classes('items-center gap-2 no-wrap'):
            ui.button('SCIENTIFIC REFERENCES (50+ PAPERS)', on_click=on_references_clicked).props(
                'flat dense size=xs color=cyan icon=menu_book no-caps'
            ).classes('text-[10px] font-bold')
            ui.separator().props('vertical').classes('h-4 bg-slate-700')
            ui.label('Dr. Saber Rat ECG • Ph7-12 Lambeth II').classes('text-[10px] text-slate-400 font-mono')
            ui.icon('verified', color='cyan', size='xs')
