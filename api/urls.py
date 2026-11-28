from django.urls import path

from . import views, viz_views

urlpatterns = [
    path("me/", views.MeView.as_view(), name="api_me"),
    path("solutions/", views.SolutionList.as_view(), name="api_solutions"),
    path("solutions/<int:pk>/", views.SolutionDetail.as_view(), name="api_solution_detail"),
    path("topics/", views.TopicList.as_view(), name="api_topics"),
    path("viz/templates/", viz_views.TemplateList.as_view(), name="api_viz_templates"),
    path("viz/render/", viz_views.Render.as_view(), name="api_viz_render"),
    path("viz/saved/", viz_views.SavedList.as_view(), name="api_viz_saved"),
    path("viz/saved/<int:pk>/", viz_views.SavedDetail.as_view(), name="api_viz_saved_detail"),
    path("viz/track/", viz_views.Track.as_view(), name="api_viz_track"),
    path("viz/session/", viz_views.Session.as_view(), name="api_viz_session"),
]
