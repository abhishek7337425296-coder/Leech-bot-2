import unittest
from unittest.mock import patch, MagicMock
import asyncio
import tempfile
import os
import shutil

# Mock pyrogram Client before importing bot modules
mock_user = MagicMock()
mock_user.username = "test_bot"

mock_client = MagicMock()
mock_client.me = mock_user
mock_client.loop = asyncio.get_event_loop()

patch('pyrogram.Client.start', return_value=mock_client).start()

from bot.helper.ext_utils.bot_utils import get_download_path, _has_valid_content


class TestDownloadPath(unittest.TestCase):
    def setUp(self):
        self.test_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.test_dir, ignore_errors=True)

    def test_exact_filename_match(self):
        file_path = os.path.join(self.test_dir, "video_file.mkv")
        with open(file_path, "wb") as f:
            f.write(b"content")

        res = asyncio.run(get_download_path(self.test_dir, "video_file.mkv"))
        self.assertEqual(res, "video_file.mkv")

    def test_url_encoded_filename_match(self):
        file_path = os.path.join(self.test_dir, "My Video File.mp4")
        with open(file_path, "wb") as f:
            f.write(b"content")

        res = asyncio.run(get_download_path(self.test_dir, "My%20Video%20File.mp4"))
        self.assertEqual(res, "My Video File.mp4")

    def test_plus_encoded_filename_match(self):
        file_path = os.path.join(self.test_dir, "My Video File.mp4")
        with open(file_path, "wb") as f:
            f.write(b"content")

        res = asyncio.run(get_download_path(self.test_dir, "My+Video+File.mp4"))
        self.assertEqual(res, "My Video File.mp4")

    def test_query_param_filename_match(self):
        file_path = os.path.join(self.test_dir, "sample.mp4")
        with open(file_path, "wb") as f:
            f.write(b"content")

        res = asyncio.run(get_download_path(self.test_dir, "sample.mp4?token=12345&exp=9999"))
        self.assertEqual(res, "sample.mp4")

    def test_nested_subdirectory_match(self):
        sub_dir = os.path.join(self.test_dir, "SubFolder", "DeepFolder")
        os.makedirs(sub_dir, exist_ok=True)
        file_path = os.path.join(sub_dir, "downloaded.mkv")
        with open(file_path, "wb") as f:
            f.write(b"content")

        res = asyncio.run(get_download_path(self.test_dir, "None"))
        self.assertEqual(res, "SubFolder")

    def test_temp_files_ignored(self):
        aria_file = os.path.join(self.test_dir, "file.mp4.aria2")
        part_file = os.path.join(self.test_dir, "file.mp4.!qB")
        with open(aria_file, "wb") as f:
            f.write(b"temp")
        with open(part_file, "wb") as f:
            f.write(b"temp")

        res = asyncio.run(get_download_path(self.test_dir, "file.mp4"))
        self.assertIsNone(res)

    def test_empty_directory(self):
        res = asyncio.run(get_download_path(self.test_dir, "None"))
        self.assertIsNone(res)


if __name__ == "__main__":
    unittest.main()
