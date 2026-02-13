import flet as ft
try:
    print(f"ft.colors: {ft.colors}")
except AttributeError:
    print("ft.colors: FAILED")

try:
    print(f"ft.Colors: {ft.Colors}")
    print(f"ft.Colors.RED: {ft.Colors.RED}")
except AttributeError:
    print("ft.Colors: FAILED")

try:
    import flet.colors
    print(f"flet.colors module: {flet.colors}")
except ImportError:
    print("import flet.colors: FAILED")
