#!/usr/bin/env python3
"""Boot the Lumia 520 in QEMU and report how far the chain goes.

    python run.py PBL.BIN eMMC.img [--until bootmgr] [--log-regs] [--gdb] [-- QEMU options]

The eMMC image is never modified: writes go to a temporary file. Exit code 0 = the stage given by --until was reached.
"""
import argparse, json, os, re, socket, struct, subprocess, sys, tempfile, time, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
STAGES = ['sbl1', 'sbl2', 'tz', 'rpm', 'sbl3', 'uefi', 'bootmgr', 'windows']
# bootmgr: bootarm.efi or mobilestartup.efi runs, on its own stack
# windows: the kernel is loaded, UEFI starts the second Krait core for it (not modelled)
LOGS = [('SBL1', 0x2A01FC00, 0x400), ('SBL2', 0x2E02DA00, 0x600)]


class Qmp:
    def __init__(self, port):
        for _ in range(100):
            try: self.s = socket.create_connection(('127.0.0.1', port), 1); break
            except OSError: time.sleep(0.1)
        else: raise OSError('QEMU does not answer')
        self.s.settimeout(20)
        self.f = self.s.makefile('rw', encoding='utf-8', newline='\n')
        self.f.readline(); self.cmd('qmp_capabilities')
        self.tmp = os.path.join(tempfile.gettempdir(), f'lumia520_{os.getpid()}_{port}.bin').replace('\\', '/')

    def cmd(self, name, **a):
        self.f.write(json.dumps({'execute': name, 'arguments': a}) + '\n'); self.f.flush()
        while True:
            l = self.f.readline()
            if not l: raise OSError('QEMU has stopped')
            r = json.loads(l)
            if 'return' in r: return r['return']
            if 'error' in r: raise RuntimeError(r['error']['desc'])

    def cpus(self):                     # -> {'krait': {'r15': ...}, 'arm7': ...}
        run = self.cmd('query-status')['running']   # leave a CPU halted by GDB alone
        if run: self.cmd('stop')
        t = self.cmd('qom-get', path='/machine', property='cpu-state')
        if run: self.cmd('cont')
        return {l.split()[0]: {k: int(v, 16) for k, v in re.findall(r'(\w+)=(\w+)', l)} for l in t.splitlines()}

    def mem(self, a, n):
        self.cmd('pmemsave', val=a, size=n, filename=self.tmp)
        with open(self.tmp, 'rb') as f: d = f.read()
        os.remove(self.tmp)
        return d


def partition(img, name, n):
    with open(img, 'rb') as f:
        f.seek(512); lba, cnt, sz = struct.unpack_from('<QII', f.read(512), 72)
        f.seek(lba * 512); t = f.read(cnt * sz)
        for i in range(0, cnt * sz, sz):
            if t[i + 56:i + 128].decode('utf-16le', 'replace').rstrip('\0') == name:
                f.seek(struct.unpack_from('<Q', t, i + 32)[0] * 512); return f.read(n)
    sys.exit(f'no {name} partition')


def image(img, name):                   # -> load address, code (40-byte header)
    h = partition(img, name, 40)
    dst, _, code = struct.unpack_from('<III', h, 12)
    return dst, partition(img, name, 40 + code)[40:]


def screenshot(d, name):               # 480x800, blue green red x -> PNG
    rows = b''.join(b'\0' + b''.join(bytes((d[o + 2], d[o + 1], d[o])) for o in range(y, y + 1920, 4))
                    for y in range(0, 800 * 1920, 1920))
    def chunk(t, b): return struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
    with open(name, 'wb') as f:
        f.write(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', 480, 800, 8, 2, 0, 0, 0))
                + chunk(b'IDAT', zlib.compress(rows)) + chunk(b'IEND', b''))


