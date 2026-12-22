import backend
from contextlib import contextmanager
import http.client,json,os,socket,subprocess,time
from pathlib import Path
from turn import model

@contextmanager
def gateway(selected=model,context=262144):
    cfg=backend.load()
    with socket.socket() as sock:
        sock.bind(('127.0.0.1',0))
        port=sock.getsockname()[1]
    command=backend.ssh()+['-N','-o','ExitOnForwardFailure=yes',
        '-o','ServerAliveInterval=30','-o','ServerAliveCountMax=3',
        '-L',f'127.0.0.1:{port}:127.0.0.1:{backend.remote_port(cfg)}',cfg['destination']]
    print('Opening private SSH tunnel',cfg['profile'],flush=True)
    tunnel=subprocess.Popen(command,stdin=subprocess.DEVNULL)
    try:
        for _ in range(40):
            if tunnel.poll() is not None: raise RuntimeError('SSH failed. Check Tailscale and SSH access.')
            try:
                conn=http.client.HTTPConnection('127.0.0.1',port,timeout=5)
                conn.request('GET','/api/ps')
                response=conn.getresponse()
                if response.status!=200:raise RuntimeError('Gateway unavailable')
                models=json.load(response)['models']
                break
            except OSError:time.sleep(.25)
            finally:conn.close()
        else:raise RuntimeError('No gateway response')
        if tunnel.poll() is not None:raise RuntimeError('SSH stopped')
        if models and (len(models)!=1 or models[0]['name']!=selected or models[0]['context_length']!=context):
            raise RuntimeError('Another model or context is resident. Try again when idle.')
        print('Gateway online.', f'{selected} at {context//1024}K.' if models else 'No model resident. First request may need to load the selected model.')
        yield port
    finally:
        if tunnel.poll() is None:tunnel.terminate()
        tunnel.wait(timeout=5)

