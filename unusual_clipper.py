#!/usr/bin/env python3
"""Unusual Clipper - download the ORIGINAL clips behind a YouTube compilation.

It reads a compilation's video description (via yt-dlp, without downloading the
video itself), finds the individual source clip links (Instagram, TikTok,
YouTube Shorts, Reddit, ...), and downloads each one as a <=1080p H.264/AAC .mp4.
Clips that cannot be retrieved (deleted / private / login-gated) are skipped and
listed in failed_clips.csv.

Run it three ways:
  * Double-click UnusualClipper.exe and paste links at the prompt (easiest).
  * Put links in urls.txt next to the .exe.
  * Command line:  UnusualClipper.exe <url> [<url> ...]   or   -f urls.txt
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, TypeVar
from urllib.parse import parse_qs, urlparse

__version__ = "2.0.0"
APP_NAME = "UnusualClipper"

T = TypeVar("T")

IS_FROZEN = bool(getattr(sys, "frozen", False))
APP_DIR = Path(sys.executable).resolve().parent if IS_FROZEN else Path(__file__).resolve().parent
DEFAULT_OUTPUT_DIR = Path.home() / "Downloads" / "UnusualClipper Output"
CONFIG_PATH = Path(os.environ.get("APPDATA") or Path.home()) / APP_NAME / "config.json"

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
logger = logging.getLogger("unusual_clipper")


def configure_console() -> None:
    """Never crash on emoji / odd characters when printing to a Windows console."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")  # type: ignore[union-attr]
        except (AttributeError, ValueError):
            pass


# ---------------------------------------------------------------------------
# URL Extraction & Filtering
# ---------------------------------------------------------------------------

URL_REGEX = re.compile(r"https?://[^\s<>\"'()\[\]{}]+", re.IGNORECASE)

# Domains to always ignore (social profiles, sponsors, merch, music, donations, link hubs)
EXCLUDED_DOMAINS: set[str] = {
    "patreon.com", "discord.gg", "discord.com", "discordapp.com", "twitter.com", "x.com", "t.co",
    "linktr.ee", "beacons.ai", "bio.link", "allmylinks.com", "carrd.co", "linkin.bio", "solo.to",
    "taplink.cc", "hoo.be", "milkshake.app", "spotify.com", "open.spotify.com", "music.apple.com",
    "soundcloud.com", "bandcamp.com", "epidemicsound.com", "artlist.io", "teespring.com",
    "spring.com", "shopify.com", "redbubble.com", "spreadshirt.com", "bonfire.com", "amazon.com",
    "amzn.to", "ebay.com", "etsy.com", "paypal.com", "paypal.me", "ko-fi.com", "buymeacoffee.com",
    "venmo.com", "cash.app", "gofundme.com", "merchbar.com", "bit.ly", "tinyurl.com", "goo.gl",
    "ow.ly", "forms.gle", "docs.google.com", "drive.google.com", "mailchi.mp", "substack.com",
    "threads.net", "snapchat.com", "linkedin.com", "pinterest.com", "wa.me", "t.me",
}

EXCLUDED_HOST_PREFIXES: tuple[str, ...] = ("shop.", "store.", "merch.")

# Known source clip hosts
VIDEO_CLIP_DOMAINS: set[str] = {
    "instagram.com", "instagr.am", "tiktok.com", "vm.tiktok.com", "vt.tiktok.com",
    "youtube.com", "youtu.be", "m.youtube.com", "reddit.com", "old.reddit.com", "v.redd.it",
    "redd.it", "vimeo.com", "streamable.com", "clips.twitch.tv", "twitch.tv", "imgur.com",
    "i.imgur.com", "dailymotion.com", "dai.ly", "fb.watch", "facebook.com", "coub.com",
    "medal.tv", "rumble.com", "bitchute.com", "vine.co", "gfycat.com", "redgifs.com",
}

NON_CLIP_CONTEXT_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\b(outro|intro)\s*(song|songs|music|track|theme)\b", re.IGNORECASE),
    re.compile(r"\b(background\s*music|bgm|music\s*used|song\s*used)\b", re.IGNORECASE),
    re.compile(r"\bcredit\s*overflow\b", re.IGNORECASE),
    re.compile(r"\b(patreon|discord|merch|sponsor|donate|subscribe)\b", re.IGNORECASE),
)


def _strip_host(netloc: str) -> str:
    host = netloc.lower().split(":")[0]
    if host.startswith("www."):
        host = host[4:]
    return host


def _domain_matches(host: str, domain_set: set[str]) -> bool:
    return any(host == d or host.endswith("." + d) for d in domain_set)


