#!/usr/bin/env python3
from pyrogram.filters import create
from pyrogram.enums import ChatType

from bot import user_data, OWNER_ID, config_dict
from bot.helper.telegram_helper.message_utils import chat_info


class CustomFilters:

    async def owner_filter(self, _, message):
        user = message.from_user or message.sender_chat
        uid = user.id if user else 0
        return uid == OWNER_ID

    owner = create(owner_filter)

    async def authorized_user(self, _, message):
        user = message.from_user or message.sender_chat
        uid = user.id if user else 0

        if uid != OWNER_ID and uid in user_data and user_data[uid].get('is_blacklist', False):
            return False

        # Commands in this set are privileged and must never become available
        # to ordinary members merely because their chat is authorized.
        if message.text and uid != OWNER_ID and not (uid in user_data and user_data[uid].get('is_sudo', False)):
            command_name = message.text.split(maxsplit=1)[0].lstrip('/').split('@', 1)[0].lower()
            suffix = str(config_dict.get('CMD_SUFFIX', '')).lower()
            privileged_commands = {
                f'users{suffix}',
                f'authorize{suffix}', f'a{suffix}',
                f'unauthorize{suffix}', f'ua{suffix}',
                f'blacklist{suffix}', f'bl{suffix}',
                f'rmblacklist{suffix}', f'rbl{suffix}',
                f'addsudo{suffix}', f'rmsudo{suffix}',
                f'restart{suffix}', f'r{suffix}', 'restartall',
                f'log{suffix}',
                f'shell{suffix}',
                f'eval{suffix}', f'exec{suffix}', f'clearlocals{suffix}',
                f'bsetting{suffix}', f'bs{suffix}',
                f'cancelall{suffix}', 'cancellallbot',
                f'broadcast{suffix}', f'bc{suffix}',
                f'gdclean{suffix}', f'gc{suffix}',
                'exportsession',
            }
            if command_name in privileged_commands:
                return False

        is_owner_or_sudo = bool(uid == OWNER_ID or (uid in user_data and user_data[uid].get('is_sudo', False)))
        if is_owner_or_sudo:
            return True

        if uid in user_data and user_data[uid].get('is_auth', False) and message.chat.type != ChatType.PRIVATE:
            return True

        auth_chat = False
        chat_id = message.chat.id
        if chat_id in user_data and user_data[chat_id].get('is_auth', False):
            topic_ids = user_data[chat_id].get('topic_ids', [])
            if len(topic_ids) == 0:
                auth_chat = True
            elif (thread_id := getattr(message, 'message_thread_id', None)) and thread_id in topic_ids:
                auth_chat = True
            elif (is_forum := message.reply_to_message) and ((is_forum.text is None and is_forum.caption is None and is_forum.id in topic_ids)
                or ((is_forum.text or is_forum.caption) and ((not is_forum.reply_to_top_message_id and is_forum.reply_to_message_id in topic_ids)
                or (is_forum.reply_to_top_message_id in topic_ids)))):
                auth_chat = True

        if message.chat.type in (ChatType.PRIVATE, ChatType.BOT) and not is_owner_or_sudo and not (uid in user_data and user_data[uid].get('is_auth', False)):
            try:
                from bot.helper.telegram_helper.message_utils import sendMessage, chat_info
                from bot.helper.telegram_helper.button_build import ButtonMaker
                btn = ButtonMaker()
                for c_id, c_data in user_data.items():
                    if isinstance(c_id, int) and c_id < 0 and c_data.get('is_auth', False):
                        chat_obj = await chat_info(str(c_id))
                        if chat_obj:
                            inv_link = (
                                f"https://t.me/{chat_obj.username}"
                                if getattr(chat_obj, 'username', None)
                                else getattr(chat_obj, 'invite_link', None)
                            )
                            if inv_link:
                                btn.ubutton("Join Group", inv_link)
                                break
                markup = btn.build_menu(1) if getattr(btn, 'buttons', None) else None
                await sendMessage(
                    message,
                    "<b>Bot commands are available only in our Authorized Group.</b>\n\n"
                    "Please join the group below and use the bot commands there.",
                    markup
                )
            except Exception as exc:
                LOGGER.warning(f"Unable to send PM authorization notice: {exc}")
            return False

        return auth_chat

    authorized = create(authorized_user)

    async def authorized_usetting(self, _, message):
        user = message.from_user or message.sender_chat
        uid = user.id if user else 0
        chat_id = message.chat.id
        isExists = False
        if uid == OWNER_ID or (uid in user_data and (user_data[uid].get('is_auth', False) or user_data[uid].get('is_sudo', False))) or (chat_id in user_data and user_data[chat_id].get('is_auth', False)):
            isExists = True
        elif message.chat.type == ChatType.PRIVATE and uid != 0:
            for channel_id in user_data:
                if not (user_data[channel_id].get('is_auth') and str(channel_id).startswith('-100')):
                    continue
                try:
                    if await (await chat_info(str(channel_id))).get_member(uid):
                        isExists = True
                        break
                except:
                    continue
        return isExists

    authorized_uset = create(authorized_usetting)

    async def sudo_user(self, _, message):
        user = message.from_user or message.sender_chat
        uid = user.id if user else 0
        return bool(uid == OWNER_ID or (uid in user_data and user_data[uid].get('is_sudo', False)))

    sudo = create(sudo_user)

    async def blacklist_user(self, _, message):
        user = message.from_user or message.sender_chat
        uid = user.id if user else 0
        return bool(uid != OWNER_ID and uid in user_data and user_data[uid].get('is_blacklist', False))

    blacklisted = create(blacklist_user)
