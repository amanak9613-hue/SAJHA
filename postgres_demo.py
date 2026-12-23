"""Local Docker launcher. Does not install services or modify the SQLite database."""
import json
import os
from pathlib import Path
import secrets
import subprocess
import sys
import time
from urllib.request import build_opener, ProxyHandler

ROOT=Path(__file__).resolve().parent

def main():
    action=sys.argv[1:] or ['start']
    if action not in (['start'],['test'],['stop'],['check'],['logs']):
        raise SystemExit("Usage: python postgres_demo.py [start|test|stop|check|logs]")
    os.chdir(ROOT)
    env=os.environ.copy()
    folder=ROOT/'instance'
    folder.mkdir(exist_ok=True)
    keyfile=folder/'postgres-demo.json'
    if not keyfile.exists():
        with keyfile.open('x',encoding='utf8') as output:
            json.dump({'SAJHA_PG_PASSWORD':secrets.token_hex(32),'SAJHA_PG_JWT':secrets.token_hex(48)},output)
    settings=json.loads(keyfile.read_text('utf8'))
    for name in ('SAJHA_PG_PASSWORD','SAJHA_PG_JWT'):
        value=settings[name]
        if len(value)<48 or any(ch not in '0123456789abcdef' for ch in value):
            raise SystemExit("Invalid local demo configuration.")
        env[name]=value

    def compose(*args):
        subprocess.run(['docker','compose','-f','postgres.compose.yaml',*args],check=True,env=env)
    compose('config','--quiet')
    if action==['check']:
        print('Compose configuration valid. No server started.')
        return
    if action==['logs']:
        compose('logs','--tail','60','web','db')
        return
    if action==['stop']:
        compose('stop')
        return
    if action==['test']:
        compose('build','web')
        compose('run','--rm','web','python','test_postgres.py')
        return
    compose('up','-d','--build','--wait')
    client=build_opener(ProxyHandler({}))
    for attempt in range(40):
        try:
            with client.open('http://127.0.0.1:5206/api/state',timeout=3) as result:
                state=json.load(result)
            if state.get('db')=='PostgreSQL + PostGIS' and state.get('spatial') and state.get('demo'):
                print('SAJHA PostgreSQL demo ready at http://127.0.0.1:5206/')
                print('Simulated payments only. Use Start-Postgres.cmd stop to stop it.')
                return
        except (OSError,ValueError):
            pass
        time.sleep(1)
    raise SystemExit('Database could not be confirmed. Run Start-Postgres.cmd logs for details.')

if __name__=='__main__':
    try:
        main()
    except (OSError,subprocess.CalledProcessError) as exc:
        raise SystemExit('Start Docker Desktop with Linux containers and retry. '+str(exc)) from None
