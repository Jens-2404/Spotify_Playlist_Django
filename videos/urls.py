from django.urls import path
from . import views

app_name = 'videos'

urlpatterns = [
    path('', views.VideoListView.as_view(), name='video_list'),
    path('<int:pk>/', views.VideoDetailView.as_view(), name='video_detail'),
    path('<int:pk>/generate/', views.VideoGenerateView.as_view(), name='video_generate'),
    path('<int:pk>/upload/', views.VideoUploadView.as_view(), name='video_upload'),
    path('generation/<int:pk>/status/', views.VideoGenerationStatusView.as_view(), name='video_generation_status'),
    
    # API endpoints
    path('api/<int:pk>/status/', views.VideoStatusAPIView.as_view(), name='video_status_api'),
]