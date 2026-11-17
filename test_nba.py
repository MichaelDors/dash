"""NBA status normalization and isolation when the selected league changes."""
import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch
from sports import NBAProvider, NBA_TEAMS, MLB_TEAMS, SportsManager


def event(state='in', name='STATUS_IN_PROGRESS', period=2, **kind):
    return {'id': '401000001', 'date': '2026-10-26T23:00Z',
            'status': {'period': period, 'displayClock': '10:51',
                       'type': {'name': name, 'state': state, **kind}},
            'competitions': [{'competitors': [
                {'homeAway': 'home', 'team': {'id': '2'}, 'score': '42'},
                {'homeAway': 'away', 'team': {'id': '13'}, 'score': '40',
                 'records': [{'type': 'total', 'summary': '2-0'}]}],
                'venue': {'fullName': 'Boston'}}]}


class NBATests(unittest.TestCase):
    def test_live_pregame_halftime_overtime_and_special_statuses(self):
        p = NBAProvider()
        game = p.normalize_game(event())
        self.assertEqual(game['status_text'], 'Q2 · 10:51')
        self.assertEqual((game['away']['score'], game['home']['score']), (40, 42))
        self.assertEqual(game['away']['record'], '2-0')
        self.assertEqual(game['home']['league'], 'nba')
        self.assertIsNone(p.normalize_game(event('pre', period=0))['home']['score'])
        self.assertEqual(p.normalize_game(event(period=6))['status_text'], 'OT2 · 10:51')
        self.assertEqual(p.normalize_game(event(name='STATUS_HALFTIME', shortDetail='Halftime'))['status_text'], 'Halftime')
        for name, expected in [('STATUS_FINAL', 'final'), ('STATUS_POSTPONED', 'postponed'),
                               ('STATUS_CANCELED', 'cancelled'), ('STATUS_DELAYED', 'delayed')]:
            self.assertEqual(p.normalize_game(event('post', name))['status'], expected)
        unknown = event(); unknown['competitions'][0]['competitors'][0]['team']['id'] = '999'
        with self.assertRaises(ValueError): p.normalize_game(unknown)

    def test_two_day_schedule_carries_only_active_games_and_deduplicates(self):
        p = NBAProvider()
        final = event('post', 'STATUS_FINAL'); final['id'] = '2'
        p._request = MagicMock(side_effect=[{'events': [event(), final]}, {'events': []}])
        self.assertEqual([g['id'] for g in p.fetch_schedule('2026-10-27')], [401000001])
        self.assertEqual(p._request.call_args_list[0].args[1]['dates'], '20261026')
        p._request = MagicMock(return_value={})
        with self.assertRaises(ValueError): p.fetch_schedule('2026-10-27')

    def test_oled_uses_basketball_phase_and_league(self):
        from dash_app import _sports_oled_summary
        game = NBAProvider().normalize_game(event(period=5))
        summary = _sports_oled_summary({'league': 'nba', 'selected_game': game, 'games': [game]})
        self.assertIn('OT1', summary['header'])
        self.assertTrue(summary['footer'].startswith('NBA'))
        self.assertEqual(_sports_oled_summary({'league': 'nba'})['header'], 'NBA')

    def test_fixed_origin_timeout_size_and_keyless_request(self):
        response = MagicMock(); response.__enter__.return_value = response
        response.read.return_value = b'{"events":[]}'
        with patch('sports.urlopen', return_value=response) as fetch:
            self.assertEqual(NBAProvider().fetch_schedule('2026-10-26'), [])
        self.assertEqual(fetch.call_args.kwargs['timeout'], 8)
        self.assertTrue(fetch.call_args.args[0].full_url.startswith('https://site.api.espn.com/apis/site/v2/sports/basketball/nba/scoreboard?'))
        response.read.assert_called_with(3 * 1024 * 1024 + 1)

    def test_switch_resets_cache_persists_nba_and_discards_inflight_mlb(self):
        with tempfile.TemporaryDirectory() as directory:
            mlb = MagicMock(); mlb.fetch_teams.return_value = copy.deepcopy(MLB_TEAMS)
            manager = SportsManager(Path(directory), provider=mlb)
            manager.update_config({'favorite_team_ids': [147]})
            def switch(date, teams):
                manager.update_config({'league': 'nba', 'favorite_team_ids': [13]})
                return [{'id': 1}]
            mlb.fetch_schedule.side_effect = switch
            self.assertFalse(manager._refresh())
            payload = manager.get_payload()
            self.assertEqual(payload['games'], [])
            self.assertEqual(payload['league'], 'nba')
            self.assertEqual(len(payload['teams']), 30)
            self.assertTrue(all(t['id'] in NBA_TEAMS for t in payload['teams']))
            self.assertEqual(SportsManager(Path(directory)).get_config()['favorite_team_ids'], [13])
            nba = MagicMock(); nba.fetch_teams.return_value = copy.deepcopy(NBA_TEAMS)
            nba.fetch_schedule.return_value = [NBAProvider().normalize_game(event())]
            manager._provider = nba
            self.assertTrue(manager._refresh())
            self.assertEqual(manager.get_payload()['refresh_seconds'], 30)
            nba.fetch_schedule.side_effect = OSError('offline')
            self.assertFalse(manager._refresh())
            self.assertTrue(manager.get_payload()['stale'])
            manager.update_config({'league': 'mlb'})
            self.assertEqual(manager.get_config()['favorite_team_ids'], [])
            self.assertEqual(manager.get_payload()['games'], [])


if __name__ == '__main__': unittest.main()
