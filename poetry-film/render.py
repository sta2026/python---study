import argparse
import os
import shutil
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from functools import cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from scenes import DURATIONS, FPS, H, RANDOM, SCENES, VIGNETTE, W, ease

# Text, centered x, baseline y, fade-in start, fade-out end, dark text.
CAPTIONS = {
    0: [("우뚝 솟아있는 성냥갑 한가운데", 720, 930, 2.0, 7.6, False)],
    1: [("잿빛 백사에 감기듯 조여만 가는 숨통", 720, 985, 1.4, 5.7, False)],
    2: [("안락과 고통이 무슨 차이지", 720, 925, 1.0, 7.6, False),
        ("시시한 규정에 대한 고민에 빠져갈 때 즈음", 720, 993, 3.4, 7.6, False)],
    3: [("희롱하듯 나에게 보여주는 잿빛 머리", 720, 170, 2.6, 6.7, False)],
    5: [("때 묻지 않은 하늘을 자각시켜준 그 자비로움", 720, 720, 4.0, 9.5, True)],
    6: [("녹아내리는 감사함에 나의 눈빛도 흘러만간다.", 720, 955, 1.0, 5.6, False)],
    7: [("목을 조여 가던 압박은", 720, 925, 1.0, 6.6, False),
        ("따뜻하게 매만지는 손길처럼", 720, 993, 2.8, 6.6, False)],
    8: [("빠르게 올라가는 손길과", 720, 930, 1.0, 5.7, False)],
    9: [("점점 더 흘러만가는 눈빛에", 720, 950, 1.0, 5.8, False)],
    11: [("나 또한 잿빛 옥상이 되어버렸다.", 720, 290, 3.0, 10.4, True)],
}
START_FRAMES = tuple(sum(DURATIONS[:i]) * FPS for i in range(len(DURATIONS)))
STILL_TIMES = (7, 5, 5, 5, 4.6, 6, 4, 4.3, 4, 3, 3, 5)


def find_font():
    windows = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    linux = Path("/usr/share/fonts/opentype/noto")
    candidates = (
        windows / "NotoSerifKR-VF.ttf",
        linux / "NotoSerifCJK-Light.ttc",
        linux / "NotoSerifCJK-Regular.ttc",
        windows / "batang.ttc",
        Path("/System/Library/Fonts/AppleMyungjo.ttf"),
    )
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    raise ValueError("한글 명조 글꼴을 찾을 수 없습니다. --font로 글꼴 파일을 지정하세요.")


@cache
def caption_font(path):
    if path.suffix.lower() == ".ttc" and "CJK" in path.name:
        for index in range(10):
            try:
                font = ImageFont.truetype(str(path), 44, index=index)
            except OSError:
                break
            if font.getname()[0].endswith(" KR"):
                return font
        raise ValueError(f"글꼴 파일에서 한국어 서체를 찾을 수 없습니다. {path}")
    font = ImageFont.truetype(str(path), 44)
    if "NotoSerifKR-VF" in path.stem:
        font.set_variation_by_name("Light")
    return font


@cache
def caption_sprite(text, dark, font_path):
    font = caption_font(font_path)
    spacing = 2.0
    widths = [font.getlength(char) for char in text]
    width = int(sum(widths) + spacing * (len(text) - 1)) + 80
    glyphs = Image.new("L", (width, 110))
    draw = ImageDraw.Draw(glyphs)
    x = 40.0
    for char, advance in zip(text, widths):
        draw.text((x, 74), char, font=font, fill=255, anchor="ls")
        x += advance + spacing
    alpha = np.asarray(glyphs, dtype=np.float32)[..., None] / 255
    shadow = None if dark else glyphs.filter(ImageFilter.GaussianBlur(7))
    if shadow is not None:
        shadow = np.clip(np.asarray(shadow, dtype=np.float32)[..., None] * (2.1 / 255), 0, .75)
    return alpha, shadow


def add_captions(frame, shot, t, font_path):
    for text, x, y, start, end, dark in CAPTIONS.get(shot, ()):
        opacity = ease(start, start + .9, t) * (1 - ease(end - .7, end, t))
        if opacity <= 0:
            continue
        glyph, shadow = caption_sprite(text, dark, font_path)
        height, width = glyph.shape[:2]
        left, top = int(x - width / 2), y - 70
        roi = frame[top:top + height, left:left + width]
        if shadow is not None:
            roi *= 1 - shadow * opacity * .9
        ink = np.array((30, 42, 52) if dark else (236, 234, 229), dtype=np.float32)
        roi += (ink - roi) * glyph * (opacity * .96)


