"""Local final-result viewer/API. Saved output only, no live model inference."""
from pathlib import Path
import argparse,json
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--result',type=Path);p.add_argument('--port',type=int,default=8765);a=p.parse_args()
    result=json.loads(a.result.read_text(encoding='utf-8')) if a.result else None
    if result and result.get('contract_version')!='output-fusion-v1':raise ValueError('Wrong result contract')
    root=Path(__file__).resolve().parents[1]/'frontend/demo/dist'
    class Handler(SimpleHTTPRequestHandler):
        def __init__(self,*args,**kwargs):super().__init__(*args,directory=str(root),**kwargs)
        def do_GET(self):
            if self.path=='/api/result' and result:
                body=json.dumps(result,ensure_ascii=False,allow_nan=False).encode();self.send_response(200);self.send_header('Content-Type','application/json; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body)
            else:super().do_GET()
    print(f'Final-result viewer: http://127.0.0.1:{a.port}; no live attack execution',flush=True)
    ThreadingHTTPServer(('127.0.0.1',a.port),Handler).serve_forever()
