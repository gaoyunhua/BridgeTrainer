from PIL import Image
import os

def split_suits(image_path, output_dir):
    # Order: [spade, heart, diamond, club] in 2x2 grid
    suit_names = ['spade', 'heart', 'diamond', 'club']
    img = Image.open(image_path)
    width, height = img.size
    suit_width = width // 2
    suit_height = height // 2

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    positions = [
        (0, 0),                # spade: top-left
        (suit_width, 0),       # heart: top-right
        (0, suit_height),      # diamond: bottom-left
        (suit_width, suit_height) # club: bottom-right
    ]

    for (x, y), name in zip(positions, suit_names):
        suit_img = img.crop((x, y, x + suit_width, y + suit_height))
        suit_img.save(os.path.join(output_dir, f"{name}.png"))

if __name__ == "__main__":
    split_suits(
        image_path=r"C:\Users\sam.gao\PyScript\Bridge\bridge-robot\src\static\img\cardsuit.png",
        output_dir="bridge-robot/src/static/img"
    )