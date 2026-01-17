# -*- coding: utf-8 -*-
# Interface passed to browser, for receiving its result

# This files is part of anki-web-browser addon
# @author ricardo saturnino
# ------------------------------------------------

import re
from typing import Callable, Optional

from PyQt6.QtCore import QUrl
from PyQt6.QtGui import QImage


from .core import Feedback
from .config.main import config_service as cfgService


class ResultHandler:
    """
        Handles actions from the browser, that is, the assignment from the browser to Anki
    """

    def __init__(self) -> None:
        self._config = cfgService.getConfig()

    @classmethod
    def get_media_location(cls):
        raise NotImplementedError("Method must be replaced")

    def create_image_from_url(self, url: QUrl, callback: Callable[[Optional[str]], None]):
        raise NotImplementedError("Method must be replaced")

    def handle_selection(self, url: QUrl, isUrl: bool, callback: Callable[[Optional[str]], None]):
        """
            Callback from the web browser.
            Invoked when there is a selection coming from the browser. It needs to be delivered to a given field
        """

        if isUrl:
             self._handle_url_selection(url, callback)
        else:
            callback(self._handle_text_selection(url))

    def _handle_url_selection(self, value: QUrl, callback: Callable[[Optional[str]], None]):
        """
        Imports an image from the link 'value' to the collection.
        Adds this new img tag to the given field in the current note"""

        url = value.toString() if value else ''
        Feedback.log("Selected from browser: {} || ".format(url))
        
        def on_image_created(img_reference: Optional[str]):
            if (not img_reference):
                return None

            Feedback.log('handleUrlSelection.imgReference: ' + img_reference)

            self._process_pos_import(img_reference)
            result = "<div class='webb_insert'>{}</div>".format(img_reference)
            callback(result)

        self.create_image_from_url(value, on_image_created)
        
    def _process_pos_import(self, img_reference: str):
        img_tag_match = re.compile('<img src="(.+)"( )*/?>').match(img_reference)

        if not img_tag_match:
            Feedback.showWarn("It was not possible to import given image")
            return

        file_name = img_tag_match.group(1)
        file_path = "%s/%s" % (ResultHandler.get_media_location(), file_name)

        im = QImage(file_path)
        original_image = im
        Feedback.log('Image dim: %d:%d' % (im.width(), im.height()))

        if self._config.imgMaxWidth and im.width() > self._config.imgMaxWidth:
            im = im.scaledToWidth(self._config.imgMaxWidth)
        if self._config.imgMaxHeight and im.height() > self._config.imgMaxHeight:
            im = im.scaledToHeight(self._config.imgMaxHeight)
        if im is not original_image:
            im.save(file_path)
            Feedback.log('New dim: %d:%d' % (im.width(), im.height()))

    def _handle_text_selection(self, value) -> Optional[str]:
        """Adds the selected value to the given field of the current note"""

        new_value = "<div class='webb_insert'>{}</div>".format(value)
        return new_value
