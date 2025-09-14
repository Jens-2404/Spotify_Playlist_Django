from django.shortcuts import render, get_object_or_404, redirect
from django.views.generic import ListView, DetailView, TemplateView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import JsonResponse
from django.contrib import messages

from .models import Video, VideoGeneration, VideoTemplate
from playlists.models import Playlist
from core.models import ActivityLog


class VideoListView(LoginRequiredMixin, ListView):
    model = Video
    template_name = 'videos/video_list.html'
    context_object_name = 'videos'
    paginate_by = 20
    
    def get_queryset(self):
        return Video.objects.filter(creator=self.request.user).order_by('-created_at')


class VideoDetailView(LoginRequiredMixin, DetailView):
    model = Video
    template_name = 'videos/video_detail.html'
    context_object_name = 'video'
    
    def get_queryset(self):
        return Video.objects.filter(creator=self.request.user)
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        video = self.object
        
        # Check if generation is in progress
        try:
            context['generation'] = video.generation
        except VideoGeneration.DoesNotExist:
            context['generation'] = None
        
        return context


class VideoGenerateView(LoginRequiredMixin, TemplateView):
    def post(self, request, pk):
        video = get_object_or_404(Video, pk=pk, creator=request.user)
        
        if video.status == 'generating':
            messages.warning(request, 'Video generation is already in progress.')
            return redirect('videos:video_detail', pk=pk)
        
        # Create or update generation record
        generation, created = VideoGeneration.objects.get_or_create(
            video=video,
            defaults={
                'started_by': request.user,
                'status': 'pending'
            }
        )
        
        if not created:
            generation.status = 'pending'
            generation.progress = 0
            generation.current_step = ''
            generation.error_message = ''
            generation.save()
        
        # Update video status
        video.status = 'generating'
        video.save()
        
        # TODO: Trigger background task for video generation
        # from .tasks import generate_video_task
        # generate_video_task.delay(video.id)
        
        # Log activity
        ActivityLog.objects.create(
            user=request.user,
            action='video_generated',
            description=f'Started generating video for playlist: {video.playlist.name}',
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        messages.success(request, f'Video generation started for "{video.playlist.name}"!')
        return redirect('videos:video_detail', pk=pk)


class VideoUploadView(LoginRequiredMixin, TemplateView):
    def post(self, request, pk):
        video = get_object_or_404(Video, pk=pk, creator=request.user)
        
        if video.status != 'ready':
            messages.error(request, 'Video must be ready before uploading.')
            return redirect('videos:video_detail', pk=pk)
        
        # TODO: Implement YouTube upload
        # from .services import YouTubeService
        # youtube_service = YouTubeService()
        # result = youtube_service.upload_video(video)
        
        video.status = 'uploaded'
        video.save()
        
        # Log activity
        ActivityLog.objects.create(
            user=request.user,
            action='video_uploaded',
            description=f'Uploaded video to YouTube: {video.title}',
            ip_address=request.META.get('REMOTE_ADDR')
        )
        
        messages.success(request, f'Video "{video.title}" uploaded to YouTube!')
        return redirect('videos:video_detail', pk=pk)


class VideoGenerationStatusView(LoginRequiredMixin, DetailView):
    model = VideoGeneration
    template_name = 'videos/generation_status.html'
    context_object_name = 'generation'
    
    def get_queryset(self):
        return VideoGeneration.objects.filter(started_by=self.request.user)


class VideoStatusAPIView(LoginRequiredMixin, TemplateView):
    def get(self, request, pk):
        video = get_object_or_404(Video, pk=pk, creator=request.user)
        
        data = {
            'id': video.id,
            'status': video.status,
            'title': video.title,
            'duration_seconds': video.duration_seconds,
            'youtube_url': video.youtube_url,
            'created_at': video.created_at.isoformat(),
        }
        
        # Include generation info if exists
        try:
            generation = video.generation
            data['generation'] = {
                'status': generation.status,
                'progress': generation.progress,
                'current_step': generation.current_step,
                'error_message': generation.error_message,
                'started_at': generation.started_at.isoformat(),
                'completed_at': generation.completed_at.isoformat() if generation.completed_at else None,
            }
        except VideoGeneration.DoesNotExist:
            data['generation'] = None
        
        return JsonResponse(data)
