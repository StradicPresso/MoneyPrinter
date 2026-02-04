import os
from utils import *
from dotenv import load_dotenv
import traceback
import logging

def colored(text, color):
    return text

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Load environment variables
load_dotenv("../.env")
# Check if all required environment variables are set
# This must happen before importing video which uses API keys without checking
check_env_vars()

from gpt import *
from video import *
from search import *
from uuid import uuid4
from tiktokvoice import *
from validators import validate_all_inputs
from video_cache import get_video_cache, mark_video_used
from flask_cors import CORS
from monitoring import health_check_endpoint, prometheus_metrics_endpoint
from json_schemas import get_circuit_breaker_status
from youtube import upload_video
from apiclient.errors import HttpError
from flask import Flask, request, jsonify
from moviepy.config import change_settings



# Set environment variables
SESSION_ID = os.getenv("TIKTOK_SESSION_ID")
openai_api_key = os.getenv('OPENAI_API_KEY')
change_settings({"IMAGEMAGICK_BINARY": os.getenv("IMAGEMAGICK_BINARY")})

# Initialize Flask
app = Flask(__name__)
CORS(app)

# Constants
HOST = "0.0.0.0"
PORT = 8080
AMOUNT_OF_STOCK_VIDEOS = 5
GENERATING = False


# Generation Endpoint
@app.route("/api/generate", methods=["POST"])
def generate():
    try:
        # Set global variable
        global GENERATING
        GENERATING = True

        # Clean temp directories
        clean_dir("../temp/")
        clean_dir("../subtitles/")

        # Parse and validate JSON
        data = request.get_json()
        
        # VALIDATE ALL INPUTS
        is_valid, cleaned_data, error_msg = validate_all_inputs(data)
        if not is_valid:
            logger.error(f"Input validation failed: {error_msg}")
            return jsonify({
                "status": "error",
                "message": f"Invalid input: {error_msg}",
                "data": [],
            }), 400
        
        # Use cleaned data
        video_subject = cleaned_data['videoSubject']
        ai_model = cleaned_data['aiModel']
        paragraph_number = cleaned_data['paragraphNumber']
        video_duration = cleaned_data['videoDuration']
        n_threads = cleaned_data['threads']
        subtitles_position = cleaned_data['subtitlesPosition']
        text_color = cleaned_data['color']
        use_music = cleaned_data['useMusic']
        use_google_vision = cleaned_data['useGoogleVision']
        automate_youtube_upload = cleaned_data['automateYoutubeUpload']
        voice = cleaned_data['voice']
        script_language = cleaned_data['scriptLanguage']
        songs_zip_url = cleaned_data['zipUrl']
        custom_prompt = cleaned_data['customPrompt']


        # Adjust paragraph number based on video duration for better content distribution
        # For videos under 45s: keep user setting or default to 3
        # For videos 45-90s: aim for 4-5 sections  
        # For videos over 90s: aim for 5-6 sections
        if video_duration < 45:
            adjusted_paragraph_number = min(paragraph_number, 3)  # Max 3 sections for short videos
        elif video_duration <= 90:
            adjusted_paragraph_number = max(paragraph_number, 4)  # At least 4 sections for medium videos
        else:
            adjusted_paragraph_number = max(paragraph_number, 5)  # At least 5 sections for long videos
            
        if adjusted_paragraph_number != paragraph_number:
            print(colored(f"📊 Adjusted sections from {paragraph_number} to {adjusted_paragraph_number} for {video_duration}s video", "cyan"))

        # Generate a script
        print(colored("🎬 Generating professional structured script (v2.0)...", "blue"))
        structured_script = generate_structured_script(data["videoSubject"], adjusted_paragraph_number, ai_model, voice, data["customPrompt"], video_duration, script_language)
        logger.info(f"Script generated for subject: {video_subject}")

        # Extract plain text script for compatibility
        script = "\n\n".join([section['text'] for section in structured_script.get('sections', [])])

        # Generate section-specific search terms
        print(colored("🎯 Generating section-specific search terms...", "blue"))
        section_terms = get_section_specific_search_terms(structured_script, ai_model)

        # Convert to flat list for compatibility with existing video search logic
        all_search_terms = []
        for terms in section_terms.values():
            all_search_terms.extend(terms)

        # Remove duplicates and limit to AMOUNT_OF_STOCK_VIDEOS
        search_terms = list(set(all_search_terms))[:AMOUNT_OF_STOCK_VIDEOS]

        # Log the number of search terms generated
        logger.info(f"Search terms generated: {len(search_terms)} terms")

        print(colored(f"📋 Final search terms: {search_terms}", "cyan"))

        # Search for a video of the given search term
        video_urls = []

        # Defines how many results it should query and search through
        it = 15

        # Defines the minimum duration of each clip
        min_dur = 10

        # Loop through all search terms,
        # and search for a video of the given search term
        for search_term in search_terms:
            if not GENERATING:
                return jsonify(
                    {
                        "status": "error",
                        "message": "Video generation was cancelled.",
                        "data": [],
                    }
                )
            
            found_urls = []
            
            # Try Pexels first
            pexels_urls = search_for_stock_videos(
                search_term, os.getenv("PEXELS_API_KEY"), it, min_dur
            )
            found_urls.extend(pexels_urls)
            
            # If Pixabay API key is available, also try Pixabay
            pixabay_key = os.getenv("PIXABAY_API_KEY")
            if pixabay_key:
                pixabay_urls = search_for_pixabay_videos(
                    search_term, pixabay_key, it, min_dur
                )
                found_urls.extend(pixabay_urls)
            
            # If Coverr API key is available, also try Coverr
            coverr_key = os.getenv("COVERR_API_KEY")
            if coverr_key:
                coverr_urls = search_for_coverr_videos(
                    search_term, coverr_key, it, min_dur
                )
                found_urls.extend(coverr_urls)
            
            # If Freepik API key is available, also try Freepik
            freepik_key = os.getenv("FREEPIK_API_KEY")
            if freepik_key:
                freepik_urls = search_for_freepik_videos(
                    search_term, freepik_key, it, min_dur
                )
                found_urls.extend(freepik_urls)
            
            # Check for duplicates and add to video_urls
            for url in found_urls:
                if url not in video_urls:
                    video_urls.append(url)
                    break

        # Check if video_urls is empty
        if not video_urls:
            print(colored("[-] No videos found to download.", "red"))
            return jsonify(
                {
                    "status": "error",
                    "message": "No videos found to download.",
                    "data": [],
                }
            )

        # 🎯 VERSION 2.0 PROFESSIONAL: Intelligent video-section matching
        print(colored("🎬 Performing AI-powered video-section matching...", "blue"))

        # Create a mapping of search terms to sections for intelligent matching
        term_to_section = {}
        for section_id, terms in section_terms.items():
            for term in terms:
                term_to_section[term] = section_id

        # Group videos by their associated search terms/sections
        section_videos = {}
        for i, search_term in enumerate(search_terms):
            if i < len(video_urls):
                section_id = term_to_section.get(search_term, f"section_{(i % len(structured_script.get('sections', []))) + 1}")
                if section_id not in section_videos:
                    section_videos[section_id] = []
                section_videos[section_id].append(video_urls[i])

        # Use AI to match the best video for each section
        final_video_matches = match_videos_to_sections(structured_script, section_terms, section_videos, ai_model)

        # Reorder videos according to script sections
        ordered_video_urls = []
        for section in structured_script.get('sections', []):
            section_id = section['id']
            matched_video = final_video_matches.get(section_id)
            if matched_video:
                ordered_video_urls.append(matched_video)
                print(colored(f"✓ Section {section_id}: {matched_video[:50]}...", "green"))
            else:
                # Fallback: use any available video
                if video_urls:
                    ordered_video_urls.append(video_urls[0])
                    print(colored(f"⚠️ Section {section_id}: Using fallback video", "yellow"))

        # Update video_urls with the intelligently ordered list
        video_urls = ordered_video_urls[:AMOUNT_OF_STOCK_VIDEOS]  # Ensure we don't exceed the limit

        print(colored(f"🎯 Final video lineup: {len(video_urls)} videos matched to {len(structured_script.get('sections', []))} sections", "green"))
            
        # Define video_paths
        video_paths = []

        # Let user know
        print(colored(f"[+] Downloading {len(video_urls)} videos...", "blue"))

        # Save the videos
        for video_url in video_urls:
            if not GENERATING:
                return jsonify(
                    {
                        "status": "error",
                        "message": "Video generation was cancelled.",
                        "data": [],
                    }
                )
            try:
                saved_video_path = save_video(video_url)
                video_paths.append(saved_video_path)
            except Exception:
                print(colored(f"[-] Could not download video: {video_url}", "red"))

        # Let user know
        print(colored("[+] Videos downloaded!", "green"))

        # Let user know
        print(colored("[+] Script generated!\n", "green"))

        if not GENERATING:
            return jsonify(
                {
                    "status": "error",
                    "message": "Video generation was cancelled.",
                    "data": [],
                }
            )

        # Split script into sentences
        sentences = script.split(". ")

        # Remove empty strings
        sentences = list(filter(lambda x: x != "", sentences))
        paths = []

        # Generate TTS for every sentence
        for sentence in sentences:
            if not GENERATING:
                return jsonify(
                    {
                        "status": "error",
                        "message": "Video generation was cancelled.",
                        "data": [],
                    }
                )
            current_tts_path = f"../temp/{uuid4()}.mp3"
            tts(sentence, voice, filename=current_tts_path)
            audio_clip = AudioFileClip(current_tts_path)
            paths.append(audio_clip)

        # Combine all TTS files using moviepy
        final_audio = concatenate_audioclips(paths)
        tts_path = f"../temp/{uuid4()}.mp3"
        final_audio.write_audiofile(tts_path)
        logger.info("TTS generated")

        try:
            subtitles_path = generate_subtitles(audio_path=tts_path, sentences=sentences, audio_clips=paths, voice=voice)
        except Exception as e:
            print(colored(f"[-] Error generating subtitles: {e}", "red"))
            subtitles_path = None

        # Concatenate videos
        temp_audio = AudioFileClip(tts_path)
        combined_video_path = combine_videos(video_paths, temp_audio.duration, 30, n_threads or 2)
        logger.info("Videos combined")

        # Put everything together
        try:
            final_video_path = generate_video(combined_video_path, tts_path, subtitles_path, n_threads or 2, subtitles_position, text_color or "#FFFF00")
        except Exception as e:
            print(colored(f"[-] Error generating final video: {e}", "red"))
            final_video_path = None

        # Validate the final video
        if final_video_path:
            try:
                validate_video(f"../temp/{final_video_path}")
                print(colored("[+] Video validation passed", "green"))
                logger.info("Video validated")
            except ValueError as e:
                print(colored(f"[-] Video validation failed: {e}", "red"))
                final_video_path = None

        # Check if final_video_path is None and return error if it is
        if final_video_path is None:
            GENERATING = False
            return jsonify(
                {
                    "status": "error",
                    "message": "Failed to generate final video. Please check the error logs above.",
                    "data": [],
                }
            )

        # Define metadata for the video, we will display this to the user, and use it for the YouTube upload
        title, description, keywords = generate_metadata(data["videoSubject"], script, ai_model)

        print(colored("[-] Metadata for YouTube upload:", "blue"))
        print(colored("   Title: ", "blue"))
        print(colored(f"   {title}", "blue"))
        print(colored("   Description: ", "blue"))
        print(colored(f"   {description}", "blue"))
        print(colored("   Keywords: ", "blue"))
        print(colored(f"  {', '.join(keywords)}", "blue"))

        if automate_youtube_upload:
            # Start Youtube Uploader
            # Check if the CLIENT_SECRETS_FILE exists
            client_secrets_file = os.path.abspath("./client_secret.json")
            SKIP_YT_UPLOAD = False
            if not os.path.exists(client_secrets_file):
                SKIP_YT_UPLOAD = True
                print(colored("[-] Client secrets file missing. YouTube upload will be skipped.", "yellow"))
                print(colored("[-] Please download the client_secret.json from Google Cloud Platform and store this inside the /Backend directory.", "red"))

            # Only proceed with YouTube upload if the toggle is True  and client_secret.json exists.
            if not SKIP_YT_UPLOAD:
                # Choose the appropriate category ID for your videos
                video_category_id = "28"  # Science & Technology
                privacyStatus = "private"  # "public", "private", "unlisted"
                video_metadata = {
                    'video_path': os.path.abspath(f"../temp/{final_video_path}"),
                    'title': title,
                    'description': description,
                    'category': video_category_id,
                    'keywords': ",".join(keywords),
                    'privacyStatus': privacyStatus,
                }

                # Upload the video to YouTube
                try:
                    # Unpack the video_metadata dictionary into individual arguments
                    video_response = upload_video(
                        video_path=video_metadata['video_path'],
                        title=video_metadata['title'],
                        description=video_metadata['description'],
                        category=video_metadata['category'],
                        keywords=video_metadata['keywords'],
                        privacy_status=video_metadata['privacyStatus']
                    )
                    print(f"Uploaded video ID: {video_response.get('id')}")
                except HttpError as e:
                    print(f"An HTTP error {e.resp.status} occurred:\n{e.content}")

        video_clip = VideoFileClip(f"../temp/{final_video_path}")
        if use_music:
            try:
                # Select a random song
                song_path = choose_random_song()
                
                # Verify the song file exists and is readable
                if not os.path.exists(song_path):
                    print(colored("[-] Selected song file does not exist, skipping music", "yellow"))
                    video_clip.write_videofile(f"../{final_video_path}", threads=n_threads or 1)
                else:
                    # Add song to video at 30% volume using moviepy
                    original_duration = video_clip.duration
                    original_audio = video_clip.audio
                    song_clip = AudioFileClip(song_path).set_fps(44100)

                    # Set the volume of the song to 10% of the original volume
                    song_clip = song_clip.volumex(0.1).set_fps(44100)

                    # Add the song to the video
                    comp_audio = CompositeAudioClip([original_audio, song_clip])
                    video_clip = video_clip.set_audio(comp_audio)
                    video_clip = video_clip.set_fps(30)
                    video_clip = video_clip.set_duration(original_duration)
                    video_clip.write_videofile(f"../{final_video_path}", threads=n_threads or 1)
            except Exception as e:
                print(colored(f"[-] Error adding music: {e}, skipping music", "yellow"))
                video_clip.write_videofile(f"../{final_video_path}", threads=n_threads or 1)
        else:
            video_clip.write_videofile(f"../{final_video_path}", threads=n_threads or 1)


        # Let user know
        print(colored(f"[+] Video generated: {final_video_path}!", "green"))

        # Stop FFMPEG processes
        if os.name == "nt":
            # Windows
            os.system("taskkill /f /im ffmpeg.exe")
        else:
            # Other OS
            os.system("pkill -f ffmpeg")

        GENERATING = False

        # Return JSON
        return jsonify(
            {
                "status": "success",
                "message": "Video generated! See MoneyPrinter/output.mp4 for result.",
                "data": final_video_path,
            }
        )
    except Exception as err:
        print(colored(f"[-] Error: {str(err)}", "red"))
        print(traceback.format_exc())
        logger.error(f"Generation failed: {str(err)}")
        return jsonify(
            {
                "status": "error",
                "message": f"Could not retrieve stock videos: {str(err)}",
                "data": [],
            }
        )


@app.route("/api/cancel", methods=["POST"])
def cancel():
    print(colored("[!] Received cancellation request...", "yellow"))

    global GENERATING
    GENERATING = False

    return jsonify({"status": "success", "message": "Cancelled video generation."})


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint for monitoring system status."""
    return jsonify(health_check_endpoint())


@app.route("/metrics", methods=["GET"])
def metrics():
    """Prometheus metrics endpoint."""
    return prometheus_metrics_endpoint(), 200, {'Content-Type': 'text/plain; charset=utf-8'}


@app.route("/circuit-breaker", methods=["GET"])
def circuit_breaker_status():
    """Circuit breaker status endpoint."""
    return jsonify(get_circuit_breaker_status())


if __name__ == "__main__":

    # Run Flask App
    app.run(debug=True, host=HOST, port=PORT)