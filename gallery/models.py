from django.db import models
from django.urls import reverse


class Figure(models.Model):
    class Section(models.TextChoices):
        WORKBENCH = "workbench", "On the workbench"
        COMPLETED = "completed", "Completed customs"

    title = models.CharField(max_length=100)
    caption = models.TextField(blank=True, max_length=1200)
    alt_text = models.CharField(blank=True, max_length=250)
    section = models.CharField(max_length=12, choices=Section, default=Section.WORKBENCH)
    published = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)
    image_name = models.CharField(max_length=80, unique=True, editable=False)
    jpeg = models.BinaryField()
    width = models.PositiveIntegerField(editable=False)
    height = models.PositiveIntegerField(editable=False)

    class Meta:
        ordering = ["-updated_at", "-pk"]

    def __str__(self):
        return self.title

    @property
    def photo_url(self):
        path = reverse("photo", args=[self.image_name])
        return f"{path}?v={self.updated_at:%Y%m%d%H%M%S%f}"
