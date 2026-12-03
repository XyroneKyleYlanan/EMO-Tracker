"""Builds tcer.html (the Test Case Execution Records of the November 20, 2026 usability test)
from tcer-data.json. Run: python3 make-tcer.py  (from this folder). Fill the "results" in
tcer-data.json from the answered task sheets; anything left empty prints as a blank to fill.

TCER follows IBM Engineering Test Management: each test case execution record links a test
case to a test plan, a test environment and a tester, and running it gives an actual result
and a verdict (execution state)."""
import html
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, 'tcer-data.json'), encoding='utf-8'))
e = lambda s: html.escape(str(s), quote=False)
BLANK = '<span class="blank"></span>'

VERDICTS = {'Yes': 'Passed', 'With help': 'Passed with assistance', 'No': 'Failed', 'Blocked': 'Blocked'}


def cell(v):
    return e(v) if v not in (None, '') else BLANK


def verdict(r):
    return VERDICTS.get(r.get('completed') or '', '')


tests, results = D['tests'], {str(k): v for k, v in D['results'].items()}
rows, summary_rows = [], []
for t in tests:
    r = results.get(str(t['n']), {})
    v = verdict(r)
    rid, tc = f"TCER-{t['n']:02d}", f"TC-{t['n']:02d}"
    tester = D['testers'][t['role']]
    env = D['environment_by_role'][t['role']]
    rows.append(
        f"<tr><td class=c style=\"white-space:nowrap\">{rid}</td><td><b>{tc}</b> {e(t['task'])}</td><td>{e(tester)}</td><td class=c>{env}</td>"
        f"<td>{e(t['expected'])}</td><td>{cell(r.get('actual'))}</td>"
        f"<td class=c>{e(v) if v else '&#9744; Passed<br>&#9744; Passed with assistance<br>&#9744; Failed<br>&#9744; Blocked'}</td>"
        f"<td class=c>{cell(r.get('duration'))}</td><td class=c>{cell(r.get('ease'))}</td>"
        f"<td class=c>{cell(r.get('defect')) if not v or r.get('defect') else 'None'}</td><td>{cell(r.get('comments')) if not v or r.get('comments') else 'None'}</td></tr>")
    summary_rows.append(
        f"<tr><td class=c style=\"white-space:nowrap\">{rid}</td><td>{e(t['role'])}</td><td>{e(t['short'])}</td><td class=c>{e(v) if v else BLANK}</td>"
        f"<td class=c>{cell(r.get('duration'))}</td><td class=c>{cell(r.get('ease'))}</td></tr>")

# Execution summary (computed only from results that are filled in)
roles = ['Administrator', 'Officer', 'Staff']
def stats(subset):
    rs = [results.get(str(t['n']), {}) for t in subset]
    done = [r for r in rs if r.get('completed')]
    n = len(subset)
    c = lambda k: sum(1 for r in done if r.get('completed') == k)
    passed, helped, failed, blocked = c('Yes'), c('With help'), c('No'), c('Blocked')
    durs = [float(r['duration']) for r in done if r.get('duration') not in (None, '')]
    eases = [float(r['ease']) for r in done if r.get('ease') not in (None, '')]
    pct = lambda x: f'{100 * x / len(done):.1f}%' if done else BLANK
    return {
        'n': n, 'attempted': len(done) if done else BLANK, 'passed': passed if done else BLANK, 'helped': helped if done else BLANK,
        'failed': failed if done else BLANK, 'blocked': blocked if done else BLANK,
        'completion': pct(passed), 'completion_help': pct(passed + helped), 'error': pct(helped + failed + blocked),
        'avg_dur': f'{sum(durs) / len(durs):.1f}' if durs else BLANK, 'avg_ease': f'{sum(eases) / len(eases):.2f}' if eases else BLANK,
    }
srows, srows_short = '', ''
for label, subset in [(r, [t for t in tests if t['role'] == r]) for r in roles] + [('All test cases', tests)]:
    s = stats(subset)
    b = ' style="font-weight:bold"' if label == 'All test cases' else ''
    srows += (f"<tr{b}><td>{label}</td><td class=c>{s['n']}</td><td class=c>{s['attempted']}</td><td class=c>{s['passed']}</td><td class=c>{s['helped']}</td>"
              f"<td class=c>{s['failed']}</td><td class=c>{s['blocked']}</td><td class=c>{s['completion']}</td><td class=c>{s['completion_help']}</td>"
              f"<td class=c>{s['error']}</td><td class=c>{s['avg_dur']}</td><td class=c>{s['avg_ease']}</td></tr>")
    # Narrower summary for the paper's Table 4.6 (fits a portrait page); the full TCER keeps every column.
    srows_short += (f"<tr{b}><td>{label}</td><td class=c>{s['n']}</td><td class=c>{s['passed']}</td><td class=c>{s['helped']}</td>"
                    f"<td class=c>{s['failed']}</td><td class=c>{s['blocked']}</td><td class=c>{s['completion']}</td>"
                    f"<td class=c>{s['avg_dur']}</td><td class=c>{s['avg_ease']}</td></tr>")

