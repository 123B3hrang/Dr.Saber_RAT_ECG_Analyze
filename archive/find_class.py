import flet
import pkgutil
import importlib

print("Searching for LineChart in flet package...")

# Helper to recursively search
def search_module(module_name):
    try:
        module = importlib.import_module(module_name)
    except Exception as e:
        return

    if hasattr(module, 'LineChart'):
        print(f"FOUND LineChart in: {module_name}")
    
    if hasattr(module, '__path__'):
        for _, subname, _ in pkgutil.iter_modules(module.__path__):
            full_name = f"{module_name}.{subname}"
            search_module(full_name)

search_module('flet')
print("Search complete.")
