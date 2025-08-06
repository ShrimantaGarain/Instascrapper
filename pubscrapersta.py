# Alternative Instagram downloader using requests and browser simulation

import os
import requests
import json
import time
import random
from dotenv import load_dotenv
import re
from urllib.parse import quote
from datetime import datetime
import sqlite3

# Load environment variables
load_dotenv()

class DatabaseManager:
    def __init__(self, db_file='instagram_downloads.db'):
        self.db_file = db_file
        self.conn = None
        self.connect()
        self.create_table()

    def connect(self):
        try:
            self.conn = sqlite3.connect(self.db_file)
        except sqlite3.Error as e:
            print(f"Database connection error: {e}")

    def create_table(self):
        try:
            with self.conn:
                self.conn.execute("""
                    CREATE TABLE IF NOT EXISTS downloads (
                        post_id TEXT PRIMARY KEY,
                        username TEXT NOT NULL,
                        media_url TEXT NOT NULL,
                        filepath TEXT NOT NULL,
                        downloaded_at TEXT NOT NULL
                    )
                """)
        except sqlite3.Error as e:
            print(f"Error creating table: {e}")

    def is_downloaded(self, post_id):
        try:
            with self.conn:
                cursor = self.conn.execute("SELECT 1 FROM downloads WHERE post_id = ?", (post_id,))
                return cursor.fetchone() is not None
        except sqlite3.Error as e:
            print(f"Error checking if downloaded: {e}")
            return False

    def add_download(self, post_id, username, media_url, filepath):
        try:
            with self.conn:
                self.conn.execute(
                    "INSERT INTO downloads (post_id, username, media_url, filepath, downloaded_at) VALUES (?, ?, ?, ?, ?)",
                    (post_id, username, media_url, filepath, datetime.now().isoformat())
                )
        except sqlite3.Error as e:
            print(f"Error adding download to database: {e}")

    def close(self):
        if self.conn:
            self.conn.close()

