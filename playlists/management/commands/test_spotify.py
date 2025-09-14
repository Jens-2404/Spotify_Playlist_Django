from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from playlists.models import Genre, Playlist
from playlists.services import SpotifyService, PlaylistGeneratorService


class Command(BaseCommand):
    help = 'Test Spotify API integration'

    def add_arguments(self, parser):
        parser.add_argument(
            '--user',
            type=str,
            default='admin',
            help='Username to test with (default: admin)'
        )
        parser.add_argument(
            '--search',
            type=str,
            help='Search query to test'
        )
        parser.add_argument(
            '--year',
            type=int,
            help='Year filter for search'
        )

    def handle(self, *args, **options):
        username = options['user']
        search_query = options.get('search', 'top hits')
        year = options.get('year')

        # Get user
        try:
            user = User.objects.get(username=username)
            self.stdout.write(f"Testing with user: {user.username}")
        except User.DoesNotExist:
            self.stdout.write(
                self.style.ERROR(f'User "{username}" not found')
            )
            return

        # Test Spotify service initialization
        self.stdout.write("\n=== Testing Spotify Service ===")
        try:
            spotify_service = SpotifyService(user)
            if spotify_service.sp:
                self.stdout.write(
                    self.style.SUCCESS("✓ Spotify client credentials initialized")
                )
            else:
                self.stdout.write(
                    self.style.ERROR("✗ Failed to initialize Spotify client")
                )
                return

            if spotify_service.user_sp:
                self.stdout.write(
                    self.style.SUCCESS("✓ User Spotify client initialized")
                )
            else:
                self.stdout.write(
                    self.style.WARNING("⚠ User not authenticated with Spotify")
                )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"✗ Spotify service initialization failed: {e}")
            )
            return

        # Test search functionality
        self.stdout.write(f"\n=== Testing Search: '{search_query}' ===")
        try:
            tracks = spotify_service.search_tracks(
                query=search_query,
                limit=5,
                year=year
            )
            
            if tracks:
                self.stdout.write(
                    self.style.SUCCESS(f"✓ Found {len(tracks)} tracks")
                )
                for i, track in enumerate(tracks[:3], 1):
                    self.stdout.write(
                        f"  {i}. {track['artist']} - {track['title']} "
                        f"({track['year'] or 'Unknown'}) "
                        f"[Popularity: {track['popularity']}]"
                    )
            else:
                self.stdout.write(
                    self.style.WARNING("⚠ No tracks found")
                )

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"✗ Search failed: {e}")
            )
            return

        # Test playlist generation (without actually creating)
        self.stdout.write(f"\n=== Testing Playlist Generation Logic ===")
        try:
            # Create a test genre if needed
            genre, created = Genre.objects.get_or_create(
                name="Test Genre",
                defaults={'name': 'Test Genre'}
            )
            
            # Create a test playlist
            test_playlist = Playlist.objects.create(
                name=f"Test Playlist - {search_query}",
                description="Test playlist for Spotify integration",
                creator=user,
                year=year,
                genre=genre if created else None,
                status='draft'
            )
            
            self.stdout.write(
                self.style.SUCCESS(f"✓ Created test playlist: {test_playlist.name}")
            )
            
            # Test the generator service
            generator = PlaylistGeneratorService(user)
            
            # Import some tracks (limited)
            imported_tracks = spotify_service.import_playlist_tracks(
                test_playlist,
                criteria={'limit': 5}
            )
            
            if imported_tracks:
                self.stdout.write(
                    self.style.SUCCESS(f"✓ Imported {len(imported_tracks)} tracks")
                )
                
                # Select best tracks
                selected_tracks = generator._select_best_tracks(
                    imported_tracks, 
                    test_playlist, 
                    max_tracks=3
                )
                
                self.stdout.write(
                    self.style.SUCCESS(f"✓ Selected {len(selected_tracks)} best tracks")
                )
                
                for i, track in enumerate(selected_tracks, 1):
                    self.stdout.write(
                        f"  {i}. {track.artist} - {track.title} "
                        f"[Popularity: {track.popularity}]"
                    )
            
            # Clean up test playlist
            test_playlist.delete()
            self.stdout.write("✓ Cleaned up test playlist")

        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f"✗ Playlist generation test failed: {e}")
            )

        self.stdout.write(
            self.style.SUCCESS("\n=== Spotify integration test completed ===")
        )