"""Scoped settings saves keep other categories unchanged."""
import re
from urllib.parse import urlparse
from flask import request, redirect, url_for, flash, abort
from flask_login import current_user
from gamearena.extensions import db
from gamearena.models import User

SECTIONS = {
 'account':('Account','Username, email, photo and bio','user'),
 'privacy':('Privacy & security','Profile visibility, messages and blocked players','shield'),
 'notifications':('Notifications','Tournament, payment and chat updates','bell'),
 'gaming':('Gaming','Preferred games and game IDs','trophy'),
 'appearance':('Appearance & accessibility','Light/dark theme, motion and text size','settings'),
 'language':('Language','Choose your interface language','chat'),
 'data':('Account data & support','Export data, account requests and help','download'),
}


def save_section(section, preferences):
    if current_user.suspended: abort(403)
    def back(message, category='error'):
        flash(message,category);return redirect(url_for('settings',section=section))
    if section=='account':
        username=request.form.get('username','').strip();bio=request.form.get('bio','').strip()
        avatar=request.form.get('avatar_url',current_user.avatar_url or '').strip()
        if not re.fullmatch(r'[A-Za-z0-9_]{3,150}',username):return back('Username must be 3-150 letters, numbers, or underscores.')
        if User.query.filter(db.func.lower(User.username)==username.lower(),User.id!=current_user.id).first():return back('That username is already in use.')
        if len(bio)>500 or len(avatar)>500:return back('Profile information is too long.')
        if avatar and avatar!=current_user.avatar_url:
            parsed=urlparse(avatar)
            if not (avatar.startswith('/static/') and '..' not in parsed.path.split('/') or parsed.scheme=='https' and parsed.hostname=='images.unsplash.com' and not parsed.username and not parsed.password):
                return back('Choose a supported profile photo.')
        current_user.username=username;current_user.bio=bio or None;current_user.avatar_url=avatar or None
    elif section in {'notifications','privacy','appearance'}:
        fields={'notifications':('tournament_notifications','match_notifications','wallet_notifications','chat_notifications','marketing_notifications'),
                'privacy':('profile_public','allow_direct_messages'),'appearance':('reduce_motion','larger_text')}[section]
        if section=='appearance':
            theme=request.form.get('theme',preferences.theme)
            if theme not in {'dark','light','system'}:return back('Choose Dark, Light or System default.')
            preferences.theme=theme
        for field in fields:setattr(preferences,field,request.form.get(field)=='on')
        if section=='notifications':
            if request.form.get('chat_controls')=='split':
                preferences.private_chat_notifications=request.form.get('private_chat_notifications')=='on'
                preferences.group_chat_notifications=request.form.get('group_chat_notifications')=='on'
                preferences.chat_notifications=preferences.private_chat_notifications or preferences.group_chat_notifications
            else:
                preferences.private_chat_notifications=preferences.chat_notifications
                preferences.group_chat_notifications=preferences.chat_notifications
    elif section=='gaming':
        try:
            ids = parse_game_ids(request.form, preferences.game_ids)
        except ValueError as error:
            return back(str(error))
        preferences.preferred_games=list(dict.fromkeys(value.strip() for value in request.form.getlist('preferred_games') if 0<len(value.strip())<=100))[:10]
        preferences.game_ids = ids
    else:abort(405)
    db.session.commit()
    return back('Settings updated.','success')


def parse_game_ids(form, existing):
    # Merge named rows so a partial submission cannot erase hidden games.
    if 'game_name' in form or 'game_id' in form:
        names, values = form.getlist('game_name'), form.getlist('game_id')
        if len(names) != len(values):
            raise ValueError('Game IDs were incomplete. Your saved IDs are unchanged.')
        pairs = zip(names, values)
        result = dict(existing or {})
    elif 'game_ids' in form:
        pairs = []
        for line in form['game_ids'].splitlines():
            if not line.strip():
                continue
            game, _, value = line.partition(':')
            if not value.strip():
                raise ValueError('Each game needs a name and ID. Your saved IDs are unchanged.')
            pairs.append((game, value))
        result = {}
    else:
        return existing or {}
    seen = set()
    for game, value in pairs:
        game, value = game.strip(), value.strip()
        if not game and not value:
            continue
        if not game or len(game)>100 or len(value)>150 or game.casefold() in seen:
            raise ValueError('Use a distinct game name and an ID of up to 150 characters per game.')
        seen.add(game.casefold())
        if value:
            result[game] = value
        else:
            result.pop(game, None)
    if len(result)>20:
        raise ValueError('You can save up to 20 game IDs. Your saved IDs are unchanged.')
    return result
