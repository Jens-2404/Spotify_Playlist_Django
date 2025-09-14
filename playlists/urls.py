from django.urls import path
from . import views

app_name = 'playlists'

urlpatterns = [
    path('', views.PlaylistListView.as_view(), name='playlist_list'),
    path('create/', views.PlaylistCreateView.as_view(), name='playlist_create'),
    path('<int:pk>/', views.PlaylistDetailView.as_view(), name='playlist_detail'),
    path('<int:pk>/edit/', views.PlaylistUpdateView.as_view(), name='playlist_edit'),
    path('<int:pk>/delete/', views.PlaylistDeleteView.as_view(), name='playlist_delete'),
    path('<int:pk>/generate/', views.PlaylistGenerateView.as_view(), name='playlist_generate'),
    path('<int:pk>/publish/', views.PlaylistPublishView.as_view(), name='playlist_publish'),
    path('generation/<int:pk>/status/', views.GenerationStatusView.as_view(), name='generation_status'),
    
    # API endpoints
    path('api/<int:pk>/tracks/', views.PlaylistTracksAPIView.as_view(), name='playlist_tracks_api'),
    path('api/search/', views.TrackSearchAPIView.as_view(), name='track_search_api'),
]