from django.urls import path, include
from rest_framework.routers import DefaultRouter
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView
from .views import (
    MatrixViewSet,
    index_view,
    transpose_web_view,
    expert_analyze_api,
    expert_rules_api,
)

# автоматическая регистрация маршрутов crud для rest api
router = DefaultRouter()
router.register(r"matrices", MatrixViewSet, basename="matrix")

urlpatterns = [
    path("", index_view, name="index"),  # главная страница веб-интерфейса
    path("transpose/<int:pk>/", transpose_web_view, name="transpose_web"),  # кнопка транспонирования
    path("api/", include(router.urls)),  # все адреса rest api (включая /api/matrices/{id}/expert_analyze/)
    path("api/expert/analyze/", expert_analyze_api, name="expert_analyze"),  # анализ матрицы ЭС
    path("api/expert/rules/", expert_rules_api, name="expert_rules"),  # просмотр и пополнение rules.json
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),  # схема openapi
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),  # документация swagger
]
