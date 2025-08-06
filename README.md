# Instagram Post Downloader

This script allows you to download posts from a public or private Instagram profile. It's designed to be run from the command line and uses a `.env` file to manage your credentials and target profile information.

## Features

- Download posts from both public and private Instagram accounts.
- Skips posts that have already been downloaded.
- Saves media with captions as filenames.
- Avoids detection by simulating a real browser session.
- Simple command-line interface.

## Prerequisites

- Python 3.6+
- `requests` library
- `python-dotenv` library

## Setup

1.  **Clone the repository:**
    ```bash
    git clone <your-repo-url>
    cd <your-repo-directory>
    ```

2.  **Install dependencies:**
    ```bash
    pip install -r requirements.txt
    ```
    *(Note: You may need to create a `requirements.txt` file if you don't have one. It should contain `requests` and `python-dotenv`.)*

3.  **Create a `.env` file:**
    Create a file named `.env` in the root of the project directory and add the following content:

    ```
    # Your Instagram credentials (only required for private profiles)
    INSTAGRAM_USERNAME=your_username
    INSTAGRAM_PASSWORD=your_password

    # The Instagram profile you want to download from
    TARGET_USERNAME=target_profile_username

    # The maximum number of posts to download
    MAX_POSTS=10
    ```

    - Replace `your_username` and `your_password` with your Instagram login details if you intend to download from private profiles you follow.
    - Replace `target_profile_username` with the username of the Instagram account you want to download from.
    - Set `MAX_POSTS` to the maximum number of recent posts you want to download.

## How to Use

1.  **Run the script:**
    ```bash
    python pubscrapersta.py
    ```

2.  **Choose the download type:**
    The script will prompt you to choose between downloading from a public or private profile:

    ```
    Select download type:
    1. Public
    2. Private
    Enter your choice (1 or 2):
    ```

    -   Enter `1` for public profiles. No login is required.
    -   Enter `2` for private profiles. The script will use the credentials from your `.env` file to log in.

3.  **Check the `downloads` folder:**
    The script will create a `downloads` directory (if it doesn't already exist) and save the posts in a sub-folder named after the target username.

## How It Works

The script uses the `requests` library to interact with Instagram's internal API, mimicking the requests a web browser would make. This "stealth" approach helps to avoid getting blocked. It maintains a simple SQLite database (`instagram_downloads.db`) to keep track of downloaded posts, so it won't download the same post twice.

## Credits

This script was created by **Shrimanta**.

---
