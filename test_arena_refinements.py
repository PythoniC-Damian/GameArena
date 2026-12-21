from datetime import datetime, timedelta
from xml.etree import ElementTree
from werkzeug.datastructures import MultiDict
import pytest
from app import app, db, Tournament
from gamearena.settings_hub import parse_game_ids
from test_interface_contracts import player, client, token


def test_game_rows_preserve_missing_ids_and_reject_bad_input():
    old = {'PUBG': '123', 'Free Fire': '456'}
    fields = MultiDict([('game_name','PUBG'), ('game_id','789')])
    assert parse_game_ids(fields, old) == {'PUBG':'789', 'Free Fire':'456'}
    assert parse_game_ids({}, old) == old
    fields.add('game_name','PUBG')
    with pytest.raises(ValueError):
        parse_game_ids(fields, old)
    with pytest.raises(ValueError):
        parse_game_ids({'game_ids':'PUBG: 987\nbroken'}, old)
    assert old['PUBG'] == '123'


def test_registration_status_and_search_agree_and_deadlines_close_waiting_list():
    with app.app_context():
        viewer = client(player('arena_reader'))
        event = Tournament(name='Coastal Cup', game='Call of Duty Mobile', status='open',
                           entry_fee=0, prize=0, max_participants=8)
        db.session.add(event)
        db.session.commit()
        for path in ('/search?q=CODM','/tournaments?q=codm','/tournaments?status=preparing'):
            page = viewer.get(path)
            assert 'Coastal Cup' in page.text and 'In preparation' in page.text
        assert 'Coastal Cup' not in viewer.get('/tournaments?status=open').text
        page = viewer.get(f'/join-tournament/{event.id}')
        action = f'/tournament/{event.id}/waiting-list'
        assert viewer.post(action,data={'action':'join','csrf_token':token(page)}).status_code == 302
        assert 'Coastal Cup' in viewer.get('/dashboard').text
        event.match_time = datetime.utcnow()-timedelta(hours=1)
        db.session.commit()
        assert viewer.post(action,data={'action':'join','csrf_token':token(page)}).status_code == 409
        assert 'Coastal Cup' in viewer.get('/tournaments?status=closed').text
        assert 'Join free waiting list' not in viewer.get(f'/tournament/{event.id}').text


def test_only_public_pages_are_advertised():
    viewer=app.test_client()
    root=ElementTree.fromstring(viewer.get('/sitemap.xml').data)
    links = [node.text for node in root.findall('.//{*}loc')]
    assert app.config['PUBLIC_BASE_URL']+'/tournaments' in links
    assert all('/messages' not in link and '/wallet' not in link for link in links)
    assert '/sitemap.xml' in viewer.get('/robots.txt').text
    assert 'rel="canonical"' in viewer.get('/').text


def test_opening_alerts_only_notify_interested_players_with_notifications_enabled():
    from app import publish_registration, Notification, UserSettings
    from gamearena.models import TournamentInterest
    with app.test_request_context():
        yes, no = player('interested'), player('opted_out')
        db.session.add(UserSettings(user_id=no.id, tournament_notifications=False))
        event = Tournament(name='Opening cup',game='Free Fire',entry_fee=0,prize=0,max_participants=8,
                           status='open',match_time=datetime.utcnow()+timedelta(days=2))
        db.session.add(event)
        db.session.flush()
        for user in (yes,no):
            db.session.add(TournamentInterest(user_id=user.id,tournament_id=event.id))
        publish_registration(event, False)
        publish_registration(event, True)
        assert Notification.query.one().user_id == yes.id


def test_calendar_includes_only_public_schedule():
    with app.app_context():
        event = Tournament(name='Cup, Lagos\nATTENDEE:fake', game='Free Fire', status='open',
                           room_password='secret-placeholder', max_participants=32)
        db.session.add(event)
        db.session.commit()
        path = f'/tournament/{event.id}/calendar.ics'
        viewer = app.test_client()
        assert viewer.get(path).status_code == 404
        event.match_time = datetime(2030,1,2,19)
        db.session.commit()
        response = viewer.get(path)
        assert response.mimetype == 'text/calendar'
        assert 'DTSTART:20300102T190000Z' in response.text
        assert 'secret-placeholder' not in response.text and '\nATTENDEE:' not in response.text