filled = sum(1 for t in tests if results.get(str(t['n']), {}).get('completed'))
# Two empty defect rows to write in by hand, only while results are still missing.
drows = ''.join(
    f"<tr><td class=c>{e(d['id'])}</td><td class=c>{e(d['found_in'])}</td><td>{e(d['description'])}</td><td class=c>{e(d['severity'])}</td><td>{e(d['status'])}</td></tr>"
    for d in D['defects']) + ('<tr><td class=c colspan=5>None. No defects were found during execution.</td></tr>' if filled == len(tests) and not D['defects'] else '' if filled == len(tests) else ''.join(
    f"<tr><td class=c>DEF-{i:02d}</td><td>{BLANK}</td><td>{BLANK}</td><td>{BLANK}</td><td>{BLANK}</td></tr>" for i in range(len(D['defects']) + 1, len(D['defects']) + 3)))

envs = ''.join(f"<tr><td class=c>{e(k)}</td><td>{e(v)}</td></tr>" for k, v in D['environments'].items())
states = ''.join(f"<tr><td><b>{e(k)}</b></td><td>{e(v)}</td></tr>" for k, v in D['states'].items())
status_note = ('' if filled == len(tests) else
               f'<p class="warn">Results filled in: {filled} of {len(tests)}. Blanks are waiting for the answered task sheets.</p>')

