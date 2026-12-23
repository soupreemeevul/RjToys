from io import BytesIO
from uuid import uuid4

from django import forms
from django.contrib.auth.forms import AuthenticationForm
from PIL import Image, ImageOps
from pillow_heif import register_heif_opener

from .models import Figure

register_heif_opener(decode_threads=2, thumbnails=False, depth_images=False, aux_images=False)


class EditorLoginForm(AuthenticationForm):
    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not user.is_staff:
            raise self.get_invalid_login_error()


class FigureForm(forms.ModelForm):
    photo = forms.FileField(widget=forms.FileInput(attrs={"accept": "image/*,.heic,.heif"}))

    class Meta:
        model = Figure
        fields = ["title", "section", "caption", "alt_text"]
        widgets = {
            "caption": forms.Textarea(attrs={"rows": 3}),
            "section": forms.RadioSelect(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["photo"].required = not self.instance.pk

    def clean_photo(self):
        upload = self.cleaned_data["photo"]
        if not upload:
            return None
        if upload.size > 25 * 1024 * 1024:
            raise forms.ValidationError("Choose a photo under 25 MB.")

        try:
            with Image.open(upload, formats=("JPEG", "HEIF", "PNG", "WEBP")) as image:
                if image.width * image.height > 50_000_000:
                    raise forms.ValidationError("Choose a photo up to 50 megapixels.")
                image.thumbnail((1800, 1800), Image.Resampling.LANCZOS)
                ImageOps.exif_transpose(image, in_place=True)
                # A fresh canvas discards camera metadata, including location.
                canvas = Image.new("RGB", image.size, "white")
                if image.has_transparency_data:
                    rgba = image.convert("RGBA")
                    canvas.paste(rgba, mask=rgba.getchannel("A"))
                else:
                    canvas.paste(image.convert("RGB"))
                output = BytesIO()
                canvas.save(output, "JPEG", quality=86, optimize=True)
        except (OSError, ValueError, SyntaxError, EOFError, Image.DecompressionBombError) as exc:
            raise forms.ValidationError(
                "We couldn't read this photo. Choose a HEIC, JPEG, PNG or WebP image."
            ) from exc

        self.instance.jpeg = output.getvalue()
        self.instance.width, self.instance.height = canvas.size
        if not self.instance.pk:
            self.instance.image_name = f"{uuid4().hex}.jpg"
        return upload
