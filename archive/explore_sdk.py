import adi
import os

file_path = "Sample/Sample 2.adicht"

print("="*80)
print("ADI SDK COMPREHENSIVE EXPLORATION")
print("="*80)

f = adi.read_file(file_path)

print("\n[FILE OBJECT]")
print(f"Type: {type(f)}")
print(f"Attributes: {[attr for attr in dir(f) if not attr.startswith('_')]}")

print("\n[FILE PROPERTIES]")
if hasattr(f, 'n_records'):
    print(f"  n_records: {f.n_records}")
if hasattr(f, 'n_channels'):
    print(f"  n_channels: {len(f.channels)}")
if hasattr(f, 'file_comment'):
    print(f"  file_comment: {f.file_comment}")

print("\n[CHANNELS]")
for i, channel in enumerate(f.channels):
    print(f"\n  Channel {i}:")
    print(f"    Type: {type(channel)}")
    print(f"    Attributes: {[attr for attr in dir(channel) if not attr.startswith('_')]}")
    
    # Basic info
    if hasattr(channel, 'name'):
        print(f"    name: {channel.name}")
    if hasattr(channel, 'units'):
        print(f"    units: {channel.units}")
    if hasattr(channel, 'n_samples'):
        print(f"    n_samples: {channel.n_samples}")
    if hasattr(channel, 'fs'):
        print(f"    fs (sampling rate): {channel.fs}")
    if hasattr(channel, 'dt'):
        print(f"    dt (sampling interval): {channel.dt}")
    
    # Additional properties
    if hasattr(channel, 'channel_id'):
        print(f"    channel_id: {channel.channel_id}")
    if hasattr(channel, 'comments'):
        print(f"    comments: {channel.comments}")
    
    # Try to get data info
    try:
        data = channel.get_data(1)
        print(f"    data shape: {data.shape}")
        print(f"    data dtype: {data.dtype}")
    except Exception as e:
        print(f"    data error: {e}")

print("\n[RECORDS]")
if hasattr(f, 'n_records'):
    print(f"Total records: {f.n_records}")
    for rec_id in range(1, min(f.n_records + 1, 4)):  # Show first 3 records
        print(f"\n  Record {rec_id}:")
        try:
            channel = f.channels[0]
            data = channel.get_data(rec_id)
            print(f"    Length: {len(data)}")
            print(f"    Range: [{data.min():.2f}, {data.max():.2f}]")
        except Exception as e:
            print(f"    Error: {e}")

print("\n[METHODS]")
print("File methods:", [m for m in dir(f) if callable(getattr(f, m)) and not m.startswith('_')])
if len(f.channels) > 0:
    print("Channel methods:", [m for m in dir(f.channels[0]) if callable(getattr(f.channels[0], m)) and not m.startswith('_')])

print("\n" + "="*80)
