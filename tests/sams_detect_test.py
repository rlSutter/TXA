#!/usr/bin/env python3
"""sams_detect_test.py - finding the SAMS card by what it does (1.0.3).

TXA once asked a SAMS card whether it was there by writing a mapper
register and reading it back (AMSDET).  The SAMS Kernel (1.36.0) dropped
that test: the 4M board's mapper chip has no path that returns a register
to the bus, so a good card could be refused.  TXA now finds the card by
its pages alone: the engine's count (AMSSIZ: with no card, page 1 holds
page 0's number, so the count is 1 and the 512K check refuses it) and the
workbench's page test (WPTEST).  The simulator models a card whose
registers read back nothing (ams_readback=False) and no card at all
(ams_present=False).

  python3 tests/sams_detect_test.py"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools')); os.chdir(ROOT)
src = open(os.path.join(ROOT, 'tests/m5_sema_test.py')).read()
g = {'__file__': os.path.join(ROOT, 'tests/m5_sema_test.py'), '__name__': 'sd'}
sys.argv = ['sd', 'none']
exec(compile(src[:src.index('args = sys.argv[1:]')], 'm5', 'exec'), g)
S, R, build = g['S'], g['R'], g['build']
wsy, wcart = g['sy'], g['cart']
from txc.codegen import compile_file
fails = 0
def check(name, ok, detail=''):
    global fails
    print(('PASS  ' if ok else 'FAIL  ') + name + ('' if ok else '\n' + str(detail)[:900]))
    fails += 0 if ok else 1

def machine(cart, readback=True, present=True):
    m = S.Machine(cart, f18a=True, pages=256); cpu = S.CPU(m)
    m.ams_readback, m.ams_present = readback, present
    cpu.pc = m.rw(m.rw(0x6006) + 2)
    return m, cpu

# the engine, with Lamplight in its cartridge
img, _ = compile_file('samples/lamplight.txa', ['lib'], title='LAMPLIGHT')
ecart, _ = build.engine_cart(img, 'LAMPLIGHT')
esy = build.symbols(os.path.join(build.B, 'engine.equ'))
def engine(**kw):
    m, cpu = machine(ecart, **kw)
    for _ in range(40_000_000):
        if cpu.pc in (esy['WKY1'], esy['WK21']):          # a key wait: the title page, or a refusal
            return m, 'refused' if 'needs SAMS' in R.screen(m) else 'started'
        cpu.step()
    return m, 'stopped'
m, why = engine()
check('the engine, an ordinary 1M card: it starts (the title page)', why == 'started', R.screen(m)[:300])
m, why = engine(readback=False)
check('the engine, a 1M card whose registers cannot be read back (the 4M board): it starts, and counts 256 pages',
      why == 'started' and m.rw(esy['AMSPGS']) == 256, (why, m.rw(esy['AMSPGS']), R.screen(m)[:300]))
m, why = engine(present=False)
check('the engine with no SAMS card: it refuses, saying so', why == 'refused', (why, R.screen(m)[:300]))

# the workbench
def workbench(**kw):
    m, cpu = machine(wcart, **kw)
    for _ in range(4_000_000):
        cpu.step()
        if cpu.pc == wsy['WK1']:
            return m, 'menu'
    return m, 'stopped'
m, why = workbench(readback=False)
check('the workbench, a card whose registers cannot be read back: its page test passes and it reaches the menu',
      why == 'menu' and 'did not answer' not in R.screen(m), (why, R.screen(m)[:300]))
m, why = workbench(present=False)
check('the workbench with no SAMS card: its page test refuses it, saying so', why == 'stopped' and 'did not answer' in R.screen(m),
      (why, R.screen(m)[:300]))

print('ALL PASS' if not fails else f'{fails} FAILED')
sys.exit(1 if fails else 0)