@cache
def grain(index):
    noise = RANDOM(100 + index).randn(H, W).astype(np.float32)
    return (cv2.GaussianBlur(noise, (0, 0), .65) * 4.2)[..., None]


def frame_at(shot, frame_number, font_path):
    t = frame_number / FPS
    frame = SCENES[shot](t)
    if shot != 5:
        frame = frame * VIGNETTE
    if shot in (10, 11):
        blend = ease(0, 1.4 if shot == 11 else .8, t)
        if blend < 1:
            previous = SCENES[shot - 1](DURATIONS[shot - 1] + t)
            frame = previous * VIGNETTE * (1 - blend) + frame * blend
    frame = 8 + frame * (244 / 255)
    add_captions(frame, shot, t, font_path)
    index = START_FRAMES[shot] + frame_number
    noise = grain(index % 11)
    if (index // 11) % 2:
        noise = noise[::-1, ::-1]
    frame += noise * (.55 if shot == 5 else 1)
    if shot == 0:
        frame *= ease(0, 1.8, t)
    if shot == 11:
        frame *= 1 - ease(10.4, 11.8, t)
    return np.clip(frame, 0, 255).astype(np.uint8)


def make_stills(stills_dir, font_path):
    stills_dir.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (1440, 1440))
    for shot, t in enumerate(STILL_TIMES):
        image = Image.fromarray(frame_at(shot, round(t * FPS), font_path))
        image.save(stills_dir / f"shot-{shot + 1:02d}.png")
        thumbnail = image.resize((480, 360), Image.Resampling.LANCZOS)
        sheet.paste(thumbnail, ((shot % 3) * 480, (shot // 3) * 360))
    sheet.save(stills_dir / "contact-sheet.png")


def ffmpeg_path(override):
    if override:
        return override
    if binary := shutil.which("ffmpeg"):
        return binary
    from imageio_ffmpeg import get_ffmpeg_exe

    return get_ffmpeg_exe()


def render_shot(shot, directory, font_path, ffmpeg):
    segment = directory / f"shot-{shot + 1:02d}.mp4"
    args = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", f"{W}x{H}",
        "-framerate", str(FPS), "-i", "pipe:0",
        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-threads", "1",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-an", str(segment),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        try:
            for n in range(DURATIONS[shot] * FPS):
                encoder.stdin.write(frame_at(shot, n, font_path).tobytes())
            encoder.stdin.close()
        except BaseException:
            encoder.kill()
            raise
        if encoder.wait():
            raise RuntimeError(f"FFmpeg 장면 {shot + 1:02d} 인코딩 실패")
    return segment


def make_film(output, font_path, ffmpeg, workers):
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="poetry-render-", dir=output.parent) as scratch:
        directory = Path(scratch)
        segments = [None] * len(DURATIONS)
        with ProcessPoolExecutor(max_workers=workers) as pool:
            futures = {
                pool.submit(render_shot, shot, directory, font_path, ffmpeg): shot
                for shot in range(len(segments))
            }
            for future in as_completed(futures):
                shot = futures[future]
                segments[shot] = future.result()
                print(f"{shot + 1:02d}/{len(segments)} 장면 완료", flush=True)
        manifest = directory / "concat.txt"
        manifest.write_text("".join(f"file {path.name}\n" for path in segments), encoding="ascii")
        staged = directory / "film.mp4"
        subprocess.run(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-i", str(manifest),
             "-c", "copy", "-movflags", "+faststart", str(staged)],
            check=True,
        )
        staged.replace(output)


def main():
    parser = argparse.ArgumentParser(description="12개 장면으로 구성된 한글 영상시를 렌더링합니다.")
    parser.add_argument("--output", type=Path, default=Path("잿빛 옥상.mp4"))
    parser.add_argument("--stills", type=Path, help="지정한 폴더에 스틸컷과 장면 모아보기만 저장합니다.")
    parser.add_argument("--font", type=Path, help="한국어 명조 TTF 또는 TTC 파일")
    parser.add_argument("--ffmpeg", help="FFmpeg 실행 파일 경로")
    parser.add_argument("--workers", type=int, default=2, choices=range(1, 7), metavar="1–6")
    args = parser.parse_args()

    path = (args.font or find_font()).resolve()
    caption_font(path)
    if args.stills:
        make_stills(args.stills.resolve(), path)
    else:
        make_film(args.output.resolve(), path, ffmpeg_path(args.ffmpeg), args.workers)


if __name__ == "__main__":
    main()