def _extract_youtube_id(url: str) -> str | None:
    parsed = urlparse(url)
    host = _strip_host(parsed.netloc)
    path_parts = [p for p in parsed.path.split("/") if p]
    if host == "youtu.be" and path_parts:
        return path_parts[0]
    if host in {"youtube.com", "m.youtube.com"}:
        if path_parts and path_parts[0] == "shorts" and len(path_parts) >= 2:
            return path_parts[1]
        if path_parts and path_parts[0] == "watch":
            qs = parse_qs(parsed.query)
            if "v" in qs and qs["v"]:
                return qs["v"][0]
    return None


def is_valid_source_clip_url(url: str, compilation_video_id: str | None = None) -> bool:
    """Return True if *url* looks like an individual source clip rather than a social/promo link."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return False

    host = _strip_host(parsed.netloc)
    path = parsed.path.rstrip("/")
    path_lower = path.lower()
    query_lower = parsed.query.lower()

    if _domain_matches(host, EXCLUDED_DOMAINS):
        return False
    if any(host.startswith(prefix) for prefix in EXCLUDED_HOST_PREFIXES):
        return False
    if "merch" in host:
        return False
    if not _domain_matches(host, VIDEO_CLIP_DOMAINS):
        return False

    if host in {"youtube.com", "m.youtube.com", "youtu.be"}:
        if "sub_confirmation=1" in query_lower:
            return False
        yt_id = _extract_youtube_id(url)
        if not yt_id:
            return False
        if compilation_video_id and yt_id == compilation_video_id:
            return False
        return True

    if host in {"instagram.com", "instagr.am"}:
        return any(seg in path_lower for seg in ("/reel/", "/reels/", "/p/", "/tv/"))
    if host == "tiktok.com":
        return "/video/" in path_lower or "/t/" in path_lower
    if host in {"vm.tiktok.com", "vt.tiktok.com"}:
        return bool(path_lower)
    if host in {"reddit.com", "old.reddit.com"}:
        if "/user/" in path_lower or "/u/" in path_lower:
            return False
        return ("/r/" in path_lower and "/comments/" in path_lower) or "/s/" in path_lower
    if host in {"v.redd.it", "redd.it"}:
        return bool(path_lower)
    if host == "twitch.tv":
        return "/clip/" in path_lower
    if host == "facebook.com":
        return any(seg in path_lower for seg in ("/reel/", "/videos/", "/watch"))
    if host == "vimeo.com":
        parts = [p for p in path.split("/") if p]
        return bool(parts and parts[-1].isdigit())
    return bool(path)


def _is_non_clip_context(line: str, prev_nonempty_line: str) -> bool:
    """Return True if the line or its preceding caption marks a non-clip section."""
    line_no_urls = URL_REGEX.sub("", line).strip()
    for text in (line_no_urls, prev_nonempty_line):
        if text and any(pat.search(text) for pat in NON_CLIP_CONTEXT_PATTERNS):
            return True
    return False


def extract_source_urls(description: str, compilation_video_id: str | None = None) -> list[str]:
    """Parse a compilation's description and return deduplicated source clip URLs."""
    if not description:
        return []

    seen: set[str] = set()
    urls: list[str] = []
    prev_nonempty_line = ""

    for line in description.splitlines():
        stripped = line.strip()
        if not stripped:
            continue

        matches = list(URL_REGEX.finditer(stripped))
        if matches:
            if not _is_non_clip_context(stripped, prev_nonempty_line):
                for match in matches:
                    raw_url = match.group(0).rstrip(".,;:!?)]}>\"'")
                    if raw_url in seen:
                        continue
                    if is_valid_source_clip_url(raw_url, compilation_video_id=compilation_video_id):
                        seen.add(raw_url)
                        urls.append(raw_url)
            text_only = URL_REGEX.sub("", stripped).strip()
            if text_only:
                prev_nonempty_line = text_only
        else:
            prev_nonempty_line = stripped

    return urls


# ---------------------------------------------------------------------------
# Utilities: sanitising, retries, state, failure CSV
# ---------------------------------------------------------------------------

ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")

PERMANENT_ERROR_SUBSTRINGS: tuple[str, ...] = (
    "this content isn't available",
    "account authentication is required",
    "login required",
    "private video",
    "video unavailable",
    "requested content is not available",
    "instagram sent an empty media response",
    "http error 404",
    "http error 403",
    "has been removed",
    "account has been terminated",
)


def strip_ansi(text: str) -> str:
    return ANSI_ESCAPE_RE.sub("", text)


def is_permanent_error(exc: Exception) -> bool:
    """True if the failure is permanent/auth related and will not succeed on retry."""
    msg = strip_ansi(str(exc)).lower()
    return any(sub in msg for sub in PERMANENT_ERROR_SUBSTRINGS)


