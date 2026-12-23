import asyncio, os, secrets, subprocess, sys, time, tempfile
from pathlib import Path
import httpx
from playwright.sync_api import sync_playwright, expect

root = Path(__file__).resolve().parents[2]
backend = root / 'backend'
sys.path.insert(0, str(backend))
with tempfile.TemporaryDirectory() as td:
    os.environ.update(DATABASE_URL=f'sqlite+aiosqlite:///{td}/review.sqlite',
                      SECRET_KEY=secrets.token_urlsafe(48), DEBUG='false', ENVIRONMENT='development',
                      CORS_ORIGINS='["http://127.0.0.1:8932"]',
                      REVIEW_AMOUNT_THRESHOLD='500.00', REVIEW_AMOUNT_CURRENCY='USD',
                      RULES_ENGINE_ENABLED='true', ML_MODELS_ENABLED='false')
    os.chdir(backend)
    from scripts.init_db import initialize_database
    from app.core.database import close_db
    password = secrets.token_urlsafe(32) + 'aZ1!'

    async def seed():
        await initialize_database('reviewer', 'reviewer@example.com', password)
        await close_db()

    asyncio.run(seed())
    env = {**os.environ, 'VITE_API_BASE_URL':'http://127.0.0.1:8931', 'VITE_FINOMALY_DEMO':'true'}
    subprocess.run(['npm','run','build'],cwd=root/'frontend',env=env,check=True)
    with open(f'{td}/logs','w') as log:
        service = subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8931'],cwd=backend,stdout=log,stderr=log,env=env)
        ui = subprocess.Popen(['node',str(root/'frontend/node_modules/vite/bin/vite.js'),'preview','--host','127.0.0.1','--port','8932','--strictPort'],cwd=root/'frontend',stdout=log,stderr=log,env=env)
        try:
            for url in ('http://127.0.0.1:8931/health','http://127.0.0.1:8932'):
                for _ in range(50):
                    try:
                        if httpx.get(url,timeout=1,trust_env=False).is_success: break
                    except httpx.HTTPError: pass
                    time.sleep(.2)
                else: raise RuntimeError('Service did not start: '+url)
            with sync_playwright() as p:
                b = p.chromium.launch(executable_path=os.environ.get('FINOMALY_CHROMIUM'),headless=True,args=['--no-sandbox','--disable-dev-shm-usage','--disable-background-networking'])
                page = b.new_page(viewport={'width':1440,'height':1000})
                js_errors=[]
                page.on('pageerror', lambda e: js_errors.append(str(e)))
                page.goto('http://127.0.0.1:8932/dashboard')
                page.get_by_label('Email address').fill('reviewer@example.com')
                page.get_by_label('Password').fill(password)
                page.get_by_role('button',name='Sign in',exact=True).click()
                expect(page.get_by_role('heading',name='Fraud Monitoring')).to_be_visible(timeout=12000)
                expect(page.get_by_text('API reachable',exact=True)).to_be_visible(timeout=12000)
                token = page.evaluate("localStorage.getItem('access_token')")
                assert token
                api = 'http://127.0.0.1:8931/api/v1'
                headers = {'Authorization': 'Bearer ' + token}

                def get(path, status=200):
                    response = page.request.get(api + path, headers=headers)
                    assert response.status == status, response.text()
                    return response.json()

                def post(path, data, status=201):
                    response = page.request.post(api + path, headers=headers, data=data)
                    assert response.status == status, response.text()
                    return response.json()

                assert get('/analytics/dashboard')['transactions'] == 0
                assert page.request.get(api + '/analytics/dashboard').status in (401, 403)
                default = {'transaction_type': 'deposit'}
                low = post('/transactions', {**default, 'transaction_id': 'SMOKE-LOW',
                                             'amount': '499.99', 'currency': 'USD'})
                high_data = {**default, 'transaction_id': 'SMOKE-FLAGGED',
                             'amount': '500.00', 'currency': 'USD',
                             'idempotency_key': 'smoke-flagged-once',
                             'description': 'Synthetic transaction through the API'}
                high = post('/transactions', high_data)
                replay = post('/transactions', high_data)
                pending = post('/transactions', {**default, 'transaction_id': 'SMOKE-FOREIGN',
                                                 'amount': '600.00', 'currency': 'EUR'})
                assert low['fraud_checked'] and not low['is_suspicious']
                assert high['fraud_checked'] and high['is_suspicious'] and high['risk_level'] == 'high'
                assert not pending['fraud_checked']
                assert replay['id'] == high['id']
                alerts = get('/alerts')
                assert alerts['total'] == 1
                alert = alerts['items'][0]
                assert alert['transaction_id'] == high['id']
                assert 'USD 500.00' in alert['detection_reasons'][0]

                case = post('/investigations', {'alert_id': alert['id'], 'title': 'Synthetic case'})
                assert get(f"/alerts/{alert['id']}")['status'] == 'under_investigation'
                closed = post(f"/investigations/{case['id']}/close",
                              {'outcome': 'false_positive', 'outcome_details': 'Synthetic decision'}, status=200)
                assert closed['status'] == 'closed' and closed['outcome'] == 'false_positive'
                assert get(f"/alerts/{alert['id']}")['status'] == 'false_positive'

                with page.expect_response(lambda r: '/analytics/dashboard' in r.url and r.ok, timeout=24000) as updated:
                    expect(page.get_by_text('3', exact=True).first).to_be_visible(timeout=24000)
                assert updated.value.json()['transactions'] == 3
                assert updated.value.json()['flagged'] == 1
                page.get_by_role('link',name='Transactions',exact=True).click()
                expect(page.get_by_text('Not assessed',exact=True)).to_have_count(1)
                page.get_by_role('link',name='SMOKE-FLAGGED').click()
                expect(page.get_by_text('Synthetic transaction through the API',exact=True)).to_be_visible()
                page.get_by_role('link',name='Alerts',exact=True).click()
                expect(page.get_by_text('Amount threshold exceeded',exact=True)).to_be_visible()
                page.get_by_role('link',name='View transaction',exact=True).click()
                expect(page.get_by_text('SMOKE-FLAGGED',exact=True)).to_be_visible()
                page.get_by_role('link',name='Investigations',exact=True).click()
                page.get_by_role('link',name=case['case_number']).click()
                expect(page.get_by_text('Synthetic decision',exact=True)).to_be_visible()
                page.set_viewport_size({'width':390,'height':844})
                expect(page.get_by_role('link',name='Transactions',exact=True)).to_be_visible()
                assert not js_errors, js_errors
                b.close()
            print('PASS: clean SQLite, browser login, authentication enforced, transaction ingestion and deduplication, configurable threshold, persisted alert, case creation and closure, automatic dashboard refresh, and mobile navigation.')
        except Exception:
            log.flush()
            print(Path(log.name).read_text()[-4000:])
            raise
        finally:
            for process in (service,ui):
                process.terminate()
                try: process.wait(timeout=8)
                except subprocess.TimeoutExpired: process.kill()
