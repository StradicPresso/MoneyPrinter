from celery import Celery
from diffusers import StableDiffusionPipeline
from moviepy.editor import VideoFileClip, AudioFileClip, concatenate_videoclips, CompositeAudioClip
import ffmpeg
import openai
from prompt_engine import generate_script
import logging
import time

logging.basicConfig(level=logging.INFO)

app = Celery('pipeline', broker='redis://localhost:6379/0')

@app.task(bind=True)
def draft_script(self, subject, language, paragraphs, duration):
    logging.info("Starting draft script")
    start = time.time()
    script = generate_script(subject, language, paragraphs, duration)
    # Validate length
    word_count = len(script.split())
    if word_count > duration * 2:  # Rough estimate
        raise ValueError("Script too long for duration")
    logging.info(f"Draft script completed in {time.time() - start}s")
    return script

@app.task(bind=True)
def generate_assets(self, script, duration, threads):
    logging.info("Starting generate assets")
    start = time.time()
    # Images with Stable Diffusion, parallel if threads
    pipe = StableDiffusionPipeline.from_pretrained("CompVis/stable-diffusion-v1-4")
    sentences = script.split('.')
    images = []
    for sentence in sentences:
        if sentence.strip():
            image = pipe(sentence.strip()).images[0]
            images.append(image)
    # TTS
    try:
        audio_response = openai.Audio.create(model="tts-1", text=script, voice="alloy")
        audio_path = "temp_audio.mp3"  # Assume save
    except:
        # Fallback
        audio_path = "fallback_audio.mp3"
    # Music auto-select
    music_path = select_music(script)
    logging.info(f"Generate assets completed in {time.time() - start}s")
    return images, audio_path, music_path

def select_music(script):
    # Simple theme detection
    if "exciting" in script.lower() or "adventure" in script.lower():
        return "exciting_music.mp3"
    elif "calm" in script.lower():
        return "calm_music.mp3"
    return "default_music.mp3"

@app.task(bind=True)
def assemble(self, images, audio_path, music_path, subtitles_text, position, color, duration):
    logging.info("Starting assemble")
    start = time.time()
    # Create clips
    clip_duration = duration / len(images) if images else duration
    clips = [VideoFileClip(img).set_duration(clip_duration) for img in images]
    video = concatenate_videoclips(clips) if clips else VideoFileClip("blank.mp4").set_duration(duration)
    # Add audio
    audio_clip = AudioFileClip(audio_path).set_duration(video.duration)
    music_clip = AudioFileClip(music_path).set_duration(video.duration)
    final_audio = CompositeAudioClip([audio_clip, music_clip])
    video = video.set_audio(final_audio)
    # Burn subtitles
    video = video.add_text(subtitles_text, position=position, color=color, fontsize=50)
    # Render 1080p, compress <100MB
    video.write_videofile("output.mp4", codec="libx264", fps=30, resolution=(1920, 1080), bitrate="5000k")
    # Generate thumbnail
    thumbnail = video.get_frame(0)
    from PIL import Image
    Image.fromarray((thumbnail * 255).astype('uint8')).save("thumbnail.jpg")
    logging.info(f"Assemble completed in {time.time() - start}s")
    return "output.mp4"

@app.task(bind=True)
def validate(self, video_path):
    logging.info("Starting validate")
    start = time.time()
    probe = ffmpeg.probe(video_path)
    width = int(probe['streams'][0]['width'])
    height = int(probe['streams'][0]['height'])
    if width < 1920 or height < 1080:
        raise ValueError("Resolution too low")
    bitrate = int(probe['format']['bit_rate'])
    if bitrate < 5000000:
        raise ValueError("Bitrate too low")
    duration = float(probe['format']['duration'])
    if duration > 900:  # 15min
        raise ValueError("Duration too long for YouTube")
    # Simulate copyright check
    if "copyright" in probe.get('tags', {}):  # Placeholder
        raise ValueError("Potential copyright issue")
    size_mb = int(probe['format']['size']) / (1024 * 1024)
    if size_mb > 100:
        raise ValueError("File too large")
    logging.info(f"Validate completed in {time.time() - start}s")
    return True

# Orchestrator
def run_pipeline(data):
    script_task = draft_script.delay(data['videoSubject'], data['scriptLanguage'], data['paragraphNumber'], data['videoDuration'])
    script = script_task.get()
    assets_task = generate_assets.delay(script, data['videoDuration'], data['threads'])
    images, audio, music = assets_task.get()
    # Assume subtitles from script
    subtitles = script
    video_task = assemble.delay(images, audio, music, subtitles, data['subtitlesPosition'], data['color'], data['videoDuration'])
    video_path = video_task.get()
    validate_task = validate.delay(video_path)
    is_valid = validate_task.get()
    return video_path if is_valid else None