def sanitize_filename(name: str, max_len: int = 80) -> str:
    """Make a string safe to use as a Windows/POSIX folder or file name."""
    cleaned = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", name)
    cleaned = re.sub(r"\s+", "_", cleaned.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("._")
    if not cleaned:
        cleaned = "untitled"
    return cleaned[:max_len].rstrip("._")


def short_error(text: str, max_len: int = 220) -> str:
    """One-line, ANSI-free, length-limited version of an error for the console."""
    one_line = " ".join(strip_ansi(str(text)).split())
    return one_line if len(one_line) <= max_len else one_line[: max_len - 3] + "..."


def retry_with_backoff(
    func: Callable[[], T],
    *,
    attempts: int = 3,
    base_delay: float = 2.0,
    description: str = "operation",
) -> T:
    """Run *func*, retrying transient failures with exponential backoff (permanent errors fail fast)."""
    last_exc: Exception | None = None
    for attempt in range(1, attempts + 1):
        try:
            return func()
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if is_permanent_error(exc):
                logger.error("%s: unavailable (%s)", description, short_error(str(exc)))
                raise
            if attempt < attempts:
                delay = base_delay * (2 ** (attempt - 1))
                logger.warning(
                    "%s failed (attempt %d/%d): %s - retrying in %.0fs...",
                    description, attempt, attempts, short_error(str(exc)), delay,
                )
                time.sleep(delay)
            else:
                logger.error("%s failed after %d attempts: %s", description, attempts, short_error(str(exc)))
    assert last_exc is not None
    raise last_exc


class StateManager:
    """Crash-safe atomic JSON state tracker for resume support."""

    def __init__(self, state_path: Path) -> None:
        self.state_path = state_path
        self.data: dict[str, Any] = self._load()

    def _load(self) -> dict[str, Any]:
        if not self.state_path.exists():
            return {"compilations": {}}
        try:
            with self.state_path.open("r", encoding="utf-8") as fh:
                loaded = json.load(fh)
            if isinstance(loaded, dict) and isinstance(loaded.get("compilations"), dict):
                return loaded
        except (OSError, json.JSONDecodeError) as exc:
            logger.warning("Could not read %s (%s); starting with fresh state.", self.state_path, exc)
        return {"compilations": {}}

    def save(self) -> None:
        """Atomically write state.json via a temporary file in the same directory."""
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=".state_", suffix=".tmp", dir=str(self.state_path.parent))
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as tmp_fh:
                json.dump(self.data, tmp_fh, indent=2, ensure_ascii=False)
                tmp_fh.flush()
                os.fsync(tmp_fh.fileno())
            os.replace(tmp_name, self.state_path)
        except Exception:
            if os.path.exists(tmp_name):
                try:
                    os.remove(tmp_name)
                except OSError:
                    pass
            raise

    def _comp_entry(self, video_id: str) -> dict[str, Any]:
        comps = self.data.setdefault("compilations", {})
        entry = comps.setdefault(video_id, {})
        entry.setdefault("source_clips", {})
        return entry

    def is_source_clip_done(self, video_id: str, clip_url: str) -> bool:
        out_path = self._comp_entry(video_id)["source_clips"].get(clip_url)
        return bool(out_path and Path(out_path).is_file() and Path(out_path).stat().st_size > 0)

    def mark_source_clip_done(self, video_id: str, clip_url: str, output_path: Path) -> None:
        self._comp_entry(video_id)["source_clips"][clip_url] = str(output_path)
        self.save()


class FailureLogger:
    """Appends unrecoverable failures to failed_clips.csv."""

    HEADER = ["Compilation", "URL", "Stage", "Error"]

    def __init__(self, csv_path: Path) -> None:
        self.csv_path = csv_path

    def log(self, compilation: str, url: str, stage: str, error: str) -> None:
        self.csv_path.parent.mkdir(parents=True, exist_ok=True)
        write_header = not self.csv_path.exists() or self.csv_path.stat().st_size == 0
        clean_error = " ".join(strip_ansi(str(error)).splitlines()).strip()
        with self.csv_path.open("a", encoding="utf-8", newline="") as fh:
            writer = csv.writer(fh)
            if write_header:
                writer.writerow(self.HEADER)
            writer.writerow([compilation, url, stage, clean_error])


# ---------------------------------------------------------------------------
# Config (remembers the chosen output folder between runs)
# ---------------------------------------------------------------------------

def load_config() -> dict[str, Any]:
    try:
        with CONFIG_PATH.open("r", encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_config(data: dict[str, Any]) -> None:
    try:
        CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)
        with CONFIG_PATH.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
    except OSError as exc:
        logger.warning("Could not save settings to %s (%s).", CONFIG_PATH, exc)


# ---------------------------------------------------------------------------
# Locating tools: FFmpeg / ffprobe / yt-dlp
# ---------------------------------------------------------------------------

def _exe_name(name: str) -> str:
    return f"{name}.exe" if os.name == "nt" else name


