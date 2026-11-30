"""Chuẩn bị lời đọc theo kịch bản và lấy mốc từ từ Edge TTS của LMG Studio."""

import json
from pathlib import Path
import re
import sys
import tempfile
import wave

from edge_tts.exceptions import NoAudioReceived

PROJECT = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT.parents[2] / "studio"))
import lmg


def voice_by_sentence(text, config, destination):
    """Ghép các câu nếu Edge TTS không trả âm thanh cho cả cảnh trong một lần."""
    parts = re.split(r"(?<=[.!?])\s+", text)
    if len(parts) < 2:
        raise RuntimeError("Giọng đọc không khả dụng cho câu này.")
    words = []
    offset = 0
    sample_rate = 24000
    with tempfile.TemporaryDirectory(prefix="voice_", dir=destination.parent) as temp:
        with wave.open(str(destination), "wb") as output:
            output.setparams((1, 2, sample_rate, 0, "NONE", "not compressed"))
            for number, sentence in enumerate(parts, 1):
                spoken = Path(temp) / f"{number}.mp3"
                boundaries = lmg.tts(sentence, config["voice"], config["rate"], spoken, retries=6)
                pcm = Path(temp) / f"{number}.wav"
                lmg.run(["ffmpeg", "-v", "error", "-y", "-i", str(spoken), "-ar", str(sample_rate),
                         "-ac", "1", "-c:a", "pcm_s16le", str(pcm)])
                with wave.open(str(pcm), "rb") as source:
                    frames = source.getnframes()
                    output.writeframes(source.readframes(frames))
                words.extend((offset / sample_rate + start, offset / sample_rate + end, word)
                             for start, end, word in boundaries)
                offset += frames
    return words


def prepare_voice(manifest):
    config = lmg.load_config()
    voice_dir = PROJECT / "giong_doc"
    voice_dir.mkdir(exist_ok=True)
    output = []
    for index, scene in enumerate(manifest["scenes"], start=1):
        path = voice_dir / f"{index:02}.mp3"
        fallback = path.with_suffix(".wav")
        words_path = path.with_suffix(".json")
        if fallback.is_file() and words_path.is_file() and fallback.stat().st_size > 44 and not path.exists():
            path = fallback
            words = json.loads(words_path.read_text(encoding="utf-8"))
        else:
            try:
                words = lmg.tts(scene["voice"], config["voice"], config["rate"], path, retries=2)
            except NoAudioReceived:
                print(f"Chuẩn bị cảnh {index} theo từng câu.", flush=True)
                path.unlink(missing_ok=True)
                path = fallback
                words_path.unlink(missing_ok=True)
                words = voice_by_sentence(scene["voice"], config, path)
        if not words:
            raise RuntimeError(f"Thiếu mốc lời đọc tại cảnh {index}.")
        words_path.write_text(json.dumps(words, ensure_ascii=False), encoding="utf-8")
        duration = lmg.probe_duration(path)
        print(f"Cảnh {index}: {duration:.2f} giây lời đọc", flush=True)
        output.append((path, words, duration))
    return output


if __name__ == "__main__":
    brief = json.loads((PROJECT / "kich_ban.json").read_text(encoding="utf-8"))
    prepare_voice(brief)
