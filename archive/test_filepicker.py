import flet as ft

def main(page: ft.Page):
    page.title = "FilePicker Test"
    
    def on_file_pick(e):
        print(f"File picked: {e.files if e.files else 'None'}")
    
    file_picker = ft.FilePicker(on_result=on_file_pick)
    page.overlay.append(file_picker)
    
    page.add(
        ft.ElevatedButton("Open File", on_click=lambda _: file_picker.pick_files())
    )

ft.app(target=main)
