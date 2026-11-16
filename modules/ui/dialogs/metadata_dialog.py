"""
Metadata Inspection Modal Component
"""

from typing import Optional, Dict, Any
from nicegui import ui
from modules.ui.theme import THEME


class MetadataDialog(ui.dialog):
    """Clean, high-contrast metadata inspector modal."""
    def __init__(self, metadata: Optional[Dict[str, Any]]):
        super().__init__()
        with self, ui.card().classes(
            f"w-[560px] max-w-[90vw] bg-[{THEME['card']}] text-white "
            f"border border-[{THEME['border']}] p-4 rounded-xl shadow-2xl flex flex-col no-wrap overflow-hidden"
        ):
            with ui.row().classes('w-full justify-between items-center border-b border-slate-700/60 pb-2 shrink-0'):
                with ui.row().classes('items-center gap-2'):
                    ui.icon('info', color='yellow', size='sm')
                    ui.label('RECORDING METADATA').classes('text-sm font-bold text-yellow-400 font-mono tracking-wide')
                ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            with ui.column().classes('w-full gap-2 mt-2 max-h-[460px] overflow-y-auto pr-1 flex-grow min-h-0 no-wrap'):
                if not metadata:
                    ui.label('No metadata available').classes('text-slate-400')
                else:
                    for k, v in metadata.items():
                        with ui.row().classes('w-full justify-between border-b border-slate-700/60 pb-1'):
                            ui.label(str(k)).classes('text-slate-400 text-xs font-semibold')
                            ui.label(str(v)).classes('text-white text-xs font-mono')
