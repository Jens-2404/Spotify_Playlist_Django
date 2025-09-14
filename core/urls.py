from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('', views.HomeView.as_view(), name='home'),
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('profile/', views.ProfileView.as_view(), name='profile'),
    path('auth/spotify/', views.SpotifyAuthView.as_view(), name='spotify_auth'),
    path('auth/spotify/callback/', views.SpotifyCallbackView.as_view(), name='spotify_callback'),
    path('api/stats/', views.StatsAPIView.as_view(), name='stats_api'),
]