"""people_masked.webp / people_dead.webp from people.webp (#330 tin-apocalypse).

These replace the pictures the game used to paint in code
(mask.ts / deadPicture.ts). Re-run whenever people.webp changes:

    python3 tools/people/skins.py [people.webp] [out-dir]

Defaults: styles/taiwan/realistic/characters/people/people.webp beside
the outputs people_masked.webp and people_dead.webp in the same folder.
The face tiles are 4 x 2; the fourth column is hair, eyes and cloth.
"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

PEOPLE = Path(__file__).resolve().parents[2] / "styles/taiwan/realistic/characters/people"


def masked(picture: Image.Image) -> Image.Image:
    """Surgical mask on every face, same place as the game's old mask.ts."""
    out = picture.copy()
    draw = ImageDraw.Draw(out)
    width, height = picture.width / 4, picture.height / 2
    for i in (0, 1, 2, 4, 5, 6):  # fourth column is not faces
        x, y = (i % 4 + 0.5) * width, (i // 4 + 0.56) * height
        draw.rectangle([x - 0.12 * width, y - 0.1 * height,
                        x + 0.12 * width, y + 0.1 * height], fill=(127, 180, 204, 255))
    return out


def dead(picture: Image.Image) -> Image.Image:
    """Dead skin, pale eyes and blood, same as the game's old deadPicture.ts."""
    width, height = picture.size
    overlay = Image.new("RGBA", picture.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle([0, 0, width * 0.75, height], fill=(96, 122, 92, 158))
    draw.rectangle([width * 0.75, height * 0.75, width * 0.875, height], fill=(96, 122, 92, 158))
    draw.rectangle([width * 0.75, height * 0.5, width * 0.875, height * 0.75],
                   fill=(214, 208, 190, 217))
    seed = 4

    def random() -> float:  # always the same blots
        nonlocal seed
        seed = seed * 16807 % 2147483647
        return seed / 2147483647

    for _ in range(260):
        x, y = random() * width, random() * height
        r = (0.003 + random() ** 3 * 0.016) * width
        draw.ellipse([x - r, y - r, x + r, y + r], fill=(96, 12, 8, 204))
    # only where there is a picture already: what is see-through stays so
    alpha = picture.split()[3].point(lambda a: 255 if a > 0 else 0)
    overlay.putalpha(Image.composite(overlay.split()[3],
                                     Image.new("L", picture.size, 0), alpha))
    return Image.alpha_composite(picture, overlay)


def main() -> None:
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else PEOPLE / "people.webp"
    out_dir = Path(sys.argv[2]) if len(sys.argv) > 2 else source.parent
    picture = Image.open(source).convert("RGBA")
    for name, make in (("people_masked.webp", masked), ("people_dead.webp", dead)):
        path = out_dir / name
        make(picture).save(path, quality=90)
        print(path, path.stat().st_size)


if __name__ == "__main__":
    main()
