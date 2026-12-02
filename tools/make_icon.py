from pathlib import Path

from PIL import Image, ImageDraw

ASSETS = Path(__file__).resolve().parent.parent / "assets"
SIZES = [(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)]


def draw_placeholder(path: Path) -> None:
    size = 512
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((16, 16, size - 16, size - 16), radius=110, fill=(30, 110, 230, 255))
    d.polygon(
        [(256, 400), (130, 250), (210, 250), (210, 110), (302, 110), (302, 250), (382, 250)],
        fill="white",
    )
    d.rectangle((130, 425, 382, 455), fill="white")
    img.save(path)


def main() -> None:
    ASSETS.mkdir(exist_ok=True)
    png = ASSETS / "icon.png"
    if not png.exists():
        draw_placeholder(png)
        print("icon.png créé (modèle provisoire) : remplace-le par le tien quand tu veux.")
    img = Image.open(png).convert("RGBA")
    img.save(ASSETS / "icon.ico", sizes=SIZES)
    print("icon.ico généré.")


if __name__ == "__main__":
    main()