def _tool_search_dirs() -> list[Path]:
    return [APP_DIR / "tools", APP_DIR, Path.cwd() / "tools", Path.cwd()]


def resolve_ffmpeg_executable(explicit_path: str | None = None) -> str:
    """Find ffmpeg: --ffmpeg-path, the bundled tools folder, PATH, then common install spots."""
    if explicit_path:
        p = Path(explicit_path)
        if p.is_file():
            return str(p)
        raise FileNotFoundError(f"Specified FFmpeg executable not found: {explicit_path}")

    for directory in _tool_search_dirs():
        candidate = directory / _exe_name("ffmpeg")
        if candidate.is_file():
            return str(candidate)

    found = shutil.which("ffmpeg")
    if found:
        return found

    for candidate in (
        Path(sys.base_prefix) / "Library" / "bin" / "ffmpeg.exe",
        Path(sys.prefix) / "Library" / "bin" / "ffmpeg.exe",
        Path(r"C:\ffmpeg\bin\ffmpeg.exe"),
        Path(r"C:\Program Files\ffmpeg\bin\ffmpeg.exe"),
    ):
        if candidate.is_file():
            return str(candidate)

    raise FileNotFoundError(
        "FFmpeg was not found. Keep the 'tools' folder next to UnusualClipper.exe "
        "(do not move the .exe out of its folder), or install FFmpeg / pass --ffmpeg-path."
    )


def resolve_ffprobe_executable(ffmpeg_exe: str) -> str | None:
    sibling = Path(ffmpeg_exe).with_name(_exe_name("ffprobe"))
    if sibling.is_file():
        return str(sibling)
    return shutil.which("ffprobe")


