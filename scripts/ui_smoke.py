"""Real Chromium regression: run with Python Playwright, CHROMIUM_PATH optional."""
from pathlib import Path
import json, os, re, threading
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from functools import partial
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
SNAP=json.loads((ROOT/'public-repos.json').read_text())
REAL=[{**r,'private':False,'visibility':'public','owner':{'login':'Mil1n'}} for r in SNAP['repos']]
legacy={'name':'Старый проект','notes':'Сохранённая заметка','tasks':[{'id':'legacy','text':'Старая задача','done':True,'due':'2026-12-27','priority':'high','issue':'https://github.com/Mil1n/To-Do/issues/1'}]}
server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=ROOT));threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
args={'args':['--no-sandbox','--mute-audio']}
if os.getenv('CHROMIUM_PATH'):args['executable_path']=os.environ['CHROMIUM_PATH']
with sync_playwright() as pw:
 browser=pw.chromium.launch(**args)
 for width,height in [(1440,1000),(390,844),(320,800)]:
  page=browser.new_page(viewport={'width':width,'height':height},reduced_motion='reduce')
  page.add_init_script("if(!localStorage.getItem('mil1n-project-board-v1'))localStorage.setItem('mil1n-project-board-v1',"+json.dumps(json.dumps(legacy))+")")
  errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.on('dialog',lambda d:d.accept())
  def route(r):
   if r.request.url.startswith(url):r.continue_()
   elif '/users/Mil1n/repos?' in r.request.url:r.fulfill(json=REAL+[{'name':'Definitely-private-fixture','private':True,'owner':{'login':'Mil1n'}}])
   elif '/releases/latest' in r.request.url:r.fulfill(json={'tag_name':'v1-test','name':'Test fixture','published_at':'2026-12-28T12:00:00Z'})
   elif '/actions/runs?' in r.request.url:r.fulfill(json={'workflow_runs':[{'id':123,'name':'Fixture CI','conclusion':'success','status':'completed','updated_at':'2026-12-28T13:00:00Z'}]})
   else:r.abort()
  page.route('**/*',route);page.goto(url);page.get_by_text('Снимок GitHub',exact=False).wait_for()
  def nav(v):page.locator(f'[data-view="{v}"]').click()
  def no_overflow():assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1'),width
  nav('board');page.locator('#kanban').get_by_text('Старая задача',exact=True).wait_for();assert page.locator('#notes').input_value()==legacy['notes'];no_overflow()
  nav('repos');page.locator('#repoQuery').fill('Calculator');page.locator('.repo-card').filter(has=page.get_by_role('heading',name='Calculator',exact=True)).get_by_role('button',name='В избранное: Calculator').click();page.locator('.repo-card').filter(has=page.get_by_role('heading',name='Calculator',exact=True)).get_by_role('button',name='Открыть доску →').click();page.locator('#boardTitle').get_by_text('Calculator').wait_for()
  page.locator('#task').fill('Проверить сборку');page.locator('#kind').select_option('release');page.locator('#priority').select_option('high');page.locator('#due').fill('2026-12-29');page.locator('#submitTask').click();page.get_by_role('button',name='В планах: Проверить сборку').click();page.get_by_role('button',name='В работе: Проверить сборку').click();assert page.locator('#percent').inner_text()=='100%';no_overflow()
  page.locator('#checkStatus').click();page.get_by_text('Fixture CI').wait_for();assert page.get_by_text('v1-test',exact=True).is_visible();nav('roadmap');page.locator('#roadFilter').select_option('all');page.locator('#roadList').get_by_text('Проверить сборку',exact=True).wait_for();no_overflow()
  page.locator('#refresh').click();page.get_by_text('GitHub · сейчас',exact=False).wait_for();nav('repos');page.locator('#repoQuery').fill('Definitely-private-fixture');page.locator('#repoEmpty').wait_for();assert page.locator('.repo-card').count()==0
  page.reload();page.get_by_text('Локальный кэш GitHub',exact=False).wait_for();nav('board');page.locator('#boardPicker').select_option('repo:calculator');assert page.locator('#percent').inner_text()=='100%';page.locator('#boardPicker').select_option('local');assert page.locator('#notes').input_value()==legacy['notes'];page.locator('#kanban').get_by_text('Старая задача',exact=True).wait_for()
  with page.expect_download() as downloaded:page.locator('#export').click()
  file=Path(downloaded.value.path());saved=json.loads(file.read_text());assert saved['boards']['repo:calculator']['tasks'][0]['done']
  page.locator('#import').set_input_files({'name':'legacy.json','mimeType':'application/json','buffer':json.dumps({'name':'Импорт','notes':'Только личная доска','tasks':[]}).encode()});page.get_by_text('Сохранено локально',exact=True).first.wait_for();assert page.locator('#notes').input_value()=='Только личная доска';page.locator('#boardPicker').select_option('repo:calculator');assert page.locator('#percent').inner_text()=='100%'
  assert not errors,errors;print(f'{width}px PASS: migration, Kanban, favorite, CI/release fixtures, privacy filter, roadmap, reload, export/import',flush=True);page.close()
 browser.close()
server.shutdown()
