from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from boutique.views_auth import login_view, logout_view

urlpatterns = [
    path('admin/', admin.site.urls),
    path('login/', login_view, name='login'),
    path('logout/', logout_view, name='logout'),
    path('', include('boutique.urls')),
] + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
