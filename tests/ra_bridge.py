"""Live check of the Link page against a real RetroArch on a Windows PC (run with Windows Python: py ra_bridge.py ...).

  py ra_bridge.py ROM SRM OUT [STATE] [--port 55600] [--http 8765] [--seconds 600]

Starts RetroArch (C:\\RetroArch-Win64, gambatte) with network commands on --port, the save SRM copied into OUT, and if
STATE is given loads it (copied to OUT as slot 1). Then serves the Link page (app/assets/link + linkapp/ra.js, as the APK
puts them together) on http://127.0.0.1:HTTP/ with window.RA backed by this script: a copy of linkapp RetroArch.java
(the same block cache, hot list, pacing, freshness and status JSON) over synchronous XHR. Quits RetroArch at the end.
"""
import base64, http.server, json, os, shutil, socket, socketserver, struct, subprocess, sys, threading, time, zlib

args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = {sys.argv[i][2:]: sys.argv[i + 1] for i in range(1, len(sys.argv) - 1) if sys.argv[i].startswith('--')}
args = [a for a in args if a not in opt.values()]
ROM, SRM, OUT = args[0], args[1], args[2]
STATE = args[3] if len(args) > 3 else ''
PORT, HTTP, SECS = int(opt.get('port', 55600)), int(opt.get('http', 8765)), int(opt.get('seconds', 600))
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.dirname(HERE)
RA = r'C:\RetroArch-Win64'
KEEP_MS, FRESH_MS = 2500, 3000
rom = open(ROM, 'rb').read()
now = lambda: int(time.time() * 1000)


class Bridge:
    def __init__(self):
        self.blocks = {}; self.lock = threading.Lock(); self.outbox = []
        self.hot = set(); self.hotMs = 100; self.fullMs = 200; self.lastFull = 0
        self.state = self.system = self.game = self.crc = self.version = self.memErr = ''
        self.lastReply = 0; self.lastStatus = 0; self.sent = self.got = self.rounds = self.reads = 0
        threading.Thread(target=self.run, daemon=True).start()

    def read(self, csv):
        t = now(); out = []
        for p in csv.split(','):
            if ':' not in p: out.append(''); continue
            a, n = p.split(':'); a = int(a, 16); n = int(n)
            with self.lock:
                b = self.blocks.get(a)
                if b is None or b['len'] != n: b = self.blocks[a] = dict(len=n, data=None, got=0, wanted=t)
                b['wanted'] = t
                out.append(b['data'].hex() if b['data'] is not None and t - b['got'] < FRESH_MS else '')
        return ','.join(out)

    def status(self):
        t = now()
        return json.dumps(dict(linked=t - self.lastReply < 2000, state=self.state, system=self.system, game=self.game,
                               crc=self.crc, version=self.version, memErr=self.memErr, host='127.0.0.1', port=PORT,
                               sent=self.sent, got=self.got, rounds=self.rounds, reads=self.reads,
                               age=-1 if self.lastReply == 0 else t - self.lastReply))

    def send(self, c):
        with self.lock: self.outbox.append(c)

    def paced(self, cmds, gap):
        def go():
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            for c in cmds:
                s.sendto((c + '\n').encode(), ('127.0.0.1', PORT)); time.sleep(gap / 1000)
            s.close()
        threading.Thread(target=go, daemon=True).start()

    def run(self):
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        while True:
            try:
                t = now()
                s.settimeout(0.001)
                try:
                    for _ in range(500): s.recv(65536)
                except (socket.timeout, ConnectionResetError, OSError): pass
                with self.lock: cmds = self.outbox[:]; self.outbox = []
                if t - self.lastStatus > 1000:
                    cmds.append('GET_STATUS')
                    if not self.version: cmds.append('VERSION')
                    self.lastStatus = t
                full = t - self.lastFull >= self.fullMs
                if full: self.lastFull = t
                want = 0
                with self.lock:
                    for a in list(self.blocks):
                        b = self.blocks[a]
                        if t - b['wanted'] > KEEP_MS: del self.blocks[a]; continue
                        if not full and a not in self.hot: continue
                        cmds.append('READ_CORE_MEMORY %x %d' % (a, b['len'])); want += 1
                for c in cmds: s.sendto((c + '\n').encode(), ('127.0.0.1', PORT))
                self.sent = want; replies = 0; deadline = time.time() + 0.3
                while replies < len(cmds):
                    left = deadline - time.time()
                    if left <= 0: break
                    s.settimeout(left)
                    try: r = s.recv(65536)
                    except socket.timeout: break
                    except (ConnectionResetError, OSError): continue
                    replies += 1; self.lastReply = now(); self.handle(r.decode('latin1').strip())
                self.got = replies; self.rounds += 1; self.reads += want
                time.sleep(max(5, self.hotMs - (now() - t)) / 1000)
            except Exception as e:
                print('bridge:', e); time.sleep(0.5)

    def handle(self, t):
        f = t.split()
        if t.startswith('READ_CORE_MEMORY ') and len(f) >= 3:
            a = int(f[1], 16)
            with self.lock:
                b = self.blocks.get(a)
                if b is None: return
                if f[2] == '-1': self.memErr = t[t.index('-1') + 2:].strip(); return
                if len(f) - 2 < b['len']: return
                b['data'] = bytes(int(x, 16) for x in f[2:2 + b['len']]); b['got'] = now()
        elif t.startswith('GET_STATUS '):
            rest = t[11:].strip(); sp = rest.find(' ')
            self.state = rest if sp < 0 else rest[:sp]; info = '' if sp < 0 else rest[sp + 1:]
            c1, ci = info.find(','), info.rfind(',crc32=')
            self.system = info if c1 < 0 else info[:c1]
            self.game = '' if c1 < 0 else info[c1 + 1:ci if ci > c1 else len(info)]
            self.crc = '' if ci < 0 else info[ci + 7:].strip().lower()
        elif t.startswith('VERSION '):
            self.version = t[8:].strip()
        elif not t.startswith('WRITE_CORE_MEMORY') and not t.startswith('READ_CORE_RAM') and t[:1].isdigit() and not self.version:
            self.version = t                                     # a bare version number, as RetroArch answers VERSION


