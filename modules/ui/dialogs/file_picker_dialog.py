"""
File System Navigation and .adicht File Picker Modal
"""

import os
from nicegui import ui
from modules.ui.theme import THEME


class FilePickerDialog(ui.dialog):
    """Clean, high-contrast modal for selecting .adicht files."""
    def __init__(self, default_dir="Sample", on_select_callback=None):
        super().__init__()
        self.current_dir = os.path.abspath(default_dir if os.path.exists(default_dir) else ".")
        self.callback = on_select_callback

        with self, ui.card().classes(
            f"w-[680px] max-w-[92vw] h-[520px] bg-[{THEME['card']}] text-white "
            f"border border-[{THEME['border']}] p-4 flex flex-col no-wrap gap-2 rounded-xl shadow-2xl overflow-hidden"
        ):
            with ui.row().classes('w-full justify-between items-center border-b border-slate-700/60 pb-2 shrink-0'):
                with ui.row().classes('items-center gap-2'):
                    ui.icon('folder_open', color='cyan', size='sm')
                    ui.label('SELECT LABCHART (.adicht) FILE').classes('text-sm font-bold text-cyan-400 font-mono tracking-wide')
                ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            with ui.row().classes('w-full items-center gap-2 bg-slate-900/60 px-2 py-1 rounded border border-slate-700/40 shrink-0'):
                ui.icon('place', size='xs', color='slate-400')
                self.path_lbl = ui.label(self.current_dir).classes('text-xs text-slate-300 font-mono truncate flex-grow')
                ui.button(icon='arrow_upward', on_click=self._go_up).props('dense flat size=xs color=cyan')

            self.list_col = ui.column().classes('w-full flex-grow min-h-0 gap-1 overflow-y-auto py-1 pr-1 border border-slate-700/30 rounded bg-slate-900/40 no-wrap')
            self._refresh_list()

    def _refresh_list(self):
        self.list_col.clear()
        self.path_lbl.set_text(self.current_dir)
        try:
            items = sorted(os.listdir(self.current_dir), key=lambda x: (not os.path.isdir(os.path.join(self.current_dir, x)), x.lower()))
        except Exception as e:
            with self.list_col:
                ui.label(f"Error accessing directory: {e}").classes('text-red-400 text-xs p-2')
            return

        with self.list_col:
            for item in items:
                full = os.path.join(self.current_dir, item)
                is_dir = os.path.isdir(full)
                is_adicht = item.lower().endswith('.adicht')

                if is_dir:
                    with ui.row().classes('w-full items-center gap-2 px-2.5 py-1 hover:bg-slate-800 rounded cursor-pointer').on(
                        'click', lambda p=full: self._change_dir(p)
                    ):
                        ui.icon('folder', color='yellow-500', size='xs')
                        ui.label(item).classes('text-xs text-white')
                elif is_adicht:
                    with ui.row().classes('w-full items-center justify-between px-2.5 py-1 hover:bg-slate-800/80 rounded border border-cyan-500/20 my-0.5'):
                        with ui.row().classes('items-center gap-2'):
                            ui.icon('show_chart', color='cyan-400', size='xs')
                            ui.label(item).classes('text-xs text-cyan-200 font-medium')
                        ui.button('Load', on_click=lambda p=full: self._select_file(p)).props('dense size=xs color=cyan')

    def _change_dir(self, new_dir):
        self.current_dir = new_dir
        self._refresh_list()

    def _go_up(self):
        parent = os.path.dirname(self.current_dir)
        if parent and parent != self.current_dir:
            self.current_dir = parent
            self._refresh_list()

    def _select_file(self, file_path):
        self.close()
        if self.callback:
            self.callback(file_path)