def detect_nvenc(ffmpeg_exe: str) -> bool:
    """Quick test encode to see whether NVIDIA h264_nvenc works on this PC."""
    cmd = [
        ffmpeg_exe, "-hide_banner", "-loglevel", "error",
        "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.1",
        "-c:v", "h264_nvenc", "-f", "null", "-",
    ]
    try:
        result = subprocess.run(
            cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, timeout=15, check=False
        )
        return result.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def get_video_codec_args(use_nvenc: bool) -> list[str]:
    """FFmpeg video encoder flags for NVENC or CPU libx264."""
    if use_nvenc:
        return ["-c:v", "h264_nvenc", "-preset", "p4", "-cq", "23", "-rc", "vbr", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p"]


def ensure_h264_aac_mp4(
    input_path: Path,
    *,
    ffmpeg_exe: str,
    ffprobe_exe: str | None,
    use_nvenc: bool,
) -> Path:
    """Make sure a downloaded clip is H.264/AAC .mp4 capped at 1080p (re-encode only if needed)."""
    target_path = input_path.with_suffix(".mp4")

    needs_transcode = input_path.suffix.lower() != ".mp4"
    if not needs_transcode and ffprobe_exe:
        probe_cmd = [
            ffprobe_exe, "-v", "error", "-show_entries",
            "stream=codec_type,codec_name,height", "-of", "json", str(input_path),
        ]
        try:
            proc = subprocess.run(probe_cmd, capture_output=True, text=True, timeout=30, check=False)
            if proc.returncode == 0:
                streams = json.loads(proc.stdout or "{}").get("streams", [])
                v_streams = [s for s in streams if s.get("codec_type") == "video"]
                a_streams = [s for s in streams if s.get("codec_type") == "audio"]
                v_ok = bool(v_streams) and v_streams[0].get("codec_name") == "h264"
                h_ok = bool(v_streams) and int(v_streams[0].get("height") or 0) <= 1080
                a_ok = (not a_streams) or a_streams[0].get("codec_name") == "aac"
                if not (v_ok and h_ok and a_ok):
                    needs_transcode = True
            else:
                needs_transcode = True
        except (OSError, subprocess.SubprocessError, ValueError):
            needs_transcode = True
    elif not ffprobe_exe:
        needs_transcode = True

    if not needs_transcode:
        return input_path

    tmp_out = target_path.with_name(f"{target_path.stem}.converting.mp4")
    cmd = [
        ffmpeg_exe, "-hide_banner", "-loglevel", "error", "-y", "-i", str(input_path),
        "-vf", "scale=-2:'min(1080,ih)'",
        *get_video_codec_args(use_nvenc),
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(tmp_out),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        tmp_out.unlink(missing_ok=True)
        raise RuntimeError(f"FFmpeg convert failed for {input_path.name}: {proc.stderr.strip()}")

    os.replace(tmp_out, target_path)
    if input_path != target_path and input_path.exists():
        input_path.unlink(missing_ok=True)
    return target_path


class YtDlp:
    """Thin wrapper that runs yt-dlp as a separate program.

    Using the standalone yt-dlp.exe (instead of importing it) means it can update
    itself with `yt-dlp -U`, so the packaged tool keeps working when sites change.
    """

    FORMAT = (
        "bestvideo[height<=1080][vcodec^=avc1]+bestaudio[acodec^=mp4a]/"
        "bestvideo[height<=1080]+bestaudio/"
        "best[height<=1080]/best"
    )

    def __init__(self, command: list[str], ffmpeg_exe: str, cookies: Path | None, can_self_update: bool) -> None:
        self.command = command
        self.ffmpeg_dir = str(Path(ffmpeg_exe).parent)
        self.cookies = cookies
        self.can_self_update = can_self_update

    # -- plumbing ---------------------------------------------------------
    def _base_args(self) -> list[str]:
        args = [
            "--ignore-config", "--color", "never", "--no-warnings", "--no-progress",
            "--ffmpeg-location", self.ffmpeg_dir,
        ]
        if self.cookies:
            args += ["--cookies", str(self.cookies)]
        return args

    def _run(self, args: list[str], timeout: float | None = None) -> tuple[int, str, str]:
        env = dict(os.environ, PYTHONUTF8="1", PYTHONIOENCODING="utf-8")
        proc = subprocess.run(
            [*self.command, *args], capture_output=True, env=env, timeout=timeout, check=False
        )
        out = proc.stdout.decode("utf-8", errors="replace")
        err = proc.stderr.decode("utf-8", errors="replace")
        return proc.returncode, out, err

    @staticmethod
    def _error_text(returncode: int, stdout: str, stderr: str) -> str:
        text = strip_ansi(stderr or stdout)
        error_lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("ERROR")]
        if error_lines:
            return error_lines[-1]
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        return lines[-1] if lines else f"yt-dlp exited with code {returncode}"

    # -- public API -------------------------------------------------------
    def version(self) -> str:
        try:
            code, out, _ = self._run(["--version"], timeout=30)
            return out.strip() if code == 0 else "unknown"
        except (OSError, subprocess.SubprocessError):
            return "unknown"

    def self_update(self) -> None:
        """Ask yt-dlp to update itself (best effort; never fatal)."""
        if not self.can_self_update:
            return
        try:
            code, out, err = self._run(["-U"], timeout=180)
        except (OSError, subprocess.SubprocessError) as exc:
            logger.warning("Could not check for yt-dlp updates (%s). Continuing.", short_error(str(exc)))
            return
        text = strip_ansi(out + "\n" + err)
        lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
        if code != 0:
            logger.warning("yt-dlp update check failed: %s Continuing with the current version.",
                           short_error(lines[-1] if lines else f"exit code {code}"))
        else:
            for ln in lines[-3:]:
                logger.info("yt-dlp: %s", short_error(ln))

    def fetch_metadata(self, url: str) -> dict[str, Any]:
        """Get video metadata (title, id, description) without downloading the video."""
        args = self._base_args() + ["--dump-single-json", "--no-playlist", "--skip-download", url]
        code, out, err = self._run(args, timeout=180)
        if code != 0:
            raise RuntimeError(self._error_text(code, out, err))
        text = out.strip()
        try:
            info = json.loads(text)
        except json.JSONDecodeError:
            # Some yt-dlp builds can print extra lines; use the last JSON-looking line.
            json_lines = [ln for ln in text.splitlines() if ln.lstrip().startswith("{")]
            if not json_lines:
                raise RuntimeError("yt-dlp returned no metadata") from None
            info = json.loads(json_lines[-1])
        if not isinstance(info, dict) or not info:
            raise RuntimeError("yt-dlp returned empty metadata")
        return info

    def download(self, url: str, outtmpl: str) -> Path | None:
        """Download a single clip; returns the final file path reported by yt-dlp."""
        args = self._base_args() + [
            "-f", self.FORMAT, "--merge-output-format", "mp4", "-o", outtmpl,
            "--restrict-filenames", "--no-playlist", "--force-overwrites",
            "--print", "after_move:filepath", url,
        ]
        code, out, err = self._run(args)
        if code != 0:
            raise RuntimeError(self._error_text(code, out, err))
        paths = [ln.strip() for ln in out.splitlines() if ln.strip()]
        return Path(paths[-1]) if paths else None


def resolve_ytdlp(explicit_path: str | None, ffmpeg_exe: str, cookies: Path | None) -> YtDlp:
    """Find yt-dlp: --ytdlp-path, bundled tools folder, then (running from source) the venv's module."""
    if explicit_path:
        p = Path(explicit_path)
        if not p.is_file():
            raise FileNotFoundError(f"Specified yt-dlp executable not found: {explicit_path}")
        return YtDlp([str(p)], ffmpeg_exe, cookies, can_self_update=True)

    for directory in _tool_search_dirs():
        candidate = directory / _exe_name("yt-dlp")
        if candidate.is_file():
            return YtDlp([str(candidate)], ffmpeg_exe, cookies, can_self_update=True)

    if not IS_FROZEN:
        import importlib.util

        if importlib.util.find_spec("yt_dlp") is not None:
            return YtDlp([sys.executable, "-m", "yt_dlp"], ffmpeg_exe, cookies, can_self_update=False)

    found = shutil.which("yt-dlp")
    if found:
        return YtDlp([found], ffmpeg_exe, cookies, can_self_update=False)

    raise FileNotFoundError(
        "yt-dlp was not found. Keep the 'tools' folder next to UnusualClipper.exe "
        "(do not move the .exe out of its folder), or pass --ytdlp-path."
    )


# ---------------------------------------------------------------------------
# Download one clip
# ---------------------------------------------------------------------------

def download_source_clip(
    ytdlp: YtDlp,
    clip_url: str,
    *,
    index: int,
    output_dir: Path,
    ffmpeg_exe: str,
    ffprobe_exe: str | None,
    use_nvenc: bool,
) -> Path:
    """Download a single source clip (<=1080p, H.264/AAC .mp4)."""
    output_dir.mkdir(parents=True, exist_ok=True)
    prefix = f"{index:03d}"
    outtmpl = str(output_dir / f"{prefix}_%(title).60s_%(id)s.%(ext)s")

    def _run() -> Path:
        downloaded = ytdlp.download(clip_url, outtmpl)
        if downloaded is None or not downloaded.is_file():
            matches = sorted(p for p in output_dir.glob(f"{prefix}_*") if p.is_file())
            downloaded = matches[0] if matches else None
        if downloaded is None or not downloaded.is_file():
            raise FileNotFoundError(f"Downloaded clip not found for {clip_url}")
        return ensure_h264_aac_mp4(
            downloaded, ffmpeg_exe=ffmpeg_exe, ffprobe_exe=ffprobe_exe, use_nvenc=use_nvenc
        )

    return retry_with_backoff(_run, attempts=3, base_delay=2.0, description=f"Clip #{index}")


# ---------------------------------------------------------------------------
# Pipeline
# ---------------------------------------------------------------------------

@dataclass
class CompilationResult:
    url: str
    folder: Path | None = None
    title: str = ""
    saved: int = 0
    skipped: int = 0
    error: str | None = None


def process_compilation(
    url: str,
    *,
    output_dir: Path,
    ytdlp: YtDlp,
    ffmpeg_exe: str,
    ffprobe_exe: str | None,
    use_nvenc: bool,
    state: StateManager,
    failure_log: FailureLogger,
    limit: int | None = None,
) -> CompilationResult:
    result = CompilationResult(url=url)
    logger.info("=" * 60)
    logger.info("Processing compilation: %s", url)

    try:
        meta = retry_with_backoff(
            lambda: ytdlp.fetch_metadata(url), attempts=3, base_delay=2.0, description="Reading video info"
        )
    except Exception as exc:  # noqa: BLE001
        failure_log.log(url, url, "Metadata", str(exc))
        result.error = short_error(str(exc))
        logger.error("Skipping this compilation - could not read it: %s", result.error)
        return result

    video_id = str(meta.get("id") or sanitize_filename(url, max_len=24))
    raw_title = str(meta.get("title") or "Untitled_Compilation")
    comp_folder_name = f"{sanitize_filename(raw_title)}_{video_id}"
    comp_dir = output_dir / comp_folder_name
    result.title = raw_title
    result.folder = comp_dir

    logger.info("Title: %s | Video ID: %s", raw_title, video_id)
    logger.info("Output folder: %s", comp_dir)

    source_urls = extract_source_urls(str(meta.get("description") or ""), compilation_video_id=video_id)
    logger.info("Found %d source clip link(s) in the description.", len(source_urls))

    if not source_urls:
        result.error = "No source clip links were found in this video's description."
        logger.warning(result.error)
        return result

    if limit is not None:
        source_urls = source_urls[:limit]

    total = len(source_urls)
    for idx, clip_url in enumerate(source_urls, start=1):
        if state.is_source_clip_done(video_id, clip_url):
            result.saved += 1
            logger.info("[%d/%d] Already downloaded (resuming): %s", idx, total, clip_url)
            continue

        logger.info("[%d/%d] Downloading: %s", idx, total, clip_url)
        try:
            out_file = download_source_clip(
                ytdlp, clip_url, index=idx, output_dir=comp_dir, ffmpeg_exe=ffmpeg_exe,
                ffprobe_exe=ffprobe_exe, use_nvenc=use_nvenc,
            )
            state.mark_source_clip_done(video_id, clip_url, out_file)
            result.saved += 1
            logger.info("[%d/%d] Saved: %s", idx, total, out_file.name)
        except Exception as exc:  # noqa: BLE001
            result.skipped += 1
            failure_log.log(comp_folder_name, clip_url, "Source Download", str(exc))
            logger.warning("[%d/%d] Skipped (original not available): %s", idx, total, clip_url)

    logger.info("Finished %s: %d saved, %d skipped", comp_folder_name, result.saved, result.skipped)
    return result


# ---------------------------------------------------------------------------
# Input handling (CLI args, urls.txt, interactive prompt)
# ---------------------------------------------------------------------------

def collect_input_urls(cli_urls: Iterable[str], file_path: str | Path | None) -> list[str]:
    """Combine positional URLs and URLs from a file, ignoring blanks and # comments."""
    collected: list[str] = []
    seen: set[str] = set()

    def _add(raw: str) -> None:
        cleaned = raw.strip().strip('"')
        if not cleaned or cleaned.startswith("#"):
            return
        if cleaned not in seen:
            seen.add(cleaned)
            collected.append(cleaned)

    for u in cli_urls:
        _add(u)

    if file_path:
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"URL file not found: {file_path}")
        with path.open("r", encoding="utf-8-sig") as fh:
            for line in fh:
                _add(line)

    return collected


