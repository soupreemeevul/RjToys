from pathlib import Path

from django.db import migrations


def import_originals(apps, schema_editor):
    Figure = apps.get_model("gallery", "Figure")
    images = Path(__file__).resolve().parents[2] / "images"
    # Oldest first so the existing public order and image URLs are preserved.
    originals = [
        (
            "bluehead.jpg", "workbench", "Head painting",
            "Custom head painting and detailing.",
            "Blue-painted custom action figure head resting on a paint bottle among modeling tools and supplies.",
        ),
        (
            "workbench-01.jpg", "workbench", "Custom figure",
            "A custom figure on the RJ Toys workbench.",
            "White-and-blue custom action figure lying on a cutting mat during construction.",
        ),
        (
            "groupofapes.jpg", "completed", "Custom Ape Collection", "",
            "Collection of customized ape action figures featuring military outfits, painted details, and distinctive accessories.",
        ),
        (
            "joker.jpg", "completed", "Joker", "",
            "Green-skinned custom figure with white hair, a red shirt, olive trousers, and red shoes.",
        ),
        (
            "samurai-batman.jpg", "completed", "Samurai Batman", "",
            "Custom figure in dark samurai-style armor with a bright yellow belt.",
        ),
    ]
    for name, section, title, caption, alt in originals:
        Figure.objects.create(
            image_name=name, jpeg=(images / name).read_bytes(), width=710, height=1536,
            section=section, title=title, caption=caption, alt_text=alt, published=True,
        )


class Migration(migrations.Migration):
    dependencies = [("gallery", "0001_initial")]
    operations = [migrations.RunPython(import_originals)]
