import sys
import os

print(f"Python Version: {sys.version}")

try:
    import adi
    print("✓ ADI Library loaded successfully")
    
    # Test both sample files
    files = [
        "Sample/Sample.adicht",
        "Sample/Sample 2.adicht"
    ]
    
    for file_path in files:
        print(f"\n{'='*60}")
        print(f"Testing: {file_path}")
        print('='*60)
        
        if not os.path.exists(file_path):
            print(f"✗ File not found: {file_path}")
            continue
            
        try:
            f = adi.read_file(file_path)
            print(f"✓ File opened successfully")
            print(f"  Number of channels: {len(f.channels)}")
            
            for i, channel in enumerate(f.channels):
                print(f"\n  Channel {i}:")
                print(f"    Name: {channel.name if hasattr(channel, 'name') else 'N/A'}")
                print(f"    Units: {channel.units if hasattr(channel, 'units') else 'N/A'}")
                
                # Try to get sampling info
                if hasattr(channel, 'fs'):
                    print(f"    Sampling Rate (fs): {channel.fs} Hz")
                elif hasattr(channel, 'dt'):
                    print(f"    Sampling Interval (dt): {channel.dt} s")
                    print(f"    Calculated fs: {1.0/channel.dt} Hz")
                
                # Try to get data
                try:
                    data = channel.get_data(1)  # Get first record
                    print(f"    Data points: {len(data)}")
                    print(f"    Data range: [{data.min():.4f}, {data.max():.4f}]")
                    print(f"    Data type: {type(data)}")
                except Exception as e:
                    print(f"    ✗ Failed to get data: {e}")
                    
        except Exception as e:
            print(f"✗ Failed to read file: {e}")
            import traceback
            traceback.print_exc()

except ImportError:
    print("✗ ADI Library not found")
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
