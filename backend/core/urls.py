from django.urls import path

from .api_views import ApprovedSourceListView, AskQuestionView
from .views import health

urlpatterns = [
    path("health/", health, name="health"),
    path("sources/", ApprovedSourceListView.as_view(), name="approved-sources"),
    path("ask/", AskQuestionView.as_view(), name="ask-question"),
]