def boot_log(d):
    return [l for l in d.replace(b'\0', b'').decode('latin-1').split('\r\n') if re.match(r'[BD] - ', l)]


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('pbl'); p.add_argument('emmc')
    p.add_argument('--qemu', default=os.path.join(HERE, 'build', 'qemu-system-arm.exe'))
    p.add_argument('--until', choices=STAGES, default='windows')
    p.add_argument('--seconds', type=float, default=120, help='real time limit (default 120)')
    p.add_argument('--machine', default='', help='machine options, e.g. secure=off,battery=3300')
    p.add_argument('--log-regs', action='store_true', help='log the first access to each register without a model')
    p.add_argument('--gdb', action='store_true', help='GDB server on port 1234, wait for the debugger')
    p.add_argument('--peek', action='append', default=[], metavar='ADDR:SIZE', help='show memory at the end')
    p.add_argument('--screenshot', metavar='PNG', help='save the screen of the phone at the end')
    p.add_argument('--icount', action='store_true', help='one thread, time counted in instructions: slower, repeatable')
    p.add_argument('--keep', action='store_true', help='run for the whole time limit, even once the stage is reached')
    p.add_argument('--port', type=int, default=4520, help='QMP port')
    p.add_argument('rest', nargs='*', help='other QEMU options, after --')
    a = p.parse_args()
    m = 'lumia520' + (',log-regs=on' if a.log_regs else '') + (',' + a.machine if a.machine else '')
    serial = os.path.join(tempfile.gettempdir(), f'lumia520_{os.getpid()}.txt').replace('\\', '/')
    env = dict(os.environ)
    env['PATH'] = os.path.join(HERE, 'toolchain', 'msys64', 'ucrt64', 'bin') + os.pathsep + env['PATH']
    cmd = [a.qemu, '-M', m, '-bios', a.pbl]
    cmd += (['-accel', 'tcg,thread=single', '-icount', 'shift=3,sleep=off'] if a.icount else
            ['-accel', 'tcg,thread=multi'])
    cmd += ['-drive', f'if=none,id=emmc,format=raw,snapshot=on,file={a.emmc}', '-display', 'none', '-no-reboot',
           '-serial', f'file:{serial}',
           '-qmp', f'tcp:127.0.0.1:{a.port},server=on,wait=off'] + (['-s', '-S'] if a.gdb else []) + a.rest
    q = subprocess.Popen(cmd, env=env)
    images = {n: image(a.emmc, n) for n in ('SBL2', 'TZ', 'SBL3', 'RPM')}
    done, t0, same = {}, time.time(), []
    logs = {}
    try:
        m = Qmp(a.port)
        if a.gdb:                       # the debugger is in charge: only wait
            print('GDB server on port 1234', flush=True)
            while time.time() - t0 < a.seconds and q.poll() is None: time.sleep(0.5)
        while time.time() - t0 < a.seconds and q.poll() is None and (a.keep or a.until not in done):
            time.sleep(0.2 if 'uefi' not in done else 0.5)
            for n, ad, size in LOGS:
                l = boot_log(m.mem(ad, size))
                if len(l) >= len(logs.get(n, [])): logs[n] = l
            d = m.mem(0x2A03D000, 0x1000)       # TZ: header, then a ring buffer
            if d[:4] == b'adzt':
                o = struct.unpack_from('<I', d, 32)[0] + 4
                x = d[o:].split(b'\0')[0].decode('latin-1').split('\n')
                if x != ['']: logs['TZ'] = [l for l in x if l]
            t = '\n'.join(logs.get('SBL1', [])); u = '\n'.join(logs.get('SBL2', []))
            regs = m.cpus()
            try:
                with open(serial, 'rb') as f: w = f.read().decode('latin-1')
            except OSError: w = ''
            k, r = regs['krait']['r15'], regs['arm7']['r15']
            for s, ok in (('sbl1', 'SBL1, Start' in t), ('sbl2', 'SBL2, Start' in u),
                          ('tz', 'Tz Execution, Delta' in u),
                          ('rpm', 'Jump to RPM FW' in u and 0x20000 <= r < 0x3F5D4),
                          ('sbl3', 'sbl3_hw_init, Start' in w),
                          ('uefi', 'SBL3, End' in w and 0x80200000 <= k < 0x8FF00000),
                          ('bootmgr', 'uefi' in done and 0x80800000 <= regs['krait']['r13'] < 0x80900000),
                          ('windows', 'bootmgr' in done and m.mem(0x02098004, 4) != bytes(4))):
                if ok and s not in done:
                    for x in STAGES[:STAGES.index(s) + 1]: done.setdefault(x, time.time() - t0)
            if 'sbl3' in done and not same:     # later, UEFI uses this memory for something else
                for n, (dst, code) in images.items():
                    d = m.mem(dst, len(code))
                    same.append((n, dst, len(code), sum(x != y for x, y in zip(d, code))))
        for n, dst, size, bad in same:
            print(f'  {n:4} at {dst:#010x}: {size - bad} of {size} code bytes identical to the eMMC')
        if a.screenshot: screenshot(m.mem(0x80400000, 800 * 1920), a.screenshot)
        for x in a.peek:
            ad, n = (int(y, 0) for y in x.split(':')); print(f'  {ad:#x}:', m.mem(ad, n).hex(' ', 4))
        for n, c in m.cpus().items():
            print(f'{n:5} pc={c["r15"]:08x} lr={c["r14"]:08x} sp={c["r13"]:08x} cpsr={c["cpsr"]:08x} '
                  + ' '.join(f'{c[f"r{i}"]:x}' for i in range(13)))
        m.cmd('quit')
    except OSError as e:
        print('QMP:', e)
    finally:
        try: q.wait(5)
        except subprocess.TimeoutExpired: q.kill()
    if os.path.exists(serial):
        with open(serial, 'rb') as f: t = f.read().decode('latin-1')
        os.remove(serial)
        if t: logs['the serial port'] = t.replace('\r', '').split('\n')
    for n in logs:
        print(f'boot log of {n}:'); [print('   ', l) for l in logs[n]]
    if a.gdb: return 0
    for s in STAGES: print(f'[{"ok" if s in done else "--"}] {s}' + (f' after {done[s]:.1f} s' if s in done else ''))
    return 0 if a.until in done else 1


if __name__ == '__main__': sys.exit(main())
