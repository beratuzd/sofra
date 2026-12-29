"""Reading a step aloud with the voices that come with the computer."""
from __future__ import annotations

import base64
import re
import shutil
import subprocess
import sys

_LOCALES = {"tr": "tr-TR", "en": "en-US", "de": "de-DE", "fr": "fr-FR", "es": "es-ES"}
# The text comes in through standard input, never as part of the command.
_WINDOWS = """
[Console]::InputEncoding = [Text.Encoding]::UTF8
$text = [Console]::In.ReadToEnd()
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$own = $voice.GetInstalledVoices() | Where-Object { $_.Enabled -and $_.VoiceInfo.Culture.Name -like 'LANG*' }
if ($own) { $voice.SelectVoice(@($own)[0].VoiceInfo.Name) }
$voice.Speak($text)
"""


def command(language: str) -> list[str] | None:
    if sys.platform == "win32":
        script = _WINDOWS.replace("LANG", language if language in _LOCALES else "en")
        return ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand",
                base64.b64encode(script.encode("utf-16-le")).decode("ascii")]
    if sys.platform == "darwin":
        return ["say", *_mac_voice(language)]
    program = shutil.which("espeak-ng") or shutil.which("espeak")
    return [program, "-v", language, "--stdin"] if program else None


def _mac_voice(language: str) -> list[str]:
    try:
        rows = subprocess.run(["say", "-v", "?"], capture_output=True, text=True, timeout=5).stdout
    except (OSError, subprocess.SubprocessError):
        return []
    for row in rows.splitlines():
        match = re.match(r"(.+?)\s+([a-z]{2})_[A-Z]{2}\s+#", row)
        if match and match[2] == language:
            return ["-v", match[1]]
    return []


class Speaker:
    def __init__(self):
        self.running: subprocess.Popen | None = None

    def say(self, text: str, language: str) -> bool:
        """Start reading; what was being read stops. False when the computer has no voice."""
        self.stop()
        order = command(language)
        if not order:
            return False
        try:
            self.running = subprocess.Popen(
                order, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            self.running.stdin.write(text.encode("utf-8"))
            self.running.stdin.close()
        except OSError:
            self.running = None
            return False
        return True

    def stop(self) -> None:
        if self.running:
            if self.running.poll() is None:
                self.running.terminate()
            self.running.wait()
            self.running = None
