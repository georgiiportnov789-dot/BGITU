"""URL публичной части: реестр страниц + поиск."""
from django.urls import path

from .pages import PAGES
from .suggest import suggest
from .views import PageView, SearchView

app_name = 'site'

urlpatterns = [
    path('search/', SearchView.as_view(), name='search'),
    path('api/search/suggest/', suggest, name='search_suggest'),
]

urlpatterns += [
    path(page.slug + '/', PageView.as_view(), {'name': page.name}, name=page.name)
    if page.slug else path('', PageView.as_view(), {'name': page.name}, name=page.name)
    for page in PAGES
]

# Подразделы «Сведения об образовательной организации» робот Рособрнадзора
# запрашивает по адресам без хвостового слэша (/sveden/common). Отдаём их
# вторым маршрутом, чтобы проверка получала 200, а не редирект 301.
# Без name= — чтобы {% url %} продолжал давать канонический адрес со слэшем.
urlpatterns += [
    path(page.slug, PageView.as_view(), {'name': page.name})
    for page in PAGES
    if page.slug.startswith('sveden/')
]
