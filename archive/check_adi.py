import sys
print(f"Python Version: {sys.version}")

try:
    import adi
    print("ADI Library: LOADED")
    
    file_path = "Sample/Sample.adicht"
    import os
    if os.path.exists(file_path):
        try:
            f = adi.read_file(file_path)
            print(f"File Read: SUCCESS")
            print(f"Channels: {len(f.channels)}")
        except Exception as e:
            print(f"File Read: FAILED ({e})")
    else:
        print("File Read: FILE NOT FOUND")

except ImportError:
    print("ADI Library: NOT FOUND (Will use Mock Data)")
except Exception as e:
    print(f"ADI Library: ERROR ({e})")
