"""Dựng ba cảnh minh họa của LMG-DEMO-01 với lõi âm thanh LMG Studio."""

import argparse
from array import array
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import tempfile
import wave

from PIL import Image, ImageDraw

from giong_doc import PROJECT, lmg, prepare_voice


WIDTH, HEIGHT, FPS = lmg.W, lmg.H, lmg.FPS
GREEN, DEEP, PAPER = "#203C36", "#122922", "#F5EDDA"
GOLD, SAGE, RED = "#FABE6C", "#C7DBC1", "#A94433"
INK, LINES = "#23332C", "#CEC3A7"

PHRASES = [
    ["Mở vở, lại lướt?", "Thử cách này trong ba phút."],
    ["Hẹn giờ ba phút.", "Úp điện thoại xuống,", "khép vở lại và viết", "ba từ khóa bạn còn nhớ."],
    ["Mở vở kiểm tra xem", "mình quên chỗ nào.", "Khoanh lại để biết",
     "cần ôn gì tiếp.", "Tối nay bạn thử với môn nào?"],
]


@lru_cache(maxsize=32)
def font(weight, size):
    return lmg.font(weight, size)


def label(draw, position, text, size, color, weight="Bold", anchor=None, spacing=5):
    draw.multiline_text(position, text, fill=color, font=font(weight, size), anchor=anchor, spacing=spacing)


