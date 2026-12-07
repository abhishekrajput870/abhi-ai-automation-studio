
import streamlit as st
from PIL import Image, ImageDraw, ImageFont
import imageio_ffmpeg
import subprocess
import tempfile
import os

W, H, FPS = 720, 1280, 12

st.set_page_config(
    page_title="Abhi AI Studio",
    page_icon="🎬",
    layout="centered"
)

def get_font(size):
    paths = [
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    ]
    for path in paths:
        if os.path.exists(path):
            return ImageFont.truetype(path, size=size)
    return ImageFont.load_default()

def wrap_text(draw, text, font, width):
    lines = []
    current = ""

    for word in text.split():
        test = (current + " " + word).strip()
        if draw.textlength(test, font=font) <= width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word

    if current:
        lines.append(current)

    return lines

def make_video(title, scenes, seconds, audio=None):
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    with tempfile.TemporaryDirectory() as folder:
        silent = os.path.join(folder, "silent.mp4")
        output = os.path.join(folder, "final.mp4")

        command = [
            ffmpeg, "-y",
            "-f", "rawvideo",
            "-vcodec", "rawvideo",
            "-pix_fmt", "rgb24",
            "-s", f"{W}x{H}",
            "-r", str(FPS),
            "-i", "-",
            "-an",
            "-c:v", "libx264",
            "-preset", "ultrafast",
            "-crf", "28",
            "-pix_fmt", "yuv420p",
            silent
        ]

        process = subprocess.Popen(
            command,
            stdin=subprocess.PIPE,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

        title_font = get_font(48)
        scene_font = get_font(48)
        small_font = get_font(25)

        bg = Image.new("RGB", (W, H))
        draw = ImageDraw.Draw(bg)

        for y in range(H):
            shade = int(18 + 35 * y / H)
            draw.line(
                (0, y, W, y),
                fill=(10, shade, 65)
            )

        total = len(scenes) * seconds * FPS
        progress = st.progress(0)

        for index, scene in enumerate(scenes):
            for frame_no in range(seconds * FPS):
                frame = bg.copy()
                d = ImageDraw.Draw(frame, "RGBA")

                d.ellipse(
                    (490, 100 + frame_no % 150,
                     650, 260 + frame_no % 150),
                    fill=(50, 100, 220, 65)
                )

                d.rounded_rectangle(
                    (45, 330, 675, 960),
                    radius=35,
                    fill=(15, 20, 48, 230),
                    outline=(100, 150, 255, 150),
                    width=3
                )

                d.text(
                    (W // 2, 140),
                    "ABHI AI STUDIO",
                    font=small_font,
                    fill="white",
                    anchor="mm"
                )

                title_lines = wrap_text(
                    d, title, title_font, 620
                )

                d.multiline_text(
                    (W // 2, 240),
                    "\n".join(title_lines),
                    font=title_font,
                    fill=(255, 220, 100),
                    anchor="mm",
                    align="center",
                    spacing=12
                )

                lines = wrap_text(
                    d, scene, scene_font, 520
                )

                d.multiline_text(
                    (W // 2, 630),
                    "\n".join(lines),
                    font=scene_font,
                    fill="white",
                    anchor="mm",
                    align="center",
                    spacing=22
                )

                d.text(
                    (W // 2, 1100),
                    f"SCENE {index + 1}/{len(scenes)}",
                    font=small_font,
                    fill="white",
                    anchor="mm"
                )

                process.stdin.write(frame.tobytes())

                done = index * seconds * FPS + frame_no + 1
                if done % FPS == 0:
                    progress.progress(done / total)

        process.stdin.close()
        process.wait()

        if process.returncode != 0:
            raise RuntimeError("FFmpeg video creation failed")

        if audio is not None:
            audio_path = os.path.join(folder, "audio")
            with open(audio_path, "wb") as f:
                f.write(audio.getbuffer())

            subprocess.run([
                ffmpeg, "-y",
                "-i", silent,
                "-i", audio_path,
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-c:v", "copy",
                "-c:a", "aac",
                "-shortest",
                output
            ], check=True, capture_output=True)
        else:
            output = silent

        with open(output, "rb") as f:
            return f.read()


st.title("🎬 Abhi AI Automation Studio")
st.caption("Your personal video creation software")

st.subheader("Create Your Video")

title = st.text_input(
    "Video Title",
    "मोबाइल की मजेदार शिकायत"
)

scene_text = st.text_area(
    "Write scenes (one scene per line)",
    "एक आदमी रात को मोबाइल चला रहा है।\n"
    "मोबाइल अचानक बोलता है, भाई मुझे आराम करने दे!\n"
    "आदमी कहता है, पहले मेरी बैटरी बचा दे!"
)

seconds = st.slider(
    "Seconds per scene",
    2, 8, 3
)

audio = st.file_uploader(
    "Upload Voice or Background Music (optional)",
    type=["mp3", "wav", "m4a"]
)

if st.button("🚀 Create MP4 Video", type="primary"):
    scenes = [
        s.strip() for s in scene_text.splitlines()
        if s.strip()
    ]

    if not title.strip() or not scenes:
        st.error("Please enter a title and scenes.")
    elif len(scenes) > 8:
        st.error("Maximum 8 scenes allowed.")
    else:
        try:
            with st.spinner("Creating your video..."):
                video = make_video(
                    title, scenes, seconds, audio
                )

            st.success("Your video is ready!")
            st.video(video)

            st.download_button(
                "⬇️ Download MP4",
                data=video,
                file_name="abhi_ai_video.mp4",
                mime="video/mp4"
            )

        except Exception as error:
            st.error(f"Video creation failed: {error}")
  
