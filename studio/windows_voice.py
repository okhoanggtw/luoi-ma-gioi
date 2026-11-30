"""Giọng tiếng Việt cục bộ cho chế độ dự phòng của demo Windows."""

import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

from lmg import probe_duration, run


SYNTHESIZE = r"""
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Media.SpeechSynthesis.SpeechSynthesizer, Windows.Media.SpeechSynthesis, ContentType=WindowsRuntime]
$null = [Windows.Media.SpeechSynthesis.SpeechSynthesisStream, Windows.Media.SpeechSynthesis, ContentType=WindowsRuntime]
$voice = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::AllVoices |
    Where-Object { $_.Language -eq 'vi-VN' -and $_.DisplayName -eq 'Microsoft An' } |
    Select-Object -First 1
if ($null -eq $voice) { throw 'Microsoft An is not installed.' }

$synth = [Windows.Media.SpeechSynthesis.SpeechSynthesizer]::new()
try {
    $synth.Voice = $voice
    $synth.Options.SpeakingRate = 1 + [double]$env:LMG_LOCAL_SPEECH_RATE / 100
    $asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() |
        Where-Object { $_.Name -eq 'AsTask' -and $_.IsGenericMethod -and $_.GetParameters().Count -eq 1 } |
        Select-Object -First 1
    $operation = $synth.SynthesizeTextToStreamAsync($env:LMG_LOCAL_SPEECH_TEXT)
    $task = $asTask.MakeGenericMethod([Windows.Media.SpeechSynthesis.SpeechSynthesisStream]).Invoke($null, @($operation))
    $stream = $task.GetAwaiter().GetResult()
    try {
        $inputStream = [System.IO.WindowsRuntimeStreamExtensions]::AsStreamForRead($stream.GetInputStreamAt(0))
        try {
            $file = [System.IO.File]::Create($env:LMG_LOCAL_SPEECH_WAV)
            try { $inputStream.CopyTo($file) } finally { $file.Dispose() }
        } finally { $inputStream.Dispose() }
    } finally { $stream.Dispose() }
} finally { $synth.Dispose() }
"""


def narrate(text, _configured_voice, rate, mp3_path):
    if os.name != "nt":
        raise RuntimeError("Giọng Microsoft An dự phòng cần Windows.")
    powershell = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    with TemporaryDirectory(dir=mp3_path.parent) as folder:
        wav = Path(folder) / "voice.wav"
        env = {
            **os.environ,
            "LMG_LOCAL_SPEECH_TEXT": text,
            "LMG_LOCAL_SPEECH_RATE": rate.rstrip("%"),
            "LMG_LOCAL_SPEECH_WAV": str(wav.resolve()),
        }
        try:
            result = subprocess.run(
                [str(powershell), "-NoProfile", "-NonInteractive", "-Command", SYNTHESIZE],
                env=env, capture_output=True, text=True, errors="replace", timeout=12,
                creationflags=subprocess.CREATE_NO_WINDOW,
            )
        except subprocess.TimeoutExpired as exc:
            raise RuntimeError("Giọng Microsoft An chưa phản hồi.") from exc
        if result.returncode or not wav.is_file():
            detail = result.stderr.strip().splitlines()
            reason = f" {detail[0]}" if detail else ""
            raise RuntimeError(f"Không tạo được audio bằng Microsoft An.{reason}")
        run(["ffmpeg", "-y", "-i", str(wav), "-c:a", "libmp3lame", "-q:a", "3", str(mp3_path)])

    # Windows cung cấp audio. Nếu kịch bản bật phụ đề, chia thời gian ước lượng theo độ dài từ.
    tokens = text.split()
    unit = probe_duration(mp3_path) / sum(len(word) + 1 for word in tokens) if tokens else 0
    start = 0.0
    timings = []
    for word in tokens:
        end = start + (len(word) + 1) * unit
        timings.append((start, end, word))
        start = end
    return timings