def star(draw, x, y, scale, color):
    draw.polygon([(x, y - scale), (x + scale // 4, y - scale // 4), (x + scale, y),
                  (x + scale // 4, y + scale // 4), (x, y + scale),
                  (x - scale // 4, y + scale // 4), (x - scale, y),
                  (x - scale // 4, y - scale // 4)], fill=color)


def surface(dark, mint=False):
    color = DEEP if dark else (SAGE if mint else PAPER)
    image = Image.new("RGB", (WIDTH, HEIGHT), color)
    draw = ImageDraw.Draw(image)
    grid = "#1A342B" if dark else ("#BBCFB4" if mint else "#ECE3CC")
    for line in range(0, HEIGHT, 64):
        draw.line((0, line, WIDTH, line), fill=grid, width=2)
    for line in range(0, WIDTH, 64):
        draw.line((line, 0, line, HEIGHT), fill=grid, width=2)
    label(draw, (86, 160), "LƯỜI MÀ GIỎI", 35, GOLD if dark else GREEN, "ExtraBold")
    return image, draw


def notebook(draw, x, y, checked=False):
    spine = x + 375
    draw.rounded_rectangle((x + 12, y + 26, x + 775, y + 456), 46, fill="#15382D")
    draw.rounded_rectangle((x - 6, y + 2, x + 760, y + 442), 42, fill="#A95B43")
    draw.rounded_rectangle((x, y - 8, x + 750, y + 415), 36, fill="#FFF7E6")
    draw.polygon([(spine - 14, y), (spine, y + 12), (spine + 14, y),
                  (spine + 11, y + 405), (spine, y + 418), (spine - 11, y + 405)], fill="#DFD2B8")
    for yy in range(y + 110, y + 355, 58):
        draw.line((x + 57, yy, spine - 58, yy), fill=LINES, width=4)
        draw.line((spine + 54, yy, x + 702, yy), fill=LINES, width=4)
    if checked:
        for index in (0, 1, 3):
            yy = y + 93 + index * 64
            draw.line((spine + 52, yy, spine + 74, yy + 20, spine + 110, yy - 17), fill=GREEN, width=9)
        draw.arc((spine + 32, y + 181, x + 711, y + 265), 10, 350, fill=RED, width=10)
        draw.line((x + 675, y + 251, x + 720, y + 300), fill=RED, width=8)
    else:
        draw.line((x + 60, y + 67, x + 245, y + 67), fill="#BD6E51", width=9)
        draw.line((spine + 55, y + 67, spine + 220, y + 67), fill="#71897B", width=9)


def phone(draw, x, y, state):
    draw.rounded_rectangle((x + 13, y + 18, x + 273, y + 457), 52, fill="#132C24")
    draw.rounded_rectangle((x, y, x + 260, y + 437), 48, fill="#303F37")
    if state == "down":
        draw.rounded_rectangle((x + 9, y + 9, x + 251, y + 428), 42, fill="#4E6B60")
        draw.rounded_rectangle((x + 27, y + 30, x + 101, y + 103), 17, fill=DEEP)
        for dx, dy in ((47, 49), (77, 77)):
            draw.ellipse((x + dx - 11, y + dy - 11, x + dx + 11, y + dy + 11), fill="#7E9A8F")
        return
    draw.rounded_rectangle((x + 14, y + 14, x + 246, y + 423), 36, fill="#FDF6DC")
    draw.rounded_rectangle((x + 86, y + 22, x + 174, y + 40), 9, fill=INK)
    if state == "timer":
        draw.ellipse((x + 40, y + 112, x + 220, y + 292), outline="#D5A063", width=10)
        label(draw, (x + 130, y + 202), "03:00", 54, GREEN, anchor="mm")
    else:
        for offset in (0, 112):
            draw.rounded_rectangle((x + 40, y + 102 + offset, x + 218, y + 188 + offset),
                                   18, fill="#E2EADF" if offset else GOLD)
            draw.ellipse((x + 56, y + 126 + offset, x + 81, y + 151 + offset), fill="#31564B")
            draw.line((x + 100, y + 138 + offset, x + 187, y + 138 + offset), fill="#48685B", width=7)


def keywords(draw, count):
    x, y = 138, 982
    draw.rounded_rectangle((x + 11, y + 17, x + 765, y + 406), 35, fill="#BDAC8D")
    draw.rounded_rectangle((x, y, x + 754, y + 387), 35, fill="#FFFAEC")
    for i in range(3):
        yy = y + 86 + i * 108
        draw.ellipse((x + 67, yy - 31, x + 129, yy + 31), fill=GOLD if i < count else "#EBE1C9")
        label(draw, (x + 98, yy), str(i + 1), 36, GREEN, anchor="mm")
        draw.line((x + 166, yy + 13, x + 666, yy + 13), fill=LINES, width=4)
        if i < count:
            draw.line((x + 173, yy - 2, x + 411 + i * 32, yy - 2), fill=GREEN, width=9)


def pencil(draw, x, y):
    draw.line((x, y, x + 255, y - 170), fill=RED, width=26)
    draw.line((x + 14, y - 9, x + 242, y - 161), fill="#DC856E", width=7)
    draw.polygon([(x - 8, y + 8), (x + 4, y - 12), (x + 19, y + 3), (x - 25, y + 19)], fill=INK)


@lru_cache(maxsize=12)
def art(scene, phase):
    dark = scene == 0
    image, draw = surface(dark, mint=scene == 2)
    if scene == 0:
        label(draw, (83, 323), "Mở vở,", 122, "#FFF5DA", "Black")
        label(draw, (79, 470), "lại lướt?", 141, GOLD, "Black")
        notebook(draw, 100, 912)
        phone(draw, 632, 788 if phase == 0 else 756, "notification")
        star(draw, 924, 750, 44 if phase else 35, GOLD)
        star(draw, 592, 815, 22, "#98B9A3")
    elif scene == 1:
        label(draw, (84, 330), "Nhớ 3\ntừ khóa", 137, GREEN, "Black", spacing=-9)
        phone(draw, 145 if phase == 0 else 589, 660 if phase == 0 else 576,
              "timer" if phase == 0 else "down")
        if phase == 0:
            star(draw, 551, 763, 44, "#C77D52")
        keywords(draw, max(0, phase - 1))
    else:
        heading = "Bạn thử với\nmôn nào?" if phase == 3 else "Khoanh\nchỗ quên."
        label(draw, (84, 329), heading, 110 if phase == 3 else 125, GREEN, "Black", spacing=-4)
        notebook(draw, 124, 850, checked=phase > 0)
        pencil(draw, 658, 1255 if phase < 2 else 1235)
        if phase > 0:
            star(draw, 913, 800, 37, RED)
    return image


@lru_cache(maxsize=36)
def draw_frame(scene, phase, caption):
    image = art(scene, phase).copy()
    if caption:
        draw = ImageDraw.Draw(image)
        fnt = font("SemiBold", 60)
        lines = lmg.wrap(draw, caption, fnt, 730)
        if len(lines) == 2 and len(lines[-1].split()) == 1:
            words = caption.split()
            choices = [(" ".join(words[:i]), " ".join(words[i:])) for i in range(2, len(words) - 1)]
            if choices:
                lines = min(choices, key=lambda pair: max(draw.textlength(line, font=fnt) for line in pair))
        width = max(draw.textlength(line, font=fnt) for line in lines)
        height = len(lines) * 75
        x, y = 518, 1465
        draw.rounded_rectangle((x - width / 2 - 35, y - 22, x + width / 2 + 35, y + height + 21),
                               27, fill=DEEP)
        for row, line in enumerate(lines):
            label(draw, (x, y + row * 75), line, 60, "#FFF9EA", "SemiBold", anchor="mt")
    return image.tobytes()


def timed_phrases(scene, words, duration):
    phrases = PHRASES[scene]
    if len(" ".join(phrases).split()) != len(words):
        text = " ".join(phrases)
        return [(start, end + 0.16, phrase) for start, end, phrase in lmg.group_words(words, text, max_chars=29)]
    cues, index = [], 0
    for phrase in phrases:
        length = len(phrase.split())
        start = words[index][0]
        end = words[index + length - 1][1] + 0.16
        index += length
        cues.append((start, min(end, duration), phrase))
    return [(start, min(end, cues[i + 1][0]) if i + 1 < len(cues) else end, phrase)
            for i, (start, end, phrase) in enumerate(cues)]


def visual_phase(scene, t, cues):
    if scene == 0:
        return int(t > 0.70)
    if scene == 1:
        if t < cues[1][0]:
            return 0
        reveal = cues[-1][0]
        return 1 if t < reveal else min(4, 2 + int((t - reveal) / 0.90))
    if t >= cues[-1][1] + 0.20:
        return 3
    return int(t >= cues[2][0]) + int(t >= cues[-1][0])


def render_scene(work, index, step, voice, cues):
    path, _, voice_length = voice
    duration = step["end"] - step["start"]
    if voice_length > duration + 0.01:
        raise RuntimeError(f"Cảnh {index + 1} có lời đọc {voice_length:.2f} giây, vượt khung {duration} giây.")
    destination = work / f"canh-{index + 1:02}.mp4"
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y",
               "-f", "rawvideo", "-pix_fmt", "rgb24", "-video_size", f"{WIDTH}x{HEIGHT}",
               "-framerate", str(FPS), "-i", "pipe:0", "-i", str(path),
               "-map", "0:v", "-map", "1:a", "-vf", "setsar=1",
               "-t", str(duration), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
               "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709",
               "-color_trc", "bt709", "-c:a", "aac", "-ar", "48000", "-ac", "2",
               "-af", "apad", "-b:a", "160k", str(destination)]
    with (work / f"canh-{index + 1:02}.log").open("wb") as log:
        with subprocess.Popen(command, stdin=subprocess.PIPE, stderr=log) as ffmpeg:
            try:
                for frame in range(duration * FPS):
                    t = frame / FPS
                    on_screen = next((text for start, end, text in cues if start <= t < end), "")
                    if index == 0 and on_screen == PHRASES[0][0]:
                        on_screen = ""
                    ffmpeg.stdin.write(draw_frame(index, visual_phase(index, t, cues), on_screen))
            finally:
                ffmpeg.stdin.close()
            if ffmpeg.wait():
                raise RuntimeError(f"FFmpeg không dựng được cảnh {index + 1}.")
    draw_frame.cache_clear()
    return destination, duration


def timestamp(seconds):
    milliseconds = round(seconds * 1000)
    whole, tail = divmod(milliseconds, 1000)
    return f"{whole // 3600:02}:{(whole // 60) % 60:02}:{whole % 60:02},{tail:03}"


def write_subtitles(destination, cues):
    blocks = [f"{n}\n{timestamp(start)} --> {timestamp(end)}\n{text}"
              for n, (start, end, text) in enumerate(cues, 1)]
    destination.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def write_music(path, duration):
    """Viết nhạc nền nhẹ cho đoạn minh họa bằng âm thanh tổng hợp tại chỗ."""
    sample_rate = 24000
    samples = array("f", [0.0]) * (duration * sample_rate)
    notes = (60, 67, 69, 64, 65, 72, 69, 67, 62, 65, 69, 65, 64, 67, 72, 67)
    for beat in range(math.ceil(duration / 0.76)):
        start = round(beat * 0.76 * sample_rate)
        pitch = notes[beat % len(notes)]
        for note, gain, delay in ((pitch, 0.12, 0), (pitch - 12, 0.065, 0.045)):
            frequency = 440 * 2 ** ((note - 69) / 12)
            shift = start + round(delay * sample_rate)
            for sample in range(min(round(1.20 * sample_rate), len(samples) - shift)):
                t = sample / sample_rate
                envelope = min(t / 0.02, 1) * math.exp(-4.1 * t) * min(1, (1.20 - t) / 0.18)
                theta = math.tau * frequency * t
                samples[shift + sample] += gain * envelope * (math.sin(theta) + 0.17 * math.sin(2 * theta))
    with wave.open(str(path), "wb") as output:
        output.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
        output.writeframes(array("h", (round(32767 * value) for value in samples)).tobytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replace", action="store_true", help="Cập nhật MP4 hiện có sau khi dựng xong")
    args = parser.parse_args()
    manifest = json.loads((PROJECT / "kich_ban.json").read_text(encoding="utf-8"))
    audio = prepare_voice(manifest)
    output = PROJECT / "out"
    output.mkdir(exist_ok=True)
    final = output / "LMG-DEMO-01.mp4"
    if final.exists() and not args.replace:
        raise FileExistsError(f"Đã có bản dựng {final}.")
    subtitles = []
    with tempfile.TemporaryDirectory(prefix="render_", dir=PROJECT) as temp:
        work = Path(temp)
        pieces = []
        for index, (scene, voice) in enumerate(zip(manifest["scenes"], audio)):
            assert " ".join(PHRASES[index]) == scene["voice"]
            cues = timed_phrases(index, voice[1], scene["end"] - scene["start"])
            subtitles.extend((scene["start"] + a, scene["start"] + b, text) for a, b, text in cues)
            print(f"Đang dựng cảnh {index + 1}", flush=True)
            pieces.append(render_scene(work, index, scene, voice, cues))
        music = work / "nhac_nen_goc.wav"
        write_music(music, manifest["scenes"][-1]["end"])
        intermediate = lmg.finish(work, 1, {"music": str(music), "music_volume": 0.16,
                                             "caption": manifest["caption"]}, pieces, work, {"keep_build": True})
        candidate = output / ".LMG-DEMO-01.part.mp4"
        lmg.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(intermediate),
                 "-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
                 "-af", "loudnorm=I=-16:TP=-1.5:LRA=7,aresample=48000", "-movflags", "+faststart",
                 str(candidate)])
        candidate.replace(final)
        (output / "caption.txt").write_text(manifest["caption"] + "\n", encoding="utf-8")
        write_subtitles(output / "phu_de.srt", subtitles)
    print(final)


if __name__ == "__main__":
    main()