def ask(prompt: str, default: str = "") -> str:
    """input() that never crashes when stdin is closed."""
    try:
        return input(prompt).strip()
    except EOFError:
        return default


def print_banner() -> None:
    line = "=" * 64
    print(line)
    print(f"  Unusual Clipper v{__version__}")
    print("  Downloads the ORIGINAL clips listed in a compilation's description")
    print(line)
    print()


def default_urls_file() -> Path | None:
    for directory in (APP_DIR, Path.cwd()):
        candidate = directory / "urls.txt"
        if candidate.is_file():
            return candidate
    return None


def gather_urls_interactively() -> list[str]:
    """Offer urls.txt if it has links, otherwise ask the user to paste links."""
    urls_file = default_urls_file()
    if urls_file is not None:
        try:
            from_file = collect_input_urls([], urls_file)
        except OSError:
            from_file = []
        if from_file:
            print(f"Found {len(from_file)} link(s) in {urls_file}:")
            for u in from_file:
                print(f"   {u}")
            answer = ask("\nUse these links? [Y/n]: ", default="y").lower()
            if answer in ("", "y", "yes"):
                return from_file
            print()

    print("Paste your YouTube compilation link(s) below, one per line.")
    print("When you are finished, press Enter on an empty line to start.\n")
    urls: list[str] = []
    while True:
        line = ask("  Link: ").strip('"').strip()
        if not line:
            break
        if line.startswith("#"):
            continue
        if not re.match(r"https?://", line, re.IGNORECASE):
            print("    That doesn't look like a link (it should start with http). Skipped.")
            continue
        if line not in urls:
            urls.append(line)
    return urls


