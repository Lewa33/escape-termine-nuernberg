import json
import tempfile
import unittest
import urllib.error
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock, patch

import escape_room_slots as app


def slot(day, time='16:00', capacity=1):
    return {'date': day, 'startTime': time, 'remainingCapacity': capacity}


class FetchTests(unittest.TestCase):
    def test_waits_for_retry_after_on_rate_limit(self):
        limited = urllib.error.HTTPError('url', 429, 'Too Many Requests', {'Retry-After': '30'}, None)
        ok = MagicMock()
        ok.__enter__.return_value.read.return_value = b'{"slots": []}'
        with patch.object(app.urllib.request, 'urlopen', side_effect=[limited, ok]), \
             patch.object(app.time, 'sleep') as sleep, patch('builtins.print'):
            self.assertEqual(app.api_request('/x'), {'slots': []})
        sleep.assert_called_once_with(32)

    def test_other_http_errors_are_not_retried(self):
        broken = urllib.error.HTTPError('url', 500, 'Server Error', {}, None)
        with patch.object(app.urllib.request, 'urlopen', side_effect=broken), patch.object(app.time, 'sleep') as sleep:
            with self.assertRaises(urllib.error.HTTPError):
                app.api_request('/x')
        sleep.assert_not_called()

    def test_pages_from_last_date_and_skips_duplicates(self):
        first = [slot(f'2027-01-{d:02d}') for d in range(1, 26)] + [slot(f'2027-01-{d:02d}', '18:00') for d in range(1, 26)]
        first.sort(key=lambda s: (s['date'], s['startTime']))
        second = [slot('2027-01-25', '18:00'), slot('2027-01-26'), slot('2027-01-27', capacity=0)]
        pages = [{'slots': first, 'reachedHorizon': False}, {'slots': second, 'reachedHorizon': True}]
        with patch.object(app, 'api_request', side_effect=pages) as request, patch.object(app.time, 'sleep'):
            found = app.freie_slots('raum', date(2027, 1, 1), date(2027, 12, 31))
        self.assertIn('fromDate=2027-01-25', request.call_args_list[1].args[0])
        self.assertEqual(len(found), 51)
        self.assertNotIn('2027-01-27', [s['date'] for s in found])

    def test_stops_after_end_date_and_filters_range(self):
        page = {'slots': [slot('2027-01-01'), slot('2027-02-01'), slot('2027-03-01')], 'reachedHorizon': False}
        with patch.object(app, 'api_request', return_value=page) as request:
            found = app.freie_slots('raum', date(2027, 1, 15), date(2027, 2, 15))
        request.assert_called_once()
        self.assertEqual([s['date'] for s in found], ['2027-02-01'])

    def test_rooms_keep_legacy_ids_and_skip_other_cities(self):
        rooms = {'locations': [
            {'id': 'loc-bamberg', 'address': 'Luitpoldstraße 17', 'rooms': [
                {'slug': 'tomb-hunter', 'name': 'Tomb Hunter', 'minPlayers': 2, 'maxPlayers': 6}]},
            {'id': 'loc-nbg-zentrum', 'address': 'Bucher Straße 76', 'rooms': [
                {'slug': 'legenden-der-zauberakademie-teil-1', 'name': 'Legenden der Zauberakademie · Teil 1',
                 'minPlayers': 4, 'maxPlayers': 8},
                {'slug': 'neuer-raum', 'name': 'Neuer Raum', 'minPlayers': 2, 'maxPlayers': 5}]},
        ]}
        free = {'legenden-der-zauberakademie-teil-1': [slot('2027-01-22', '14:00')], 'neuer-raum': []}
        facts = {}
        with patch.object(app, 'api_request', return_value=rooms), \
             patch.object(app, 'freie_slots', side_effect=lambda s, a, b: free[s]), patch.object(app.time, 'sleep'):
            names, slots = app.alle_freien_termine(date(2027, 1, 1), date(2027, 12, 31), facts)
        self.assertEqual(set(names), {'12242', 'neuer-raum'})
        self.assertEqual(slots, [{'zimmer_id': '12242', 'zimmer': 'Legenden der Zauberakademie · Teil 1',
                                  'datum': '2027-01-22', 'uhrzeit': '14:00', 'frei': 8, 'gesamt': 8,
                                  'min_spieler': 4}])
        self.assertEqual(facts['12242'], {'Standort': 'Bucher Straße 76'})
        self.assertEqual(app.zimmer_seite('12242'),
                         'https://finest-escape.de/buchen/legenden-der-zauberakademie-teil-1')
        self.assertEqual(app.zimmer_seite('neuer-raum'), 'https://finest-escape.de/buchen/neuer-raum')


