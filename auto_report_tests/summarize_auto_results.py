import json
import glob
import os
import shutil

base = r'D:\Python_Project_K24_NGK-002-quan-ly-role\auto_report_tests'

# --- Postman ---
pm = json.load(open(os.path.join(base, 'postman_out', 'cn10_result.json'), encoding='utf-8'))
run = pm['run']
print('POSTMAN total requests:', len(run['executions']))
for ex in run['executions']:
    item = ex['item']['name']
    resp = ex['response']
    code = resp['code']
    t = resp['responseTime']
    asserts = ex.get('assertions', [])
    failed = sum(1 for a in asserts if a.get('error'))
    print('%-38s %s %5sms  asserts=%d failed=%d' % (item, code, t, len(asserts), failed))
print('postman stats:', pm['run']['stats'])

# --- Selenium ---
files = sorted(glob.glob(os.path.join(base, 'selenium_out', '*.json')), key=os.path.getmtime)
print('\nSelenium result files:')
for f in files:
    print('  ', os.path.basename(f))
sel = json.load(open(files[-1], encoding='utf-8'))
print('numTotalTests', sel['numTotalTests'], 'failed', sel['numFailedTests'], 'passed', sel['numPassedTests'])
ar = sel['testResults'][0]['assertionResults'][0]
print('title:', ar['title'])
print('status:', ar['status'], 'duration:', ar['duration'])
shutil.copyfile(files[-1], os.path.join(base, 'selenium_out', 'cn15_result.json'))
print('copied ->', 'cn15_result.json')
