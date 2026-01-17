import os
import urllib.parse
from typing import Optional, Callable
from dataclasses import dataclass, field

from PyQt6.QtCore import QUrl
from PyQt6.QtWebEngineCore import QWebEngineDownloadRequest, QWebEnginePage

from .core import Feedback
from .result_handler import ResultHandler

DownloadState = QWebEngineDownloadRequest.DownloadState

@dataclass
class DownloadOperation:
    url: QUrl
    on_complete: Callable[[Optional[str]], None]
    downloadRequest: QWebEngineDownloadRequest = field(init=False)

class ImageDownloader:
    SINGLETON = None

    active_downloads: dict[QUrl, DownloadOperation]
    web_page: Optional[QWebEnginePage]
    
    def __init__(self):
        self.active_downloads = {}
        self.web_page = None
        self._state_handlers = {
            DownloadState.DownloadCompleted: self._on_download_completed,
            DownloadState.DownloadCancelled: self._on_download_cancelled,
            DownloadState.DownloadInterrupted: self._on_download_interrupted,
        }
    
    @classmethod
    def singleton(cls):
        if not cls.SINGLETON:
            cls.SINGLETON = ImageDownloader()
        return cls.SINGLETON

    def download_directory(self):
        return ResultHandler.get_media_location()

    def url_to_img(self, url: QUrl, callback: Callable[[Optional[str]], None]):
        def on_fname(fname: Optional[str]):
            if not fname:
                callback(None)
            else:
                name = urllib.parse.quote(fname.encode("utf8"))
                callback(f'<img src="{name}" />')

        self.download(url, on_fname)
    
    def download(self, url: QUrl, callback: Callable[[Optional[str]], None]):
        if self.web_page:
            self.active_downloads[url] = DownloadOperation(url, callback)
            self.web_page.download(url)
    
    def set_web_page(self, web_page: Optional[QWebEnginePage]):
        self.web_page = web_page
    
    def handle_download_request(self, downloadRequest: QWebEngineDownloadRequest):
        url = downloadRequest.url()
        op = self.active_downloads.get(url)

        if not op: 
            return
                
        if not downloadRequest.mimeType().startswith("image/"):
            self.active_downloads.pop(url, None)
            return

        op.downloadRequest = downloadRequest

        downloadRequest.setDownloadDirectory(self.download_directory())
        downloadRequest.stateChanged.connect(lambda state: self._on_download_state_changed(op, state))
        downloadRequest.accept()

    def _on_download_state_changed(self, op: DownloadOperation, state: DownloadState):
        handler = self._state_handlers.get(state)
        if handler:
            handler(op)

    def _on_download_completed(self, op: DownloadOperation):
        fname = op.downloadRequest.downloadFileName()
        full_path = os.path.join(self.download_directory(), fname)
        op.on_complete(fname if os.path.exists(full_path) else None)
        self.active_downloads.pop(op.url, None)
    
    def _on_download_interrupted(self, op: DownloadOperation):
        reason = op.downloadRequest.interruptReasonString()
        Feedback.showWarn(f"Image download was interrupted, reason: {reason}")
        op.on_complete(None)
        self.active_downloads.pop(op.url, None)
    
    def _on_download_cancelled(self, op: DownloadOperation):
        Feedback.showWarn("Image download was cancelled")
        op.on_complete(None)
        self.active_downloads.pop(op.url, None)
