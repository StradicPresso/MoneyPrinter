import os
import sys
import json
import random
import logging
import zipfile
import requests
import shutil
import stat

def colored(text, color):
    return text

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def clean_dir(path: str) -> None:
    """
    Removes every file and subdirectory in a directory.
    Handles permission errors gracefully by retrying with different approaches.

    Args:
        path (str): Path to directory.

    Returns:
        None
    """
    try:
        if not os.path.exists(path):
            os.mkdir(path)
            logger.info(f"Created directory: {path}")
            return

        # Function to handle permission errors
        def on_rm_error(func, path, exc_info):
            # Change permissions and try again
            try:
                os.chmod(path, stat.S_IWRITE)
                func(path)
            except Exception as e:
                logger.warning(f"Could not remove {path}: {str(e)}")

        # Remove all contents recursively
        for root, dirs, files in os.walk(path, topdown=False):
            # Remove files
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    os.remove(file_path)
                    logger.info(f"Removed file: {file_path}")
                except Exception as e:
                    logger.warning(f"Could not remove file {file_path}: {str(e)}")

            # Remove directories
            for dir_name in dirs:
                dir_path = os.path.join(root, dir_name)
                try:
                    shutil.rmtree(dir_path, onerror=on_rm_error)
                    logger.info(f"Removed directory: {dir_path}")
                except Exception as e:
                    logger.warning(f"Could not remove directory {dir_path}: {str(e)}")

        logger.info(colored(f"Cleaned {path} directory", "green"))

    except Exception as e:
        logger.error(f"Error occurred while cleaning directory {path}: {str(e)}")
        # Try alternative approach with shutil.rmtree
        try:
            logger.info(f"Attempting alternative cleanup for {path}...")
            shutil.rmtree(path, onerror=on_rm_error)
            os.makedirs(path, exist_ok=True)
            logger.info(colored(f"Successfully cleaned {path} with alternative method", "green"))
        except Exception as e2:
            logger.error(f"Alternative cleanup also failed for {path}: {str(e2)}")

def fetch_songs(zip_url: str) -> None:
    """
    Downloads songs into songs/ directory to use with geneated videos.

    Args:
        zip_url (str): The URL to the zip file containing the songs.

    Returns:
        None
    """
    try:
        logger.info(colored(f" => Fetching songs...", "magenta"))

        files_dir = "../Songs"
        if not os.path.exists(files_dir):
            os.mkdir(files_dir)
            logger.info(colored(f"Created directory: {files_dir}", "green"))
        else:
            # Skip if songs are already downloaded
            return

        # Download songs
        response = requests.get(zip_url)

        # Save the zip file
        with open("../Songs/songs.zip", "wb") as file:
            file.write(response.content)

        # Unzip the file
        with zipfile.ZipFile("../Songs/songs.zip", "r") as file:
            file.extractall("../Songs")

        # Remove the zip file
        os.remove("../Songs/songs.zip")

        logger.info(colored(" => Downloaded Songs to ../Songs.", "green"))

    except Exception as e:
        logger.error(colored(f"Error occurred while fetching songs: {str(e)}", "red"))

def choose_random_song() -> str:
    """
    Chooses a random song from the songs/ directory.

    Returns:
        str: The path to the chosen song.
    """
    try:
        songs = os.listdir("../Songs")
        # Filter out non-audio files (e.g., zip files)
        audio_extensions = ['.mp3', '.wav', '.m4a', '.aac', '.ogg']
        songs = [s for s in songs if any(s.lower().endswith(ext) for ext in audio_extensions)]
        if not songs:
            raise FileNotFoundError("No audio files found in Songs directory")
        song = random.choice(songs)
        logger.info(colored(f"Chose song: {song}", "green"))
        return f"../Songs/{song}"
    except Exception as e:
        logger.error(colored(f"Error occurred while choosing random song: {str(e)}", "red"))


def check_env_vars() -> None:
    """
    Checks if the necessary environment variables are set.

    Returns:
        None

    Raises:
        SystemExit: If any required environment variables are missing.
    """
    try:
        required_vars = ["PEXELS_API_KEY", "TIKTOK_SESSION_ID", "IMAGEMAGICK_BINARY"]
        missing_vars = [var for var in required_vars if not os.getenv(var) or len(os.getenv(var)) == 0]  

        if missing_vars:
            missing_vars_str = ", ".join(missing_vars)
            logger.error(colored(f"The following environment variables are missing: {missing_vars_str}", "red"))
            logger.error(colored("Please consult 'EnvironmentVariables.md' for instructions on how to set them.", "yellow"))
            sys.exit(1)  # Aborts the program
    except Exception as e:
        logger.error(f"Error occurred while checking environment variables: {str(e)}")
        sys.exit(1)  # Aborts the program if an unexpected error occurs