class RoomOverviewTests(unittest.TestCase):

    def test_renderer_escapes_every_api_value_and_keeps_new_badge(self):
        unsafe = '\"><img src=x onerror=alert(1)>'
        slot = {'zimmer_id': unsafe, 'zimmer': unsafe, 'datum': '2026-11-05',
                'uhrzeit': '16:00', 'frei': unsafe, 'gesamt': unsafe, 'min_spieler': unsafe}
        with tempfile.TemporaryDirectory() as tmp, patch.object(app, 'HTML_DATEI', Path(tmp)/'index.html'):
            app.schreibe_html({unsafe: unsafe, '12242': 'Zauberakademie'}, [slot],
                             {app.termin_schluessel(slot)}, unsafe, date(2026, 11, 4),
                             date(2026, 11, 6), {unsafe: {'Standort': unsafe, 'Alter': unsafe}})
            page = app.HTML_DATEI.read_text()
        self.assertNotIn('<img', page)
        self.assertIn('&lt;img', page)
        self.assertIn('<b>NEU</b>', page)
        self.assertIn('Zauberakademie (nichts frei)', page)
        self.assertIn('name="robots" content="noindex"', page)
        self.assertNotIn('<script src=', page)
        self.assertNotIn('fetch(', page)
        self.assertNotIn('api.quinbook.com', page)
        self.assertNotIn('XMLHttpRequest', page)

    def test_legacy_state_keys(self):
        self.assertEqual(app.termin_schluessel({'datum':'2026-11-05', 'uhrzeit':'16:00'}),
                         ('12242', '2026-11-05', '16:00'))

    def test_only_monitored_room_notifies_and_state_stays_compatible(self):
        slots = [dict(zimmer_id=zid, zimmer=zid, datum='2026-11-05', uhrzeit='16:00',
                      frei=6, gesamt=6, min_spieler=2) for zid in ['12242', '17163']]
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp)/'state.json'
            message = Path(tmp)/'message.txt'
            state.write_text(json.dumps({'termine': [{'datum':'2026-11-04', 'uhrzeit':'16:00'}]}))
            original = state.read_bytes()
            with patch.object(app, 'STAND_DATEI', state), patch.object(app, 'NACHRICHT_DATEI', str(message)), \
                 patch.object(app, 'alle_freien_termine', return_value=({'12242':'Zauberakademie', '17163':'Vecnas Game'}, slots)), \
                 patch.object(app, 'schreibe_html'), patch.object(app, 'nachricht_text', return_value='message') as notification:
                app.taeglicher_lauf(120, senden=False)
                self.assertEqual(state.read_bytes(), original)
                self.assertFalse(message.exists())
                notification.reset_mock()
                app.taeglicher_lauf(120, senden=True)
                self.assertEqual([t['zimmer_id'] for t in notification.call_args.args[0]], ['12242'])
            saved = json.loads(state.read_text())
            self.assertEqual(set(saved), {'abgefragt_um', 'zimmer', 'termine'})
            self.assertEqual(saved['termine'], slots)


if __name__ == '__main__':
    unittest.main()