def choose_output_dir(cli_value: str | None, interactive: bool) -> Path:
    """CLI value > remembered choice > default; in interactive mode let the user change it."""
    if cli_value:
        return Path(os.path.expandvars(os.path.expanduser(cli_value)))

    config = load_config()
    current = Path(config.get("output_dir") or DEFAULT_OUTPUT_DIR)

    if interactive:
        print("\nYour clips will be saved to:")
        print(f"   {current}")
        answer = ask("Press Enter to use this folder, or paste a different folder path: ").strip('"').strip()
        if answer:
            current = Path(os.path.expandvars(os.path.expanduser(answer)))
        config["output_dir"] = str(current)
        save_config(config)
        print()
    return current


def resolve_cookies(cli_value: str | None, output_dir: Path) -> Path | None:
    """Use cookies.txt if present (CLI path, working dir, next to the .exe, or in the output folder)."""
    candidates: list[Path] = []
    if cli_value:
        candidates.append(Path(cli_value))
    candidates += [Path.cwd() / "cookies.txt", APP_DIR / "cookies.txt", output_dir / "cookies.txt"]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="UnusualClipper",
        description=(
            "Download the original source clips listed in a YouTube compilation's description "
            "(<=1080p, H.264/AAC .mp4). Originals that cannot be retrieved are skipped and logged. "
            "Run with no arguments for the interactive prompt."
        ),
    )
    parser.add_argument("urls", nargs="*", help="One or more YouTube compilation URLs.")
    parser.add_argument(
        "-f", "--file", dest="url_file",
        help="Text file with YouTube URLs (one per line; blank lines and # comments are ignored).",
    )
    parser.add_argument(
        "--output-dir", default=None,
        help=f"Folder for the clips (default: remembered choice, else {DEFAULT_OUTPUT_DIR}).",
    )
    parser.add_argument(
        "--state-file", default=None,
        help="Resume-state file (default: state.json inside the output folder).",
    )
    parser.add_argument(
        "--failed-csv", default=None,
        help="CSV log of clips that could not be downloaded (default: failed_clips.csv inside the output folder).",
    )
    parser.add_argument(
        "--cookies", default=None,
        help="Path to a cookies.txt for yt-dlp (also auto-detected next to the .exe or in the output folder).",
    )
    parser.add_argument("--ffmpeg-path", default=None, help="Explicit path to ffmpeg.exe.")
    parser.add_argument("--ytdlp-path", default=None, help="Explicit path to yt-dlp.exe.")
    parser.add_argument(
        "--no-update-check", action="store_true",
        help="Skip the automatic yt-dlp update check at startup.",
    )
    parser.add_argument("--limit", type=int, default=None, help=argparse.SUPPRESS)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser


