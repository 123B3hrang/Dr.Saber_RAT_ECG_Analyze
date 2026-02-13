from PIL import Image, ImageDraw, ImageFont
import math

def create_icon():
    size = (256, 256)
    bg_color = (25, 28, 36) # Dark #191C24
    primary = (0, 240, 255) # Cyan #00F0FF
    accent = (255, 0, 85)   # Red #FF0055

    img = Image.new('RGBA', size, (0,0,0,0))
    draw = ImageDraw.Draw(img)

    # Circle BG
    margin = 10
    draw.ellipse([margin, margin, size[0]-margin, size[1]-margin], fill=bg_color, outline=primary, width=10)

    # ECG Line
    points = []
    width = size[0]
    mid_y = size[1] // 2
    
    # Simple P-QRS-T shape
    # Baseline
    points.append((20, mid_y))
    points.append((60, mid_y)) 
    # P wave
    points.append((70, mid_y - 20))
    points.append((90, mid_y))
    # Q
    points.append((100, mid_y + 20))
    # R
    points.append((120, mid_y - 80))
    # S
    points.append((140, mid_y + 40))
    # ST
    points.append((150, mid_y))
    # T wave
    points.append((180, mid_y - 30))
    points.append((210, mid_y))
    # End
    points.append((240, mid_y))

    # Draw Line
    draw.line(points, fill=accent, width=12, joint='curve')

    # Save
    img.save("saber_icon.png")
    img.save("saber_icon.ico", format='ICO', sizes=[(256, 256)])
    print("Icons created: saber_icon.png, saber_icon.ico")

if __name__ == "__main__":
    create_icon()
