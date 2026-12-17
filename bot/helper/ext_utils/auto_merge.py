#!/usr/bin/env python3
from asyncio import create_subprocess_exec
from asyncio.subprocess import PIPE
from os import path as ospath
from aiofiles.os import remove as aioremove, makedirs
from contextlib import suppress
import re

from bot import LOGGER, bot_cache


def clean_title_str(name):
    name = re.sub(r'(?i)www\.\S+', '', name)
    name = re.sub(r'(?i)\b\w+\.(rocks|com|net|org|in|info|co)\b', '', name)
    name = re.sub(r'^\s*[-_\.]+\s*', '', name)
    name = re.sub(r'\s*[-_\.]+\s*$', '', name)
    return re.sub(r'\s+', ' ', name).strip()


def derive_merged_filename(staged_paths, fallback_name):
    """Dynamically produce a clean merged filename from staged file names without adding 'Merged'."""
    clean_names = []
    for p in staged_paths:
        fn = ospath.basename(p)
        if re.match(r'^\d{3,}_', fn):
            fn = fn.split('_', 1)[1]
        fn = ospath.splitext(fn)[0]
        c = clean_title_str(fn)
        if c:
            clean_names.append(c)

    if not clean_names:
        fallback_clean = clean_title_str(ospath.splitext(fallback_name)[0]) or "Output"
        return f"{fallback_clean}.mkv"

    ep_info = []
    for c in clean_names:
        m = re.search(r'(?i)(.*?)\bS(\d+)\s*E(\d+)\b(.*)', c)
        if m:
            title = m.group(1).strip()
            season = int(m.group(2))
            ep = int(m.group(3))
            ep_info.append((title, f"S{season:02d}", ep))
        else:
            m2 = re.search(r'(?i)(.*?)\bE(\d+)\b(.*)', c)
            if m2:
                title = m2.group(1).strip()
                ep = int(m2.group(2))
                ep_info.append((title, None, ep))

    if len(ep_info) == len(clean_names):
        titles = [x[0] for x in ep_info if x[0]]
        common_title = ospath.commonprefix(titles).strip(' -_.') if titles else ''
        if not common_title and titles:
            common_title = titles[0]

        seasons = [x[1] for x in ep_info if x[1] is not None]
        season_str = seasons[0] if seasons and len(set(seasons)) == 1 else ''

        eps = [x[2] for x in ep_info]
        min_ep, max_ep = min(eps), max(eps)
        ep_str = f"E{min_ep:02d}-E{max_ep:02d}" if min_ep != max_ep else f"E{min_ep:02d}"

        parts = [p for p in [common_title, season_str, ep_str] if p]
        out_name = " ".join(parts).strip()
        if out_name:
            return f"{out_name}.mkv"

    titles = [c for c in clean_names if c]
    common_title = ospath.commonprefix(titles).strip(' -_.') if titles else ''
    if not common_title:
        common_title = clean_title_str(ospath.splitext(fallback_name)[0]) or "Output"

    return f"{common_title}.mkv"


async def merge_video_files(paths, output, work_dir):
    """Merge video files using FFmpeg fast stream copy with re-encode fallback."""
    if len(paths) < 2:
        return False

    await makedirs(work_dir, exist_ok=True)
    list_path = ospath.join(work_dir, "auto_merge_concat.txt")
    try:
        with open(list_path, "w", encoding="utf-8") as fp:
            for item in paths:
                safe = ospath.abspath(item).replace("'", "'\\''")
                fp.write(f"file '{safe}'\n")

        ffmpeg = None
        try:
            ffmpeg = bot_cache.get("pkgs", [None, None, None])[2]
        except Exception:
            pass
        ffmpeg = ffmpeg or "ffmpeg"

        copy_cmd = [
            ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
            "-f", "concat", "-safe", "0", "-i", list_path,
            "-map", "0", "-c", "copy", "-movflags", "+faststart", output,
        ]
        LOGGER.info(f"Auto Merge: fast stream-copy merge of {len(paths)} videos")
        proc = await create_subprocess_exec(*copy_cmd, stdout=PIPE, stderr=PIPE)
        _, err = await proc.communicate()
        if proc.returncode == 0 and ospath.isfile(output) and ospath.getsize(output) > 0:
            LOGGER.info(f"Auto Merge: fast merge created {output}")
            return True

        copy_err = err.decode(errors="ignore")[-2000:]
        LOGGER.warning(f"Auto Merge fast stream-copy failed: {copy_err}. Attempting re-encode fallback...")
        with suppress(Exception):
            await aioremove(output)

        ext = ospath.splitext(output)[1].lower()
        if ext == ".mp4":
            fallback_cmd = [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "concat", "-safe", "0", "-i", list_path,
                "-map", "0:v?", "-map", "0:a?", "-map", "0:s?",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-c:a", "aac", "-b:a", "192k", "-c:s", "mov_text", output,
            ]
        else:
            fallback_cmd = [
                ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
                "-f", "concat", "-safe", "0", "-i", list_path,
                "-map", "0:v?", "-map", "0:a?", "-map", "0:s?",
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
                "-c:a", "aac", "-b:a", "192k", "-c:s", "copy", output,
            ]

        LOGGER.info(f"Auto Merge: re-encode merge of {len(paths)} videos")
        proc = await create_subprocess_exec(*fallback_cmd, stdout=PIPE, stderr=PIPE)
        _, fallback_err = await proc.communicate()
        if proc.returncode == 0 and ospath.isfile(output) and ospath.getsize(output) > 0:
            LOGGER.info(f"Auto Merge: re-encode merge created {output}")
            return True

        fb_error = fallback_err.decode(errors="ignore")[-2000:]
        LOGGER.error(f"Auto Merge fallback failed: {fb_error}")
        with suppress(Exception):
            await aioremove(output)
        return False
    finally:
        with suppress(Exception):
            await aioremove(list_path)
