"""
Comprehensive 25 Rat Arrhythmia Matrix Inspector Modal
"""

from typing import List, Dict, Any
from nicegui import ui
from modules.ui.theme import THEME


class DetailedAnalysisDialog(ui.dialog):
    """
    Comprehensive 25 Arrhythmia Matrix modal.
    Visualizes Arrhythmia Burden Suite, Curtis & Walker Lambeth Conventions II (0-6),
    and K >= 3 statistical noise gating decisions.
    """
    def __init__(self):
        super().__init__()
        self._all_rows: List[Dict[str, Any]] = []

        with self, ui.card().classes(
            f"w-[1280px] max-w-[96vw] h-[820px] max-h-[94vh] bg-[{THEME['card']}] "
            f"text-white border border-[{THEME['border']}] p-4 flex flex-col no-wrap gap-3 rounded-xl shadow-2xl overflow-hidden"
        ):
            # Header Toolbar
            with ui.row().classes('w-full justify-between items-center shrink-0'):
                with ui.row().classes('items-center gap-2.5'):
                    ui.icon('analytics', color='cyan', size='md')
                    with ui.column().classes('gap-0'):
                        ui.label('Comprehensive Rat Arrhythmia Matrix (25 Pathologies)').classes(
                            'text-xl font-bold text-cyan-400 font-sans'
                        )
                        ui.label('Arrhythmia Burden Suite, Lambeth Conventions II (Curtis & Walker), and K>=3 Noise Gate').classes(
                            'text-xs text-slate-400 font-mono'
                        )
                
                with ui.row().classes('items-center gap-3'):
                    self._score_badge = ui.badge('Lambeth Score: --', color='green').classes('text-xs px-2.5 py-1 font-bold font-mono')
                    self._count_badge = ui.badge('25 items', color='blue-grey-8').classes('text-xs px-2 py-1 font-mono')
                    self._search_input = ui.input(placeholder='Search arrhythmia, category, status...').props(
                        'dense dark outlined clearable debounce="100"'
                    ).classes('w-[260px] text-xs font-sans')
                    ui.button(icon='close', on_click=self.close).props('flat round dense color=white')

            ui.separator().classes('bg-slate-700 shrink-0')

            columns = [
                {'name': 'Arrhythmia',  'label': 'Arrhythmia Name',        'field': 'Arrhythmia',  'sortable': True,  'align': 'left',   'style': 'min-width:180px; font-weight:bold;'},
                {'name': 'Category',    'label': 'Category',               'field': 'Category',    'sortable': True,  'align': 'left',   'style': 'min-width:90px;'},
                {'name': 'Status',      'label': 'Status',                 'field': 'Status',      'sortable': True,  'align': 'center', 'style': 'min-width:110px;'},
                {'name': 'Count',       'label': 'Events',                 'field': 'Count',       'sortable': True,  'align': 'center', 'style': 'min-width:65px; font-weight:bold;'},
                {'name': 'Rate',        'label': 'Rate (/min)',            'field': 'Rate',        'sortable': True,  'align': 'center', 'style': 'min-width:75px;'},
                {'name': 'Burden',      'label': 'Burden (%)',             'field': 'Burden',      'sortable': True,  'align': 'center', 'style': 'min-width:75px; font-weight:bold;'},
                {'name': 'Criteria',    'label': 'Criteria (Rat Ref)',     'field': 'Criteria',    'sortable': False, 'align': 'left',   'style': 'min-width:130px;'},
                {'name': 'Analysis',    'label': 'Clinical Gate Decision', 'field': 'Analysis',    'sortable': False, 'align': 'left',   'style': 'min-width:180px;'},
                {'name': 'Description', 'label': 'Medical Description',    'field': 'Description', 'sortable': False, 'align': 'left',   'style': 'min-width:240px; font-size:11px;'},
            ]

            self._table = ui.table(
                columns=columns,
                rows=[],
                row_key='Arrhythmia',
                pagination={'rowsPerPage': 25}
            ).classes('w-full flex-grow min-h-0 overflow-y-auto').props(
                'dark flat dense bordered separator=cell wrap-cells'
            )

            self._table.add_slot('body-cell-Status', """
                <q-td :props="props">
                    <q-badge :color="props.row.status_color || 'green'" :label="props.value" />
                </q-td>
            """)
            
            self._table.add_slot('body-cell-Category', """
                <q-td :props="props">
                    <q-badge color="blue-grey-9" text-color="cyan-2" :label="props.value" />
                </q-td>
            """)

            self._table.add_slot('body-cell-Burden', """
                <q-td :props="props">
                    <span :class="props.row.burden_val >= 10.0 ? 'text-red font-bold' : props.row.burden_val > 0 ? 'text-cyan font-bold' : 'text-gray-400'">{{ props.value }}</span>
                </q-td>
            """)

            def filter_rows(e):
                query = (e.value or '').strip().lower()
                if not query:
                    self._table.rows = list(self._all_rows)
                    self._count_badge.set_text(f'{len(self._all_rows)} items')
                else:
                    filtered = [
                        r for r in self._all_rows
                        if query in r['Arrhythmia'].lower()
                        or query in r['Category'].lower()
                        or query in r['Status'].lower()
                        or query in r['Criteria'].lower()
                        or query in r['Analysis'].lower()
                        or query in r['Description'].lower()
                    ]
                    self._table.rows = filtered
                    self._count_badge.set_text(f'{len(filtered)} / {len(self._all_rows)}')
                self._table.update()

            self._search_input.on_value_change(filter_rows)

    def show(self, r_analysis, arrhythmia_results, detector):
        """Populate table and open modal."""
        if not r_analysis or not arrhythmia_results or not detector:
            ui.notify('No analysis data available yet', color='warning')
            return

        score = getattr(arrhythmia_results, 'curtis_walker_score', 0)
        score_color = 'green' if score == 0 else 'orange' if score <= 2 else 'red'
        self._score_badge.set_text(f"Lambeth Score: {score}/6 ({arrhythmia_results.curtis_walker_desc})")
        self._score_badge.props(f'color={score_color}')

        entries = detector.get_detailed_table(r_analysis, arrhythmia_results)
        self._all_rows = []
        for entry in entries:
            st_color = 'red' if entry.status == 'DETECTED' else 'orange-9' if 'Suspected' in entry.status else 'green'
            self._all_rows.append({
                'Arrhythmia':  entry.name,
                'Category':    entry.category,
                'Status':      entry.status,
                'status_color': st_color,
                'Count':       entry.event_count,
                'Rate':        f"{entry.frequency_per_min:.1f}" if entry.frequency_per_min > 0 else "-",
                'Burden':      f"{entry.burden_pct:.1f}%",
                'burden_val':  entry.burden_pct,
                'Criteria':    entry.criteria,
                'Analysis':    entry.reasoning,
                'Description': entry.medical_description,
            })

        self._table.rows = list(self._all_rows)
        self._count_badge.set_text(f'{len(self._all_rows)} items')
        self._search_input.value = ''
        self._table.update()
        self.open()
