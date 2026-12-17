#!/usr/bin/env python3
from time import time
from bot import LOGGER
from bot.helper.ext_utils.bot_utils import EngineStatus, get_readable_file_size, get_readable_time


class MergeStatus:
    def __init__(self, name, size, gid, current, total, listener):
        self.__name = name
        self.__size = size
        self.__gid = gid
        self.current = current
        self.total = total
        self.__listener = listener
        self.upload_details = listener.upload_details
        self.message = listener.message
        self.__start_time = time()
        self.processed_bytes_raw = 0

    def set_progress(self, current, processed_bytes_raw=0):
        self.current = current
        if processed_bytes_raw > 0:
            self.processed_bytes_raw = processed_bytes_raw

    def gid(self):
        return self.__gid

    def name(self):
        return self.__name

    def size(self):
        return get_readable_file_size(self.__size)

    def processed_bytes(self):
        return get_readable_file_size(self.processed_bytes_raw)

    def speed(self):
        elapsed = time() - self.__start_time
        if elapsed > 0 and self.processed_bytes_raw > 0:
            return f"{get_readable_file_size(self.processed_bytes_raw / elapsed)}/s"
        return "0B/s"

    def progress(self):
        if self.total > 0:
            pct = (self.current / self.total) * 100
            return f"{round(pct, 2)}%"
        return "0%"

    def eta(self):
        elapsed = time() - self.__start_time
        if elapsed > 0 and self.processed_bytes_raw > 0 and self.__size > self.processed_bytes_raw:
            spd = self.processed_bytes_raw / elapsed
            rem = self.__size - self.processed_bytes_raw
            return get_readable_time(rem / spd)
        return "-"

    def status(self):
        return f"Merge {self.current}/{self.total}"

    def download(self):
        return self

    async def cancel_download(self):
        LOGGER.info(f"Cancelling Merge Task: {self.__name}")
        if self.__listener.suproc is not None:
            self.__listener.suproc.kill()
        else:
            self.__listener.suproc = 'cancelled'
        await self.__listener.onUploadError("Merge task cancelled by user!")

    def eng(self):
        return EngineStatus().STATUS_SPLIT_MERGE
