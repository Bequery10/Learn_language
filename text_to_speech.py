import os
import shutil
import subprocess
import tempfile
import threading
import wave
import pwd

_playback_lock = threading.Lock()
_current_playback_process = None
_playback_id = 0


def _get_linux_player():
    for player in ("aplay", "paplay", "pw-play", "ffplay"):
        if shutil.which(player):
            if player == "ffplay":
                return [player, "-nodisp", "-autoexit", "-loglevel", "quiet"]
            return [player]
    raise RuntimeError(
        "No supported audio player found (install alsa-utils, pulseaudio-utils, or pipewire)."
    )


def stop():
    global _current_playback_process
    with _playback_lock:
        if _current_playback_process and _current_playback_process.poll() is None:
            _current_playback_process.terminate()
            _current_playback_process = None


def play(text, voice):
    global _playback_id, _current_playback_process

    # 1. Stop any currently playing audio and claim a new playback ID

    with _playback_lock:
        _playback_id += 1
        my_id = _playback_id
        if _current_playback_process and _current_playback_process.poll() is None:
            _current_playback_process.terminate()
            _current_playback_process = None

    # 2. Synthesize the new audio file
    try:
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = tmp.name

        with wave.open(tmp_path, "wb") as wav_file:
            voice.synthesize_wav(text, wav_file)
    except Exception as e:
        print(f"[ERROR] Synthesis failed: {e}")
        return

    # 3. Play in background thread
    def play_audio():

        global _current_playback_process
        proc = None

        try:
            cmd = _get_linux_player() + [tmp_path]

            sudo_user = os.environ.get("SUDO_USER")
            env = os.environ.copy()
            if sudo_user:
                pw_record = pwd.getpwnam(sudo_user)
                uid = pw_record.pw_uid
                runtime_dir = f"/run/user/{uid}"

                # Ensure normal user can read the root-created temp wav file
                os.chmod(tmp_path, 0o644)

                cmd = [
                    "sudo",
                    "-u",
                    sudo_user,
                    "env",
                    f"XDG_RUNTIME_DIR={runtime_dir}",
                    f"DBUS_SESSION_BUS_ADDRESS=unix:path={runtime_dir}/bus",
                    *cmd,
                ]

                with _playback_lock:
                    # If another play() call happened while we were synthesizing, abort
                    if my_id != _playback_id:
                        return

                    proc = subprocess.Popen(
                        cmd,
                        stdout=subprocess.PIPE,
                        stderr=subprocess.PIPE,
                    )
                    _current_playback_process = proc

                proc.wait()
                stdout, stderr = proc.communicate()

        except Exception as e:
            print(f"[ERROR] Playback failed: {e}")
        finally:
            with _playback_lock:
                if _current_playback_process is proc:
                    _current_playback_process = None
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

    thread = threading.Thread(target=play_audio, daemon=True)

    thread.start()
