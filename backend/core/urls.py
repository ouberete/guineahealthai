from django.urls import path
from .views import health
from .api_views import ApprovedSourceListView

urlpatterns = [
    path("health/", health, name="health"),
    path("sources/", ApprovedSourceListView.as_view(), name="approved-sources"),
]
