from io import BytesIO

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from PIL import Image

from .models import Figure


def photo_upload(format="JPEG", **options):
    stream = BytesIO()
    Image.new("RGB", (2400, 1200), "#443377").save(stream, format, **options)
    return SimpleUploadedFile("photo.heic" if format == "HEIF" else "photo.jpg", stream.getvalue())


class GalleryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.editor = get_user_model().objects.create_user("maker", is_staff=True)
        cls.details = {"title": "New figure", "section": "workbench", "caption": "First coat"}

    def setUp(self):
        self.client.force_login(self.editor)
        self.visitor = Client()

    def test_original_links_and_photos_survive_the_move(self):
        for url, count in (("/", 3), ("/index.html", 3), ("/workbench.html", 2)):
            response = self.visitor.get(url)
            self.assertContains(response, "<img", count=count)
            for figure in response.context["figures"]:
                image = self.visitor.get(f"/images/{figure.image_name}")
                self.assertEqual(image.status_code, 200)
                with Image.open(BytesIO(image.content)) as photo:
                    self.assertEqual(photo.size, (figure.width, figure.height))
        self.assertContains(self.visitor.get("/contact.html"), "mailto:")

    def test_only_staff_can_manage_photos(self):
        original = Figure.objects.first()
        url = reverse("status", args=[original.pk])
        for user in (None, get_user_model().objects.create_user("visitor")):
            if user:
                self.visitor.force_login(user)
            self.assertEqual(self.visitor.get("/admin/").status_code, 302)
            self.assertEqual(self.visitor.post(url, {"action": "unpublish"}).status_code, 302)
            self.assertEqual(self.visitor.post("/admin/new/", self.details).status_code, 302)
        self.assertEqual(self.client.get(url).status_code, 405)
        browser = Client(enforce_csrf_checks=True)
        browser.force_login(self.editor)
        self.assertEqual(browser.post(url, {"action": "unpublish"}).status_code, 403)
        original.refresh_from_db()
        self.assertTrue(original.published)

    def test_heic_preview_publish_complete_and_unpublish(self):
        response = self.client.post("/admin/new/", {
            **self.details, "photo": photo_upload("HEIF"), "published": "on",
        })
        figure = Figure.objects.get(title="New figure")
        image_url = reverse("photo", args=[figure.image_name])
        status_url = reverse("status", args=[figure.pk])
        self.assertRedirects(response, reverse("preview", args=[figure.pk]))
        self.assertNotContains(self.visitor.get("/workbench.html"), figure.title)
        self.assertEqual(self.visitor.get(image_url).status_code, 404)
        preview = self.client.get(image_url)
        self.assertIn("no-store", preview["Cache-Control"])
        with Image.open(BytesIO(preview.content)) as photo:
            self.assertEqual(photo.format, "JPEG")
            self.assertEqual(photo.size, (1800, 900))

        self.client.post(status_url, {"action": "publish"})
        self.assertContains(self.visitor.get("/workbench.html"), figure.caption)
        self.assertEqual(self.visitor.get(image_url).content, preview.content)
        self.client.post(status_url, {"action": "complete"})
        self.assertContains(self.visitor.get("/"), figure.title)
        self.assertNotContains(self.visitor.get("/workbench.html"), figure.title)
        self.client.post(status_url, {"action": "unpublish"})
        self.assertNotContains(self.visitor.get("/"), figure.title)
        self.assertEqual(self.visitor.get(image_url).status_code, 404)
        self.assertEqual(self.client.get(image_url).content, preview.content)

    def test_phone_rotation_and_location_removal(self):
        exif = Image.Exif()
        exif[274] = 6  # Portrait sensor rotation
        exif[34853] = {1: "N", 2: (1, 2, 3)}  # Synthetic GPS metadata
        self.client.post("/admin/new/", {**self.details, "photo": photo_upload(exif=exif)})
        figure = Figure.objects.get(title="New figure")
        with Image.open(BytesIO(figure.jpeg)) as jpeg:
            self.assertEqual(jpeg.size, (900, 1800))
            self.assertFalse(jpeg.getexif())

    def test_caption_edits_keep_the_image_and_render_plain_text(self):
        figure = Figure.objects.first()
        image = figure.jpeg
        response = self.client.post(reverse("edit", args=[figure.pk]), {
            **self.details, "caption": "One & two\n<paint>",
        })
        self.assertRedirects(response, "/admin/")
        figure.refresh_from_db()
        self.assertEqual(figure.jpeg, image)
        self.assertContains(self.visitor.get("/workbench.html"), "One &amp; two<br>&lt;paint&gt;")

    def test_bad_replacement_keeps_the_published_entry_intact(self):
        original = Figure.objects.first()
        before = original.title, original.jpeg
        response = self.client.post(reverse("edit", args=[original.pk]), {
            **self.details, "photo": SimpleUploadedFile("bad.jpg", b"not a photo", "image/jpeg"),
        })
        self.assertContains(response, "Choose a HEIC")
        original.refresh_from_db()
        self.assertEqual((original.title, original.jpeg), before)

    def test_replacing_an_original_bypasses_the_old_cached_url(self):
        figure = Figure.objects.first()
        original_url = figure.photo_url
        self.assertContains(self.visitor.get("/"), original_url)
        self.client.post(reverse("edit", args=[figure.pk]), {
            **self.details, "section": "completed", "photo": photo_upload(),
        })
        figure.refresh_from_db()
        self.assertNotEqual(original_url, figure.photo_url)
        page = self.visitor.get("/")
        self.assertContains(page, figure.photo_url)
        self.assertContains(page, "/styles.css?v=")
        self.assertEqual(self.visitor.get(figure.photo_url).content, figure.jpeg)