class StealthInstagramDownloader:
    def __init__(self, db_manager):
        self.session = requests.Session()
        self.db_manager = db_manager
        self.setup_session()
        self.csrf_token = None
        self.user_id = None
        
    def setup_session(self):
        """Setup session with realistic browser headers"""
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': '*/*',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
            'X-Requested-With': 'XMLHttpRequest',
            'Referer': 'https://www.instagram.com/',
            'Origin': 'https://www.instagram.com'
        })
        
    def get_csrf_token(self):
        """Get CSRF token from Instagram homepage"""
        try:
            print("Getting CSRF token...")
            response = self.session.get('https://www.instagram.com/')
            response.raise_for_status()

            # Try to get CSRF token from cookies first
            if 'csrftoken' in self.session.cookies:
                self.csrf_token = self.session.cookies['csrftoken']
                self.session.headers.update({'X-CSRFToken': self.csrf_token})
                print(f"CSRF token obtained from cookies: {self.csrf_token[:10]}...")
                return True

            # Fallback to searching in the HTML if not in cookies
            csrf_match = re.search(r'"csrf_token":"([^"]+)"', response.text)
            if csrf_match:
                self.csrf_token = csrf_match.group(1)
                self.session.headers.update({'X-CSRFToken': self.csrf_token})
                print(f"CSRF token obtained from page source: {self.csrf_token[:10]}...")
                return True
            
            print("Could not find CSRF token in cookies or page source.")
            return False
                
        except requests.exceptions.RequestException as e:
            print(f"Error fetching Instagram homepage: {e}")
            return False
        except Exception as e:
            print(f"An unexpected error occurred while getting CSRF token: {e}")
            return False
    
    def login(self):
        """Login to Instagram"""
        username = os.getenv('INSTAGRAM_USERNAME')
        password = os.getenv('INSTAGRAM_PASSWORD')
        
        if not username or not password:
            print("Username or password not found in .env file")
            return False
            
        if not self.get_csrf_token():
            return False
            
        try:
            print(f"Logging in as {username}...")
            
            # Add delay to simulate human behavior
            time.sleep(random.uniform(2, 4))
            
            # Instagram now often requires a timestamped/encrypted password
            timestamp = int(time.time())
            enc_password = f"#PWD_INSTAGRAM_BROWSER:0:{timestamp}:{password}"

            login_data = {
                'username': username,
                'enc_password': enc_password,
                'queryParams': '{"source":"auth_switcher"}',
                'optIntoOneTap': 'false'
            }
            
            login_headers = {
                'X-CSRFToken': self.csrf_token,
                'X-Instagram-AJAX': '1012873459',
                'X-IG-App-ID': '936619743392459',
                'X-ASBD-ID': '129477',
                'Content-Type': 'application/x-www-form-urlencoded',
                'Referer': 'https://www.instagram.com/accounts/login/',
            }
            
            response = self.session.post(
                'https://www.instagram.com/accounts/login/ajax/',
                data=login_data,
                headers=login_headers
            )
            
            if response.status_code == 200:
                result = response.json()
                if result.get('authenticated'):
                    print("Login successful!")
                    self.user_id = result.get('userId')
                    return True
                else:
                    error_message = f"Login failed: {result}"
                    if result.get('error_type') == 'UserInvalidCredentials':
                        error_message = "Login failed: Invalid username or password."
                    elif 'checkpoint_required' in str(result):
                        error_message = "Login failed: Checkpoint required. Please log in via a web browser to resolve."
                    print(error_message)
                    return False
            else:
                print(f"Login request failed with status: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"Login error: {e}")
            return False
    
    def get_user_info(self, username):
        """Get user information using Instagram's web API"""
        try:
            print(f"Getting user info for {username}...")
            
            time.sleep(random.uniform(2, 5))
            
            api_url = f'https://www.instagram.com/api/v1/users/web_profile_info/?username={username}'
            
            # This endpoint requires a specific App ID in headers
            self.session.headers.update({
                'X-IG-App-ID': '936619743392459'
            })
            
            response = self.session.get(api_url)
            response.raise_for_status()
            
            data = response.json()
            
            if 'data' in data and 'user' in data['data']:
                # The API returns a slightly different structure for posts
                # We need to adapt the post data structure to match the old one
                user_data = data['data']['user']
                if 'edge_owner_to_timeline_media' in user_data:
                    return user_data
                else:
                    print("User has no posts or data is in unexpected format.")
                    return user_data # Return user data anyway
            else:
                print("Could not find user data in API response.")
                return None
                
        except requests.exceptions.RequestException as e:
            print(f"Failed to get user info from API: {e}")
            return None
        except Exception as e:
            print(f"Error processing user info from API: {e}")
            return None
    
    def download_media_from_url(self, media_url, filename):
        """Download media file from URL"""
        try:
            # Add delay before download
            time.sleep(random.uniform(2, 5))
            
            response = self.session.get(media_url, stream=True)
            if response.status_code == 200:
                with open(filename, 'wb') as f:
                    for chunk in response.iter_content(chunk_size=8192):
                        f.write(chunk)
                return True
            else:
                print(f"Failed to download media: {response.status_code}")
                return False
                
        except Exception as e:
            print(f"Error downloading media: {e}")
            return False
    
    def sanitize_filename(self, text):
        """Sanitize text for filename"""
        if not text:
            return "no_caption"
        sanitized = re.sub(r'[\\/*?:"<>|]', "", text)
        sanitized = re.sub(r'\s+', '_', sanitized)
        return sanitized[:100]

    def _download_from_feed_api(self, username, max_posts, user_info):
        print("Attempting to fetch posts from feed API as a fallback...")
        target_user_id = user_info.get('id')
        if not target_user_id:
            print("Could not find target user ID in user_info.")
            return False

        downloaded = 0
        next_max_id = None
        download_dir = f"downloads/{username}"
        os.makedirs(download_dir, exist_ok=True)

        while downloaded < max_posts:
            try:
                feed_url = f"https://www.instagram.com/api/v1/feed/user/{target_user_id}/"
                if next_max_id:
                    feed_url += f"?max_id={next_max_id}"

                response = self.session.get(feed_url)
                response.raise_for_status()
                feed_data = response.json()

                posts_data = feed_data.get('items', [])
                if not posts_data:
                    print("Feed API did not return any more items.")
                    break

                print(f"Found {len(posts_data)} posts on this page.")

                for post in posts_data:
                    if downloaded >= max_posts:
                        break
                    
                    try:
                        post_id = post.get('pk')
                        if self.db_manager.is_downloaded(post_id):
                            print(f"Skipping already downloaded post: {post.get('code')}")
                            continue

                        caption_node = post.get('caption')
                        caption_text = caption_node['text'] if caption_node and 'text' in caption_node else "no_caption"
                        
                        media_type = post.get('media_type')
                        is_video = (media_type == 2)
                        media_url = None

                        if is_video and post.get('video_versions'):
                            media_url = post['video_versions'][0]['url']
                            file_extension = 'mp4'
                        elif not is_video and post.get('image_versions2'):
                            media_url = post['image_versions2']['candidates'][0]['url']
                            file_extension = 'jpg'
                        elif media_type == 8 and post.get('carousel_media'):
                            first_item = post['carousel_media'][0]
                            item_is_video = (first_item.get('media_type') == 2)
                            if item_is_video and first_item.get('video_versions'):
                                media_url = first_item['video_versions'][0]['url']
                                file_extension = 'mp4'
                            elif not item_is_video and first_item.get('image_versions2'):
                                media_url = first_item['image_versions2']['candidates'][0]['url']
                                file_extension = 'jpg'

                        if not media_url:
                            continue

                        sanitized_caption = self.sanitize_filename(caption_text)
                        filename = f"{sanitized_caption}.{file_extension}"
                        filepath = os.path.join(download_dir, filename)

                        counter = 1
                        while os.path.exists(filepath):
                            filename = f"{sanitized_caption}_{counter}.{file_extension}"
                            filepath = os.path.join(download_dir, filename)
                            counter += 1
                        
                        print(f"Downloading post {downloaded + 1}/{max_posts}: {filename}")
                        
                        if self.download_media_from_url(media_url, filepath):
                            self.db_manager.add_download(post_id, username, media_url, filepath)
                            downloaded += 1
                            if downloaded < max_posts:
                                time.sleep(random.uniform(5, 10))
                        else:
                            print(f"Failed to download: {filename}")
                    
                    except Exception as e:
                        print(f"Error processing a post from feed API: {e}")
                        continue
                
                if not feed_data.get('more_available'):
                    print("No more posts available from the feed.")
                    break
                
                next_max_id = feed_data.get('next_max_id')
                if not next_max_id:
                    print("Could not find next_max_id for pagination.")
                    break
                
                print(f"Waiting before fetching next page...")
                time.sleep(random.uniform(3, 7))

            except Exception as e:
                print(f"Failed to fetch or process a page from feed API: {e}")
                break
        
        print(f"Downloaded {downloaded} posts in total.")
        return downloaded > 0
    
    def download_posts_simple(self, username, max_posts=3, user_info=None):
        """Simple method to try downloading posts, optionally with pre-fetched user_info."""
        try:
            if user_info is None:
                user_info = self.get_user_info(username)
            
            if not user_info:
                return False
                
            print(f"Found user: {user_info.get('full_name', 'Unknown')} (@{username})")
            print(f"Posts: {user_info.get('edge_owner_to_timeline_media', {}).get('count', 0)}")
            print(f"Followers: {user_info.get('edge_followed_by', {}).get('count', 0)}")
            
            # Create download directory
            download_dir = f"downloads/{username}"
            os.makedirs(download_dir, exist_ok=True)
            
            # Get posts from user info
            posts_data = user_info.get('edge_owner_to_timeline_media', {}).get('edges', [])
            
            if not posts_data:
                print("No post data found in initial response. Trying fallback API...")
                # The user_id check ensures we are logged in for private profiles,
                # but the fallback might work for public ones too.
                return self._download_from_feed_api(username, max_posts, user_info)
            
            print(f"Found {len(posts_data)} posts in user data")
            downloaded = 0
            
            for i, post_edge in enumerate(posts_data):
                if downloaded >= max_posts:
                    break
                    
                try:
                    post = post_edge['node']
                    
                    # Get post info
                    post_id = post.get('id', f'post_{i}')
                    
                    if self.db_manager.is_downloaded(post_id):
                        print(f"Skipping already downloaded post: {post_id}")
                        continue

                    caption = post.get('edge_media_to_caption', {}).get('edges', [])
                    caption_text = caption[0]['node']['text'] if caption else "no_caption"
                    
                    # Get media URL
                    is_video = post.get('is_video', False)
                    if is_video:
                        media_url = post.get('video_url')
                        file_extension = 'mp4'
                    else:
                        media_url = post.get('display_url')
                        file_extension = 'jpg'

                    if not media_url:
                        print(f"No media URL found for post {i+1}")
                        continue
                    
                    # Create filename
                    sanitized_caption = self.sanitize_filename(caption_text)
                    filename = f"{sanitized_caption}.{file_extension}"
                    filepath = os.path.join(download_dir, filename)

                    # Handle duplicate filenames
                    counter = 1
                    while os.path.exists(filepath):
                        filename = f"{sanitized_caption}_{counter}.{file_extension}"
                        filepath = os.path.join(download_dir, filename)
                        counter += 1
                    
                    print(f"Downloading post {downloaded + 1}/{max_posts}: {filename}")
                    
                    # Download the media
                    if self.download_media_from_url(media_url, filepath):
                        print(f"✓ Downloaded: {filename}")
                        self.db_manager.add_download(post_id, username, media_url, filepath)
                        downloaded += 1
                        
                        # Add delay between downloads
                        if downloaded < max_posts:
                            delay = random.uniform(10, 20)
                            print(f"Waiting {delay:.1f} seconds...")
                            time.sleep(delay)
                    else:
                        print(f"Failed to download: {filename}")
                        
                except Exception as e:
                    print(f"Error processing post {i+1}: {e}")
                    continue
            
            print(f"Downloaded {downloaded} posts successfully!")
            return downloaded > 0
            
        except Exception as e:
            print(f"Error in download_posts_simple: {e}")
            return False

def main():
    db_manager = DatabaseManager()
    try:
        target_username = os.getenv('TARGET_USERNAME')
        if not target_username:
            print("TARGET_USERNAME not set in .env file.")
            return

        try:
            max_posts = int(os.getenv('MAX_POSTS', '5'))
        except (ValueError, TypeError):
            print("Invalid MAX_POSTS value in .env file. Using default of 5.")
            max_posts = 5

        print(f"Target: {target_username}")
        print(f"Max posts: {max_posts}")

        downloader = StealthInstagramDownloader(db_manager)
        
        # Ask user for download type
        print("Select download type:")
        print("1. Public")
        print("2. Private")
        choice = input("Enter your choice (1 or 2): ")

        if choice == '2':
            # Automatically attempt login if credentials are provided
            if os.getenv('INSTAGRAM_USERNAME') and os.getenv('INSTAGRAM_PASSWORD'):
                print("\nCredentials found in .env, attempting to log in...")
                if not downloader.login():
                    print("\nLogin failed. Please check your credentials in the .env file.")
                    db_manager.close()
                    return
                print("\nLogin successful.")
            else:
                print("\nFor private profiles, please provide credentials in the .env file.")
                db_manager.close()
                return
        elif choice == '1':
            print("\nProceeding with public access.")
        else:
            print("\nInvalid choice. Please run the script again and choose 1 or 2.")
            db_manager.close()
            return

        # Now, fetch user info. If logged in, this will work for private profiles we follow.
        print(f"\nFetching data for {target_username}...")
        user_info = downloader.get_user_info(target_username)

        if user_info:
            is_private = user_info.get('is_private', False)
            
            if is_private and not downloader.user_id:
                print(f"\nWarning: {target_username} is a private account and you are not logged in.")
                print("Posts cannot be fetched. Please provide credentials in the .env file.")
            else:
                # Proceed with download attempt
                success = downloader.download_posts_simple(target_username, max_posts, user_info=user_info)
                if success:
                    print("\n✓ Download task finished.")
                else:
                    print("\n✓ Download task completed. No new posts were downloaded.")
        else:
            print("\n✗ Failed to retrieve user data. This could be due to:")
            print("  - The account does not exist.")
            print("  - Instagram is blocking requests (try again later).")
            print("  - For private accounts, you must be logged in and following the user.")
            
    except KeyboardInterrupt:
        print("\nDownload interrupted by user.")
    except Exception as e:
        print(f"\nAn unexpected error occurred: {e}")
    finally:
        db_manager.close()

if __name__ == "__main__":
    main()
