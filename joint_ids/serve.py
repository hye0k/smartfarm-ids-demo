"""Local same-origin dashboard and saved, frozen-model benchmark replay API."""
from pathlib import Path
import argparse,json
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--replay',type=Path,required=True);p.add_argument('--port',type=int,default=8765);a=p.parse_args()
    replay=json.loads(a.replay.read_text(encoding='utf-8'))
    if replay.get('protocol_version')!='joint-v2':raise ValueError('Wrong replay protocol')
    root=Path(__file__).resolve().parents[1]/'frontend/demo/dist'
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(root),**kwargs)
        def do_GET(self):
            if self.path in ['/api/replay','/api/health']:
                body=json.dumps(replay if self.path=='/api/replay' else {'status':'ok','mode':'technical_fixture' if replay['technical_check_only'] else 'frozen_benchmark','live_inference':False},ensure_ascii=False,allow_nan=False).encode()
                self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
            else:super().do_GET()
    print(f'Local dashboard: http://127.0.0.1:{a.port}; saved-model replay only, not live attack execution',flush=True)
    ThreadingHTTPServer(('127.0.0.1',a.port),Handler).serve_forever()


if __name__=='__main__':main()