SHIM = """<script>
(function () {
  function call(m, a) { var x = new XMLHttpRequest(); x.open('POST', '/ra/' + m, false); x.send(JSON.stringify(a || [])); return x.responseText; }
  window.__raLog = [];
  window.RA = { version: function () { return 'pc'; }, read: function (c) { return call('read', [c]); },
    status: function () { return call('status'); }, send: function (c) { __raLog.push(c); call('send', [c]); },
    sendPaced: function (c, g) { __raLog.push('PACED ' + c); call('paced', [c, g]); }, write: function (a, h) { call('send', ['WRITE_CORE_MEMORY ' + a.toString(16) + ' ' + h.match(/../g).join(' ')]); },
    rom: function (o, n) { return call('rom', [o, n]); }, romInfo: function () { return call('rominfo'); },
    setPace: function (h, f) { call('pace', [h, f]); }, setHot: function (c) { call('hot', [c]); },
    beat: function () {}, lastHang: function () { return ''; }, pickRom: function () { __raLog.push('PICKROM'); } };
})();
</script>
"""


def page_file(name):
    if name in ('', 'index.html'):
        h = open(os.path.join(REPO, 'app', 'assets', 'link', 'index.html'), encoding='utf-8').read()
        return h.replace('<script src="gbgfx.js"></script>', SHIM + '<script src="ra.js"></script>\n<script src="scene.js"></script>\n<script src="gbgfx.js"></script>').encode(), 'text/html'
    if name == 'ra.js': return open(os.path.join(REPO, 'linkapp', 'ra.js'), 'rb').read(), 'application/javascript'
    if name == 'scene.js': return open(os.path.join(REPO, 'app', 'assets', 'menu', 'scene.js'), 'rb').read(), 'application/javascript'
    p = os.path.join(REPO, 'app', 'assets', 'link', os.path.basename(name))
    if os.path.isfile(p): return open(p, 'rb').read(), 'application/javascript' if p.endswith('.js') else 'application/octet-stream'
    return None, None


