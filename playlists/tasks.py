from celery import shared_task
from django.utils import timezone
from django.contrib.auth.models import User
import logging

from .models import Playlist, PlaylistGeneration
from .services import PlaylistGeneratorService, SpotifyService
from core.models import ActivityLog

logger = logging.getLogger(__name__)


@shared_task(bind=True)
def generate_playlist_task(self, playlist_id):
    """Background task to generate playlist tracks"""
    try:
        playlist = Playlist.objects.get(id=playlist_id)
        generation = PlaylistGeneration.objects.get(playlist=playlist)
        
        # Update status
        generation.status = 'running'
        generation.progress = 10
        generation.log_messages = generation.log_messages or []
        generation.log_messages.append({
            'timestamp': timezone.now().isoformat(),
            'message': 'Starting playlist generation...'
        })
        generation.save()
        
        # Initialize generator service
        generator = PlaylistGeneratorService(user=generation.started_by)
        
        # Update progress
        generation.progress = 30
        generation.log_messages.append({
            'timestamp': timezone.now().isoformat(),
            'message': 'Searching for tracks on Spotify...'
        })
        generation.save()
        
        # Generate tracks
        selected_tracks = generator.generate_playlist(playlist)
        
        # Update progress
        generation.progress = 80
        generation.log_messages.append({
            'timestamp': timezone.now().isoformat(),
            'message': f'Found {len(selected_tracks)} tracks. Adding to playlist...'
        })
        generation.save()
        
        # Update playlist status
        playlist.status = 'ready'
        playlist.save()
        
        # Complete generation
        generation.status = 'completed'
        generation.progress = 100
        generation.completed_at = timezone.now()
        generation.log_messages.append({
            'timestamp': timezone.now().isoformat(),
            'message': f'Playlist generation completed! Added {len(selected_tracks)} tracks.'
        })
        generation.save()
        
        # Log activity
        ActivityLog.objects.create(
            user=generation.started_by,
            action='playlist_generated',
            description=f'Successfully generated playlist: {playlist.name} with {len(selected_tracks)} tracks',
            metadata={
                'playlist_id': playlist.id,
                'track_count': len(selected_tracks),
                'task_id': str(self.request.id)
            }
        )
        
        return {
            'success': True,
            'playlist_id': playlist_id,
            'track_count': len(selected_tracks)
        }
        
    except Playlist.DoesNotExist:
        logger.error(f"Playlist {playlist_id} not found")
        return {'success': False, 'error': 'Playlist not found'}
    
    except PlaylistGeneration.DoesNotExist:
        logger.error(f"PlaylistGeneration for playlist {playlist_id} not found")
        return {'success': False, 'error': 'Generation record not found'}
    
    except Exception as e:
        logger.error(f"Playlist generation failed for playlist {playlist_id}: {e}")
        
        # Update generation status
        try:
            generation = PlaylistGeneration.objects.get(playlist_id=playlist_id)
            generation.status = 'failed'
            generation.error_message = str(e)
            generation.completed_at = timezone.now()
            generation.log_messages = generation.log_messages or []
            generation.log_messages.append({
                'timestamp': timezone.now().isoformat(),
                'message': f'Generation failed: {str(e)}'
            })
            generation.save()
            
            # Update playlist status
            playlist = Playlist.objects.get(id=playlist_id)
            playlist.status = 'error'
            playlist.save()
            
        except Exception as update_error:
            logger.error(f"Failed to update generation status: {update_error}")
        
        # Log error activity
        try:
            playlist = Playlist.objects.get(id=playlist_id)
            ActivityLog.objects.create(
                user=playlist.creator,
                action='system_error',
                description=f'Playlist generation failed: {playlist.name}',
                metadata={
                    'playlist_id': playlist_id,
                    'error': str(e),
                    'task_id': str(self.request.id)
                }
            )
        except:
            pass
        
        return {
            'success': False,
            'error': str(e),
            'playlist_id': playlist_id
        }


@shared_task(bind=True)
def publish_playlist_to_spotify_task(self, playlist_id):
    """Background task to publish playlist to Spotify"""
    try:
        playlist = Playlist.objects.get(id=playlist_id)
        
        if playlist.status != 'ready':
            raise Exception(f"Playlist status must be 'ready', but is '{playlist.status}'")
        
        # Update status
        playlist.status = 'publishing'
        playlist.save()
        
        # Initialize Spotify service
        spotify_service = SpotifyService(user=playlist.creator)
        
        if not spotify_service.user_sp:
            raise Exception("User not authenticated with Spotify")
        
        # Create Spotify playlist
        spotify_playlist = spotify_service.create_spotify_playlist(playlist)
        
        # Update status
        playlist.status = 'published'
        playlist.published_at = timezone.now()
        playlist.save()
        
        return {
            'success': True,
            'playlist_id': playlist_id,
            'spotify_id': playlist.spotify_id,
            'spotify_url': playlist.spotify_url
        }
        
    except Playlist.DoesNotExist:
        logger.error(f"Playlist {playlist_id} not found")
        return {'success': False, 'error': 'Playlist not found'}
    
    except Exception as e:
        logger.error(f"Spotify publishing failed for playlist {playlist_id}: {e}")
        
        # Update playlist status
        try:
            playlist = Playlist.objects.get(id=playlist_id)
            playlist.status = 'error'
            playlist.save()
        except:
            pass
        
        return {
            'success': False,
            'error': str(e),
            'playlist_id': playlist_id
        }


@shared_task
def cleanup_old_generations():
    """Cleanup old generation records"""
    from datetime import timedelta
    
    cutoff_date = timezone.now() - timedelta(days=30)
    
    # Delete old completed generations
    old_generations = PlaylistGeneration.objects.filter(
        status__in=['completed', 'failed'],
        completed_at__lt=cutoff_date
    )
    
    count = old_generations.count()
    old_generations.delete()
    
    logger.info(f"Cleaned up {count} old generation records")
    
    return {
        'success': True,
        'cleaned_count': count
    }


@shared_task
def sync_spotify_playlist_data():
    """Sync data for published Spotify playlists"""
    published_playlists = Playlist.objects.filter(
        status='published',
        spotify_id__isnull=False
    )
    
    updated_count = 0
    
    for playlist in published_playlists:
        try:
            spotify_service = SpotifyService()
            if not spotify_service.sp:
                continue
            
            # Get playlist info from Spotify
            spotify_playlist = spotify_service.sp.playlist(playlist.spotify_id)
            
            # Update local data
            needs_update = False
            
            if playlist.name != spotify_playlist['name']:
                playlist.name = spotify_playlist['name']
                needs_update = True
            
            if playlist.description != spotify_playlist['description']:
                playlist.description = spotify_playlist['description'] or ''
                needs_update = True
            
            if playlist.is_public != spotify_playlist['public']:
                playlist.is_public = spotify_playlist['public']
                needs_update = True
            
            if needs_update:
                playlist.save()
                updated_count += 1
                
        except Exception as e:
            logger.error(f"Failed to sync playlist {playlist.id}: {e}")
            continue
    
    logger.info(f"Synced {updated_count} Spotify playlists")
    
    return {
        'success': True,
        'updated_count': updated_count
    }