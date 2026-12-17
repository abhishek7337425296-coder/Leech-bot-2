#!/usr/bin/env python3
from os import path as ospath
from secrets import token_hex
from aiofiles.os import makedirs
from asyncio import Event
try:
    from mega import MegaApi, MegaListener, MegaRequest, MegaTransfer, MegaError, MegaTransferListener
except ImportError:
    class MegaListener: pass
    class MegaTransferListener: pass
    class MegaRequest:
        TYPE_LOGIN = TYPE_FETCH_NODES = TYPE_GET_PUBLIC_NODE = None
    class MegaTransfer: pass
    class MegaError: pass
    MegaApi = None

from bot import LOGGER, config_dict, download_dict_lock, download_dict, non_queued_dl, queue_dict_lock
from bot.helper.telegram_helper.message_utils import sendMessage, sendStatusMessage
from bot.helper.ext_utils.bot_utils import get_mega_link_type, async_to_sync, sync_to_async
from bot.helper.mirror_utils.status_utils.mega_download_status import MegaDownloadStatus
from bot.helper.mirror_utils.status_utils.queue_status import QueueStatus
from bot.helper.ext_utils.task_manager import is_queued, limit_checker, stop_duplicate_check, check_sequence_queue


class MegaAppListener(MegaListener, MegaTransferListener):
    _NO_EVENT_ON = (MegaRequest.TYPE_LOGIN, MegaRequest.TYPE_FETCH_NODES)
    NO_ERROR = "no error"

    def __init__(self, continue_event: Event, listener):
        self.continue_event = continue_event
        self.node = None
        self.public_node = None
        self.listener = listener
        self.is_cancelled = False
        self.error = None
        self.__bytes_transferred = 0
        self.__speed = 0
        self.__size = 0
        self.__name = ''
        MegaListener.__init__(self)
        MegaTransferListener.__init__(self)

    @property
    def speed(self):
        return self.__speed

    @property
    def downloaded_bytes(self):
        return self.__bytes_transferred

    @property
    def total_bytes(self):
        return self.__size

    def onRequestFinish(self, api, request, error):
        if error and error.getValue() != MegaError.API_OK:
            err_str = error.toString()
            self.error = err_str
            LOGGER.error(f'Mega onRequestFinishError: {err_str}')
            self.continue_event.set()
            return
        request_type = request.getType()
        if request_type == MegaRequest.TYPE_LOGIN:
            api.fetchNodes()
        elif request_type == MegaRequest.TYPE_GET_PUBLIC_NODE:
            self.public_node = request.getPublicMegaNode()
            self.__name = self.public_node.getName() if self.public_node else ''
        elif request_type == MegaRequest.TYPE_FETCH_NODES:
            LOGGER.info("Fetching Root Node.")
            self.node = api.getRootNode()
            self.__name = self.node.getName() if self.node else ''
            LOGGER.info(f"Node Name: {self.__name}")
        if request_type not in self._NO_EVENT_ON or (self.node and "cloud drive" not in self.__name.lower()):
            self.continue_event.set()

    def onRequestTemporaryError(self, api, request, error: MegaError):
        err_str = error.toString() if error else "Request error"
        LOGGER.error(f'Mega Request error in {err_str}')
        self.error = err_str
        if not self.is_cancelled:
            self.is_cancelled = True
            async_to_sync(self.listener.onDownloadError, f"RequestTempError: {err_str}")
        self.continue_event.set()

    def onTransferUpdate(self, api: MegaApi, transfer: MegaTransfer):
        if self.is_cancelled:
            api.cancelTransfer(transfer, None)
            self.continue_event.set()
            return
        self.__speed = transfer.getSpeed()
        self.__bytes_transferred = transfer.getTransferredBytes()
        if transfer.getTotalBytes() > 0:
            self.__size = transfer.getTotalBytes()

    def onTransferFinish(self, api: MegaApi, transfer: MegaTransfer, error):
        try:
            if error and error.getValue() != MegaError.API_OK:
                err_str = error.toString()
                self.error = err_str
                LOGGER.error(f'Mega transfer finish error: {err_str}')
                if not self.is_cancelled:
                    self.is_cancelled = True
                    async_to_sync(self.listener.onDownloadError, f"TransferError: {err_str}")
                self.continue_event.set()
                return

            if self.is_cancelled:
                self.continue_event.set()
            elif transfer.isFinished():
                async_to_sync(self.listener.onDownloadComplete)
                self.continue_event.set()
        except Exception as e:
            LOGGER.error(e)
            self.continue_event.set()

    def onTransferTemporaryError(self, api, transfer, error):
        filen = transfer.getFileName() if transfer else ''
        state = transfer.getState() if transfer else 0
        errStr = error.toString() if error else "Transfer temporary error"
        LOGGER.error(f'Mega download error in file {filen}: {errStr}')
        if state in [1, 4]:
            # Sometimes MEGA (official client) can't stream a node temporarily and retries.
            return

        self.error = errStr
        if not self.is_cancelled:
            self.is_cancelled = True
            async_to_sync(self.listener.onDownloadError, f"TransferTempError: {errStr} ({filen})")
        self.continue_event.set()

    async def cancel_download(self):
        self.is_cancelled = True
        self.continue_event.set()
        await self.listener.onDownloadError("Download Canceled by user")


