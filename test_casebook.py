import json
import tempfile
import unittest
from pathlib import Path
from app import execute
from engine import Index, draft, Queue, CATALOG
from evaluate import evaluate


class CaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = str(Path(self.temp.name)/'case.sqlite')
        self.index = Index('amber')
        self.q = Queue(self.path, self.index, 'amber')
        self.addCleanup(self.q.db.close)
        self.text = 'how many days of audit history?'

    def test_filtering_before_search(self):
        for team, expected in [('amber', '30'), ('blue', '90')]:
            idx = Index(team)
            self.assertTrue(all(d['team'] in (team, 'shared') and not d.get('retired')
                                for d in idx.docs))
            self.assertIn(expected, draft(idx, self.text)['steps'][0]['text'])
        with self.assertRaises(ValueError):
            Queue(self.path, self.index, 'blue')

    def test_replay_and_conflict(self):
        first = self.q.write('a', self.text)
        self.assertEqual(first, self.q.write('a', self.text))
        with self.assertRaises(ValueError):
            self.q.write('a', 'different')
        self.assertEqual(self.q.db.execute('SELECT count(*) FROM events').fetchone()[0], 1)

    def test_durable_approval(self):
        execute(dict(id='b', action='submit', text=self.text), 'amber', self.path)
        result = execute(dict(id='b', action='approve'), 'amber', self.path)
        self.assertEqual(result['state'], 'approved')
        with self.assertRaises(ValueError):
            self.q.write('b', approve=True)
        with self.assertRaises(KeyError):
            execute(dict(id='b', action='read'), 'blue', self.path)

    def test_stale(self):
        self.q.write('a', self.text)
        self.index.docs[-1]['steps'][0] = 'edited'
        self.assertEqual(self.q.write('a', approve=True)['state'], 'stale')

    def test_escalation(self):
        self.assertEqual(self.q.write('a', 'a pink elephant')['state'], 'escalated')
        with self.assertRaises(ValueError):
            self.q.write('a', approve=True)

    def test_selector_errors(self):
        def timeout(*args):
            raise TimeoutError
        for fn in [timeout, lambda *args: 'RET-B', lambda *args: 'made up']:
            self.assertEqual(draft(self.index, self.text, fn)['state'], 'escalated')

    def test_verbatim_citations(self):
        r = draft(self.index, self.text, lambda *args: 'RET-A')
        policy = next(d for d in json.loads(CATALOG.read_text()) if d['id'] == r['policy'])
        self.assertEqual([s['text'] for s in r['steps']], policy['steps'])

    def test_eval_regression(self):
        result = evaluate(False)
        self.assertGreaterEqual(result['correct'], 27)
        self.assertEqual(result['false_accepts'], 0)
