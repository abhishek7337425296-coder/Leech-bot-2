from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.enums import ButtonStyle

EMOJI_BLUE = 5440389890787281213
EMOJI_GREEN = 5355142851615283756

GREEN_KEYWORDS = [
    'download', 'start', 'activate', 'activated', 'done', 'save', 'submit',
    'confirm', 'yes', 'enable', 'true', 'accept', 'ok', 'add', 'join', 'link',
    'generate', 'view', 'select', 'proceed', 'continue'
]

def _get_button_style_and_emoji(key):
    k_lower = key.strip().lower()
    for kw in GREEN_KEYWORDS:
        if kw in k_lower:
            return ButtonStyle.SUCCESS, EMOJI_GREEN
    return ButtonStyle.PRIMARY, EMOJI_BLUE


class ButtonMaker:
    def __init__(self):
        self.__button = []
        self.__header_button = []
        self.__first_body_button = []
        self.__last_body_button = []
        self.__footer_button = []

    def ubutton(self, key, link, position=None, style=None, icon_custom_emoji_id=None, no_emoji=False):
        def_style, def_emoji = _get_button_style_and_emoji(key)
        btn_style = style if style is not None else def_style
        btn_emoji = None if no_emoji else (icon_custom_emoji_id if icon_custom_emoji_id is not None else def_emoji)
        btn = InlineKeyboardButton(text=key, url=link, style=btn_style, icon_custom_emoji_id=btn_emoji)
        if not position:
            self.__button.append(btn)
        elif position == 'header':
            self.__header_button.append(btn)
        elif position == 'f_body':
            self.__first_body_button.append(btn)
        elif position == 'l_body':
            self.__last_body_button.append(btn)
        elif position == 'footer':
            self.__footer_button.append(btn)

    def ibutton(self, key, data, position=None, style=None, icon_custom_emoji_id=None, no_emoji=False):
        def_style, def_emoji = _get_button_style_and_emoji(key)
        btn_style = style if style is not None else def_style
        btn_emoji = None if no_emoji else (icon_custom_emoji_id if icon_custom_emoji_id is not None else def_emoji)
        btn = InlineKeyboardButton(text=key, callback_data=data, style=btn_style, icon_custom_emoji_id=btn_emoji)
        if not position:
            self.__button.append(btn)
        elif position == 'header':
            self.__header_button.append(btn)
        elif position == 'f_body':
            self.__first_body_button.append(btn)
        elif position == 'l_body':
            self.__last_body_button.append(btn)
        elif position == 'footer':
            self.__footer_button.append(btn)

    def build_menu(self, b_cols=1, h_cols=8, fb_cols=2, lb_cols=2, f_cols=8):
        menu = [self.__button[i:i+b_cols]
                for i in range(0, len(self.__button), b_cols)]
        if self.__header_button:
            if len(self.__header_button) > h_cols:
                header_buttons = [self.__header_button[i:i+h_cols]
                                  for i in range(0, len(self.__header_button), h_cols)]
                menu = header_buttons + menu
            else:
                menu.insert(0, self.__header_button)
        if self.__first_body_button:
            if len(self.__first_body_button) > fb_cols:
                [menu.append(self.__first_body_button[i:i+fb_cols])
                 for i in range(0, len(self.__first_body_button), fb_cols)]
            else:
                menu.append(self.__first_body_button)
        if self.__last_body_button:
            if len(self.__last_body_button) > lb_cols:
                [menu.append(self.__last_body_button[i:i+lb_cols])
                 for i in range(0, len(self.__last_body_button), lb_cols)]
            else:
                menu.append(self.__last_body_button)
        if self.__footer_button:
            if len(self.__footer_button) > f_cols:
                [menu.append(self.__footer_button[i:i+f_cols])
                 for i in range(0, len(self.__footer_button), f_cols)]
            else:
                menu.append(self.__footer_button)
        return InlineKeyboardMarkup(menu)