class AsyncExecutor:

    def __init__(self):
        self.continue_event = Event()

    async def do(self, function, args):
        self.continue_event.clear()
        await sync_to_async(function, *args)
        await self.continue_event.wait()


async def add_mega_download(mega_link, path, listener, name):
    if MegaApi is None:
        await sendMessage(listener.message, "MEGA API / SDK is not installed or unavailable in this environment.")
        return

    MEGA_EMAIL = config_dict['MEGA_EMAIL']
    MEGA_PASSWORD = config_dict['MEGA_PASSWORD']

    executor = AsyncExecutor()
    api = MegaApi(None, None, None, 'KPSML-X')
    folder_api = None

    mega_listener = MegaAppListener(executor.continue_event, listener)
    api.addListener(mega_listener)

    if MEGA_EMAIL and MEGA_PASSWORD:
        await executor.do(api.login, (MEGA_EMAIL, MEGA_PASSWORD))

    if get_mega_link_type(mega_link) == "file":
        await executor.do(api.getPublicNode, (mega_link,))
        node = mega_listener.public_node
    else:
        folder_api = MegaApi(None, None, None, 'KPSML-X')
        folder_api.addListener(mega_listener)
        await executor.do(folder_api.loginToFolder, (mega_link,))
        node = await sync_to_async(folder_api.authorizeNode, mega_listener.node)
    if mega_listener.error is not None:
        await sendMessage(listener.message, str(mega_listener.error))
        await executor.do(api.logout, ())
        if folder_api is not None:
            await executor.do(folder_api.logout, ())
        return

    name = name or node.getName()
    msg, button = await stop_duplicate_check(name, listener)
    if msg:
        await sendMessage(listener.message, msg, button)
        await executor.do(api.logout, ())
        if folder_api is not None:
            await executor.do(folder_api.logout, ())
        return

    gid = token_hex(5)
    size = api.getSize(node)
    if limit_exceeded := await limit_checker(size, listener, isMega=True):
        await sendMessage(listener.message, limit_exceeded)
        return
    await check_sequence_queue(listener, name, size, gid)
    added_to_queue, event = await is_queued(listener.uid)
    if added_to_queue:
        LOGGER.info(f"Added to Queue/Download: {name}")
        async with download_dict_lock:
            download_dict[listener.uid] = QueueStatus(
                name, size, gid, listener, 'Dl')
        await listener.onDownloadStart()
        await sendStatusMessage(listener.message)
        await event.wait()
        async with download_dict_lock:
            if listener.uid not in download_dict:
                await executor.do(api.logout, ())
                if folder_api is not None:
                    await executor.do(folder_api.logout, ())
                return
        from_queue = True
        LOGGER.info(f'Start Queued Download from Mega: {name}')
    else:
        from_queue = False

    async with download_dict_lock:
        download_dict[listener.uid] = MegaDownloadStatus(name, size, gid, mega_listener, listener.message, listener.upload_details)
    async with queue_dict_lock:
        non_queued_dl.add(listener.uid)

    if from_queue:
        LOGGER.info(f'Start Queued Download from Mega: {name}')
    else:
        await listener.onDownloadStart()
        await sendStatusMessage(listener.message)
        LOGGER.info(f"Download from Mega: {name}")

    try:
        await makedirs(path, exist_ok=True)
        dl_path = ospath.join(path, name) if (name and name != node.getName() and node.isFile()) else path
        try:
            await executor.do(api.startDownload, (node, dl_path, mega_listener))
        except TypeError:
            await executor.do(api.startDownload, (node, dl_path))
    finally:
        await sync_to_async(api.logout)
        if folder_api is not None:
            await sync_to_async(folder_api.logout)
