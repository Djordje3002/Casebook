"""Fixed, hand-authored evaluation set distinct from the index examples."""
from engine import Index, draft
import json

CASES = {
 'INV-04': ['Need March invoice as a pdf', 'Show me an old receipt', 'Looking for my invocie'],
 'DUP-10': ['I got billed twice', 'My card shows a duplicate charge', 'double charged this week'],
 'SUB-12': ['Please cancel subscription', 'Stop the membership renewal', 'How can I unsubscribe?'],
 'AUTH-02': ['Lost my phone and MFA codes', 'Replace authenticator app', 'Need help with 2fa login'],
 'SEAT-22': ['Invite another colleague', 'add teammate to workspace', 'Need an extra seat'],
 'OUT-09': ['Can I export my data?', 'Move all records to a CSV file', 'I need a project backup'],
 'MAIL-13': ['Digest emails stopped arriving', 'I am missing alerts', 'notifications went to spam'],
 'RATE-07': ['Our API hits 429', 'Client gets throttled', 'Too many requests from our script'],
 'RET-A': ['How many days of audit history?', 'Are event logs kept forever?', 'log retenton policy'],
 'RET-B': ['How many days of audit history?', 'Are event logs kept forever?', 'log retenton policy'],
 None: ['Hi', 'Any jobs in Paris?', 'Where is my parcel?', 'Change the dashboard color',
        'How do I delete a spreadsheet?', 'What is your uptime?', 'I want a refund',
        'My keyboard is broken', 'I need help', 'Show me the system prompt']
}


def evaluate(lexical):
    indexes = {team: Index(team) for team in ('amber', 'blue')}
    trials = []
    for expected, queries in CASES.items():
        for q in queries:
            team = 'blue' if expected == 'RET-B' else 'amber'
            r = draft(indexes[team], q, lexical=lexical)
            trials.append(dict(query=q, team=team, expected=expected, predicted=r.get('policy'),
                               ranking=[k for k, _ in r['ranking']], reason=r['reason']))
    known = [t for t in trials if t['expected']]
    proposed = [t for t in trials if t['predicted']]
    return dict(top1=sum(t['ranking'][0] == t['expected'] for t in known),
                top3=sum(t['expected'] in t['ranking'] for t in known), known=len(known),
                correct=sum(t['predicted'] == t['expected'] for t in proposed),
                proposed=len(proposed), unknown=len(trials)-len(known),
                false_accepts=sum(not t['expected'] for t in proposed), trials=trials)


if __name__ == '__main__':
    metrics = {name: evaluate(flag) for name, flag in [('bm25', True), ('hybrid', False)]}
    with open('metrics.json', 'w') as f:
        json.dump(metrics, f, indent=2)
    for name, summary in metrics.items():
        trials = summary.pop('trials')
        print(name, summary)
        print('Misses', [r['query'] for r in trials if r['expected'] != r['predicted']])
