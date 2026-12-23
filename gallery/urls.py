from django.contrib.auth.views import LogoutView
from django.urls import path
from django.views.generic import TemplateView

from . import views
from .models import Figure

completed = {"section": Figure.Section.COMPLETED}
urlpatterns = [
    path("", views.collection, completed, name="home"),
    path("index.html", views.collection, completed),
    path("workbench.html", views.collection, {"section": Figure.Section.WORKBENCH}, name="workbench"),
    path("contact.html", TemplateView.as_view(template_name="contact.html"), name="contact"),
    path("images/<str:name>", views.image, name="photo"),
    path("admin/login/", views.EditorLogin.as_view(), name="login"),
    path("admin/logout/", LogoutView.as_view(), name="logout"),
    path("admin/", views.dashboard, name="dashboard"),
    path("admin/new/", views.edit, name="new"),
    path("admin/<int:pk>/", views.edit, name="edit"),
    path("admin/<int:pk>/preview/", views.preview, name="preview"),
    path("admin/<int:pk>/status/", views.change_status, name="status"),
]
