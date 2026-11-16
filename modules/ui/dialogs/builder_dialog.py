"""
Custom Arrhythmia Builder & Research Studio Modal Component
"""

from typing import Optional, Any
from nicegui import ui
from modules.custom_arrhythmia_builder import CustomArrhythmiaManager
from modules.storage_paths import get_custom_arrhythmias_file
from modules.studio_workspace import build_arrhythmia_studio_workspace
from modules.ui.state import S


class CustomArrhythmiaDialog(ui.dialog):
    """
    Dedicated Custom Arrhythmia Builder modal.
    Powered by pure NiceGUI components with zero raw Vue template errors.
    """
    def __init__(self, manager: Optional[CustomArrhythmiaManager] = None, app_state: Any = None):
        super().__init__()
        if manager is None:
            manager = CustomArrhythmiaManager(get_custom_arrhythmias_file())
        if app_state is None:
            app_state = S

        with self, ui.card().classes(
            'w-[1360px] max-w-[98vw] h-[880px] max-h-[96vh] bg-[#1E293B] text-white '
            'border border-cyan-500/40 p-3 flex flex-col no-wrap gap-2 rounded-2xl shadow-2xl overflow-hidden'
        ):
            with ui.row().classes('w-full justify-between items-center border-b border-slate-700 pb-2 shrink-0'):
                with ui.row().classes('items-center gap-2.5'):
                    ui.icon('tune', color='cyan', size='md').classes('p-1.5 bg-cyan-950/70 rounded-lg border border-cyan-500/30')
                    with ui.column().classes('gap-0'):
                        ui.label('Custom Arrhythmia Builder & Research Studio (v6.0.2)').classes(
                            'text-base font-black text-cyan-400 tracking-wide font-sans'
                        )
                        ui.label('Multi-Parametric Predicate Engine (DSI Ponemah & Lambeth Conventions II Standards)').classes(
                            'text-xs text-slate-400 font-mono'
                        )
                ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            with ui.column().classes('w-full flex-grow min-h-0 overflow-hidden p-0 no-wrap'):
                build_arrhythmia_studio_workspace(manager, app_state)
