"""
Explore Multi-Channel Capabilities
Test if Sample files have multiple channels
"""

import adi
import os

files_to_test = [
    "Sample/Sample.adicht",
    "Sample/Sample 2.adicht"
]

print("="*80)
print("MULTI-CHANNEL EXPLORATION")
print("="*80)

for file_path in files_to_test:
    if not os.path.exists(file_path):
        print(f"\n✗ File not found: {file_path}")
        continue
    
    print(f"\n{'='*80}")
    print(f"FILE: {file_path}")
    print(f"{'='*80}")
    
    try:
        f = adi.read_file(file_path)
        
        print(f"\nTotal Channels: {len(f.channels)}")
        
        if len(f.channels) == 0:
            print("  ✗ No channels found (empty file)")
            continue
        
        for i, channel in enumerate(f.channels):
            print(f"\n  Channel {i}:")
            print(f"    Name: {channel.name if hasattr(channel, 'name') else 'N/A'}")
            print(f"    Units: {channel.units if hasattr(channel, 'units') else 'N/A'}")
            
            # Sampling rate
            if hasattr(channel, 'fs'):
                fs = channel.fs
                if isinstance(fs, (list, tuple)):
                    fs = fs[0]
                print(f"    Sampling Rate: {fs} Hz")
            
            # Number of samples
            if hasattr(channel, 'n_samples'):
                n_samples = channel.n_samples
                if isinstance(n_samples, (list, tuple)):
                    n_samples = n_samples[0]
                print(f"    Samples: {n_samples}")
            
            # Try to get data
            try:
                data = channel.get_data(1)
                print(f"    Data Length: {len(data)}")
                print(f"    Data Range: [{data.min():.2f}, {data.max():.2f}]")
            except Exception as e:
                print(f"    ✗ Could not read data: {e}")
        
        # Check for multiple records
        if hasattr(f, 'n_records'):
            print(f"\n  Total Records: {f.n_records}")
        
    except Exception as e:
        print(f"  ✗ Error reading file: {e}")
        import traceback
        traceback.print_exc()

print("\n" + "="*80)
print("EXPLORATION COMPLETE")
print("="*80)