page = f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>EMO Tracker Test Case Execution Records (TCER)</title>
<style>
  @page {{ size: Letter landscape; margin: 0.5in 0.5in; }}
  body {{ font-family: Arial, Helvetica, sans-serif; color: #111; background: #fff; max-width: 1050px; margin: 24px auto; padding: 0 20px; font-size: 10pt; line-height: 1.35; }}
  .how {{ font-size: 13px; background: #fff8e1; border: 1px solid #e6d9a8; padding: 12px 16px; border-radius: 6px; line-height: 1.5; }}
  .how ol {{ margin: 6px 0 0; padding-left: 20px; }}
  button {{ font: bold 14px Arial, sans-serif; background: #0a5c3a; color: #fff; border: 0; border-radius: 6px; padding: 9px 16px; cursor: pointer; margin: 12px 8px 12px 0; }}
  .done {{ color: #0a5c3a; font-weight: bold; }}
  .part {{ border: 2px dashed #bbb; padding: 18px; margin-bottom: 18px; }}
  h1 {{ font-size: 14pt; text-align: center; margin: 0 0 2pt; }}
  .sub {{ text-align: center; margin: 0 0 10pt; }}
  h2 {{ font-size: 12pt; margin: 12pt 0 5pt; }}
  p {{ margin: 3pt 0; }}
  table {{ border-collapse: collapse; width: 100%; font-size: 9pt; margin: 4pt 0 8pt; }}
  td, th {{ border: 1px solid #000; padding: 3pt 4pt; vertical-align: top; }}
  th {{ background: #e8e8e8; text-align: center; }}
  td.c {{ text-align: center; }}
  .blank {{ display: inline-block; min-width: 40pt; border-bottom: 1px solid #000; height: 11pt; }}
  .warn {{ color: #8a5a00; font-weight: bold; }}
  .formula {{ font-family: Georgia, serif; margin: 2pt 0 2pt 12pt; }}
  .src {{ font-size: 8.5pt; color: #333; }}
  @media print {{
    body {{ margin: 0; padding: 0; max-width: none; }}
    .how, button, .done, .warn {{ display: none; }}
    .part {{ border: 0; padding: 0; margin: 0; }}
    .part + .part {{ break-before: page; }}
    tr {{ break-inside: avoid; }}
  }}
</style>
</head>
<body>

<div class="how">
<b>How to use</b> (this box doesn't print)
<ol>
<li><b>Chapter 4 (Objective 4):</b> click <b>Copy Table 4.6</b> and paste it as the usability testing results, then the execution summary below it.</li>
<li><b>Appendix C:</b> click <b>Copy full TCER</b> for the complete records (test plan, environments, every execution record, summary and defects).</li>
<li>To update it: fill in the results in <code>tcer/tcer-data.json</code>, then run <code>python3 make-tcer.py</code> in the <code>tcer</code> folder. Never type results that are not on the answered task sheets.</li>
</ol>
</div>
{status_note}
<button type="button" data-copy="t46">Copy Table 4.6</button><button type="button" data-copy="full">Copy full TCER</button><span class="done" id="done"></span>

<div class="part" id="t46">
<table>
<tr><th style="width:12%">TCER ID</th><th style="width:15%">Tested by</th><th>Test case</th><th style="width:15%">Verdict</th><th style="width:10%">Duration (s)</th><th style="width:10%">Ease (5 to 1)</th></tr>
{''.join(summary_rows)}
</table>
<p><b>Execution summary</b></p>
<table>
<tr><th>Tested by</th><th>Test cases</th><th>Passed</th><th>Passed with assistance</th><th>Failed</th><th>Blocked</th><th>Completion rate</th><th>Average duration (s)</th><th>Average ease</th></tr>
{srows_short}
</table>
<p><i>Note.</i> n = 3, one respondent per role. Verdicts follow the execution states of IBM Engineering Test Management (IBM, n.d.). Ease was rated from 5 (Very Easy) to 1 (Very Difficult). The full records are in Appendix C.</p>
</div>

<div class="part" id="full">
<h1>EMO Tracker Test Case Execution Records (TCER)</h1>
<p class="sub">Usability test with the Events Management Office, {e(D['plan']['date'])}</p>

<h2>1. Test plan</h2>
<table>
<tr><td style="width:22%"><b>Test plan</b></td><td>{e(D['plan']['name'])}</td></tr>
<tr><td><b>Iteration</b></td><td>{e(D['plan']['iteration'])}</td></tr>
<tr><td><b>Build</b></td><td>{e(D['plan']['build'])}</td></tr>
<tr><td><b>Execution date</b></td><td>{e(D['plan']['date'])}</td></tr>
<tr><td><b>Testers</b></td><td>{e(D['plan']['testers'])}</td></tr>
<tr><td><b>Test cases</b></td><td>{e(D['plan']['cases'])}</td></tr>
<tr><td><b>Instrument</b></td><td>{e(D['plan']['instrument'])}</td></tr>
</table>

<h2>2. Test environments</h2>
<table><tr><th style="width:10%">ID</th><th>Environment</th></tr>{envs}</table>

<h2>3. Test case execution records</h2>
<table>
<tr><th style="width:7.5%">TCER ID</th><th style="width:16%">Test case</th><th style="width:9%">Tested by</th><th style="width:4%">Env.</th><th style="width:15%">Expected result</th><th style="width:15%">Actual result</th><th style="width:11%">Verdict</th><th style="width:5%">Duration (s)</th><th style="width:5%">Ease (5 to 1)</th><th style="width:5%">Defect</th><th>Comments</th></tr>
{''.join(rows)}
</table>

<h2>4. Execution summary</h2>
<table>
<tr><th>Tested by</th><th>Test cases</th><th>Attempted</th><th>Passed</th><th>Passed with assistance</th><th>Failed</th><th>Blocked</th><th>Completion rate</th><th>Completion rate (with assistance)</th><th>Error rate</th><th>Average duration (s)</th><th>Average ease</th></tr>
{srows}
</table>
<p class="formula">Completion rate = Passed &divide; Attempted &times; 100</p>
<p class="formula">Completion rate (with assistance) = (Passed + Passed with assistance) &divide; Attempted &times; 100</p>
<p class="formula">Error rate = (Passed with assistance + Failed + Blocked) &divide; Attempted &times; 100</p>
<p>Average ease is read on the same five-point scale as the questionnaires (4.21 to 5.00 Very Easy … 1.00 to 1.80 Very Difficult).</p>

<h2>5. Defects found during execution</h2>
<table><tr><th style="width:8%">Defect</th><th style="width:9%">Found in</th><th>Description</th><th style="width:9%">Severity</th><th style="width:26%">Status</th></tr>{drows}</table>

<h2>6. Execution states used</h2>
<table><tr><th style="width:22%">Verdict</th><th>Meaning</th></tr>{states}</table>
<p class="src">Execution states follow IBM Engineering Test Management (IBM, n.d.). "Passed with assistance" is a project-defined state for a task the user completed after the observer helped; IBM Engineering Test Management lets each project customize its execution states.</p>
</div>

<script>
document.querySelectorAll('button[data-copy]').forEach(function (btn) {{
  btn.addEventListener('click', function () {{
    var range = document.createRange();
    range.selectNodeContents(document.getElementById(btn.getAttribute('data-copy')));
    var sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(range);
    var ok = false; try {{ ok = document.execCommand('copy'); }} catch (e) {{ ok = false; }}
    sel.removeAllRanges();
    document.getElementById('done').textContent = ok ? 'Copied. Paste it into Google Docs with Cmd+V.' : 'Could not copy automatically: select the part inside the dashed box, then press Cmd+C.';
  }});
}});
</script>
</body>
</html>
'''
open(os.path.join(os.path.dirname(HERE), 'tcer.html'), 'w', encoding='utf-8').write(page)
print(f'wrote tcer.html: {len(tests)} test cases, results filled in: {filled}')