def run(args: argparse.Namespace, interactive: bool) -> int:
    if interactive:
        print_banner()

    try:
        ffmpeg_exe = resolve_ffmpeg_executable(args.ffmpeg_path)
    except FileNotFoundError as exc:
        logger.error("%s", exc)
        return 1
    ffprobe_exe = resolve_ffprobe_executable(ffmpeg_exe)

    # Resolve yt-dlp now (cookies are attached below, once the output folder is known).
    try:
        ytdlp = resolve_ytdlp(args.ytdlp_path, ffmpeg_exe, None)
    except FileNotFoundError as exc:
        logger.error("%s", exc)
        return 1

    if not args.no_update_check:
        logger.info("Checking for downloader updates (needs internet)...")
        ytdlp.self_update()
    logger.info("yt-dlp version: %s", ytdlp.version())

    use_nvenc = detect_nvenc(ffmpeg_exe)
    logger.info("Video encoder: %s", "NVIDIA NVENC (h264_nvenc)" if use_nvenc else "CPU (libx264)")

    # Gather links
    if interactive:
        urls = gather_urls_interactively()
    else:
        try:
            urls = collect_input_urls(args.urls, args.url_file)
        except FileNotFoundError as exc:
            logger.error("%s", exc)
            return 1
    if not urls:
        logger.error("No links were provided, so there is nothing to do.")
        return 1

    output_dir = choose_output_dir(args.output_dir, interactive)
    try:
        output_dir.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        logger.error("Cannot create the output folder %s (%s).", output_dir, exc)
        return 1

    cookies_path = resolve_cookies(args.cookies, output_dir)
    if cookies_path:
        logger.info("Using cookies file: %s", cookies_path.resolve())
        ytdlp.cookies = cookies_path

    state = StateManager(Path(args.state_file) if args.state_file else output_dir / "state.json")
    failure_log = FailureLogger(Path(args.failed_csv) if args.failed_csv else output_dir / "failed_clips.csv")

    results: list[CompilationResult] = []
    for url in urls:
        results.append(
            process_compilation(
                url, output_dir=output_dir, ytdlp=ytdlp, ffmpeg_exe=ffmpeg_exe, ffprobe_exe=ffprobe_exe,
                use_nvenc=use_nvenc, state=state, failure_log=failure_log, limit=args.limit,
            )
        )

    # Summary
    saved = sum(r.saved for r in results)
    skipped = sum(r.skipped for r in results)
    failed_comps = [r for r in results if r.error and r.saved == 0 and r.skipped == 0]
    print()
    print("=" * 64)
    print("  ALL DONE")
    print("=" * 64)
    for r in results:
        label = r.title or r.url
        if r.error and r.saved == 0 and r.skipped == 0:
            print(f"  [!] {label}\n      {r.error}")
        else:
            print(f"  [ok] {label}: {r.saved} saved, {r.skipped} skipped")
    print(f"\n  Total: {saved} clip(s) saved, {skipped} skipped (original not available).")
    print(f"  Saved in: {output_dir}")
    if skipped or failed_comps:
        print(f"  Skipped / failed items are listed in: {failure_log.csv_path}")
    print()

    if interactive and os.name == "nt" and saved:
        try:
            os.startfile(str(output_dir))  # type: ignore[attr-defined]
        except OSError:
            pass

    return 0 if (saved or not failed_comps) else 1


def main(argv: list[str] | None = None) -> int:
    configure_console()
    parser = build_arg_parser()
    args = parser.parse_args(argv)
    interactive = not (args.urls or args.url_file)

    code = 1
    try:
        code = run(args, interactive)
    except KeyboardInterrupt:
        logger.warning("Stopped by user. Progress is saved - run again to resume.")
        code = 130
    except Exception:  # noqa: BLE001
        logger.error("Something unexpected went wrong:\n%s", traceback.format_exc())
        code = 1

    if interactive and (IS_FROZEN or sys.stdin.isatty()):
        ask("Press Enter to close this window...")
    return code


if __name__ == "__main__":
    sys.exit(main())
