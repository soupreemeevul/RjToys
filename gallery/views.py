from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.views import LoginView
from django.core.cache import cache
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST, require_safe

from .forms import EditorLoginForm, FigureForm
from .models import Figure


def is_editor(user):
    return user.is_active and user.is_staff


def editor_only(view):
    return never_cache(user_passes_test(is_editor)(view))


@require_safe
def collection(request, section):
    figures = Figure.objects.filter(published=True, section=section).defer("jpeg")
    return render(request, "collection.html", {"section": section, "figures": figures})


@require_safe
@never_cache
def image(request, name):
    figures = Figure.objects.only("jpeg")
    if not is_editor(request.user):
        figures = figures.filter(published=True)
    figure = get_object_or_404(figures, image_name=name)
    return HttpResponse(figure.jpeg, content_type="image/jpeg")


class EditorLogin(LoginView):
    template_name = "editor/login.html"
    authentication_form = EditorLoginForm

    def post(self, request, *args, **kwargs):
        # The public origin is reachable only through the Cloudflare tunnel.
        address = request.META.get("REMOTE_ADDR")
        if settings.PUBLIC_HOST:
            address = request.headers.get("CF-Connecting-IP", address)
        key = f"login-failures:{address}"
        failures = cache.get(key, 0)
        if failures >= 5:
            return self.render_to_response(self.get_context_data(
                form=self.authentication_form(), limited=True
            ), status=429)
        response = super().post(request, *args, **kwargs)
        if response.status_code == 200:
            cache.set(key, failures + 1, 300)
        else:
            cache.delete(key)
        return response


@editor_only
@require_safe
def dashboard(request):
    figures = Figure.objects.defer("jpeg")
    return render(request, "editor/dashboard.html", {
        "drafts": figures.filter(published=False),
        "published": figures.filter(published=True),
    })


@editor_only
def edit(request, pk=None):
    figure = get_object_or_404(Figure.objects.defer("jpeg"), pk=pk) if pk else Figure()
    if request.method == "POST":
        form = FigureForm(request.POST, request.FILES, instance=figure)
        if form.is_valid():
            figure = form.save()
            if not figure.published:
                return redirect("preview", pk=figure.pk)
            messages.success(request, "Your changes are live.")
            return redirect("dashboard")
    else:
        form = FigureForm(instance=figure)
    return render(request, "editor/edit.html", {"form": form, "figure": figure})


@editor_only
@require_safe
def preview(request, pk):
    figure = get_object_or_404(Figure.objects.defer("jpeg"), pk=pk)
    return render(request, "editor/preview.html", {"figure": figure})


@editor_only
@require_POST
def change_status(request, pk):
    figure = get_object_or_404(Figure.objects.defer("jpeg"), pk=pk)
    action = request.POST.get("action")
    if action == "publish" and not figure.published:
        figure.published = True
        notice = f"Published to {figure.get_section_display()}."
    elif action == "unpublish" and figure.published:
        figure.published = False
        notice = "Hidden from visitors. You can publish it again from drafts."
    elif action == "complete" and figure.published:
        figure.section = Figure.Section.COMPLETED
        notice = "Moved to Completed customs."
    else:
        raise Http404
    figure.save(update_fields=["published", "section", "updated_at"])
    messages.success(request, notice)
    return redirect("dashboard")