class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, body, ctype='text/plain'):
        if isinstance(body, str): body = body.encode()
        self.send_response(200); self.send_header('Content-Type', ctype); self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        body, ct = page_file(self.path.split('?')[0].lstrip('/'))
        if body is None: self.send_response(404); self.end_headers(); return
        self.reply(body, ct)
    def do_POST(self):
        a = json.loads(self.rfile.read(int(self.headers.get('Content-Length', 0))) or b'[]'); m = self.path[4:]
        if m == 'read': return self.reply(br.read(a[0]))
        if m == 'status': return self.reply(br.status())
        if m == 'send': br.send(a[0]); return self.reply('')
        if m == 'paced': br.paced(a[0].split('|'), a[1]); return self.reply('')
        if m == 'rom': return self.reply(base64.b64encode(rom[a[0]:a[0] + a[1]]).decode())
        if m == 'rominfo': return self.reply(json.dumps(dict(name=os.path.basename(ROM), crc='%x' % zlib.crc32(rom), ok=zlib.crc32(rom) == 0x047BDF80)))
        if m == 'pace': br.hotMs = max(20, a[0]); br.fullMs = max(br.hotMs, a[1]); return self.reply('')
        if m == 'pad':                                            # tests: [button letters held, ms], RetroArch's network RetroPad
            ids = dict(B=0, E=2, T=3, U=4, D=5, L=6, R=7, A=8)   # E select, T start
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); to = ('127.0.0.1', PORT + 100)
            end = time.time() + a[1] / 1000
            while True:                                           # held: said again every frame or so
                for k in a[0]:
                    s.sendto(struct.pack('<iiiiHxx', 0, 1, 0, ids[k], 1), to)
                if time.time() >= end: break
                time.sleep(0.015)
            for k in a[0]:
                s.sendto(struct.pack('<iiiiHxx', 0, 1, 0, ids[k], 0), to)
            s.close(); return self.reply('')
        if m == 'put':                                            # tests: a data: URL from the page into OUT
            open(os.path.join(OUT, os.path.basename(a[0])), 'wb').write(base64.b64decode(a[1].split(',', 1)[1])); return self.reply('')
        if m == 'hot': br.hot = {int(x, 16) for x in a[0].split(',') if x.strip()}; return self.reply('')
        self.reply('')


os.makedirs(OUT, exist_ok=True)
base = os.path.splitext(os.path.basename(ROM))[0]
shutil.copy(SRM, os.path.join(OUT, base + '.srm'))
if STATE and os.path.abspath(STATE) != os.path.abspath(os.path.join(OUT, base + '.state1')):
    shutil.copy(STATE, os.path.join(OUT, base + '.state1'))   # must be in this RetroArch's own format (see ra_state.py)
cfg = os.path.join(OUT, 'p.cfg')
with open(cfg, 'w') as f:
    for k, v in (('network_cmd_enable', 'true'), ('network_cmd_port', str(PORT)), ('config_save_on_exit', 'false'),
                 ('pause_nonactive', 'false'), ('audio_mute_enable', 'true'), ('video_fullscreen', 'false'),
                 ('savefile_directory', OUT), ('savestate_directory', OUT), ('screenshot_directory', OUT),
                 ('menu_driver', 'rgui'), ('sort_savefiles_enable', 'false'), ('sort_savestates_enable', 'false'),
                 ('savefile_autosave_interval', '0'), ('savestate_auto_load', 'false'), ('cheevos_enable', 'false'),
                 ('network_remote_enable', 'true'), ('network_remote_enable_user_p1', 'true'),
                 ('network_remote_base_port', str(PORT + 100))):
        f.write('%s = "%s"\n' % (k, v))
ra = subprocess.Popen([os.path.join(RA, 'retroarch.exe'), '-L', os.path.join(RA, 'cores', 'gambatte_libretro.dll'), ROM,
                       '--appendconfig', cfg], cwd=RA)
br = Bridge()
for _ in range(60):
    if br.state == 'PLAYING': break
    time.sleep(0.5)
print('RetroArch', br.version, br.state, br.game, br.crc, flush=True)
if STATE:
    time.sleep(2); br.paced(['STATE_SLOT_MINUS'] * 20 + ['STATE_SLOT_PLUS', 'LOAD_STATE_SLOT 1'], 50)
    print('state loaded into slot 1', flush=True)
socketserver.ThreadingTCPServer.allow_reuse_address = True
srv = socketserver.ThreadingTCPServer(('127.0.0.1', HTTP), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
print('page on http://127.0.0.1:%d/' % HTTP, flush=True)
try:
    t0 = time.time()
    while time.time() - t0 < SECS and ra.poll() is None: time.sleep(0.5)
finally:
    srv.shutdown()
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    for _ in range(2): s.sendto(b'QUIT\n', ('127.0.0.1', PORT)); time.sleep(0.3)
    try: ra.wait(timeout=8)
    except Exception: ra.kill()
    print('done', flush=True)
