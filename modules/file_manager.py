import flet as ft

def create_file_picker(on_result):
    """
    Creates a FilePicker instance with the given callback.
    Does NOT add to page overlay (caller must add to page layout for compatibility).
    """
    file_picker = ft.FilePicker()
    file_picker.on_result = on_result
    return file_picker

import asyncio

async def open_file_dialog(file_picker: ft.FilePicker):
    """
    Opens the file picker dialog.
    Handles async/sync variations smartly.
    """
    print("DEBUG: Opening File Picker...")
    try:
        if hasattr(file_picker, 'pick_files_async'):
            await file_picker.pick_files_async(allow_multiple=False, allowed_extensions=["adicht"])
        else:
            res = file_picker.pick_files(allow_multiple=False, allowed_extensions=["adicht"])
            if asyncio.iscoroutine(res):
                await res
    except Exception as ex:
        print(f"Error launching file picker: {ex}")
