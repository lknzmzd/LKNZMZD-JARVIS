"""Explicit, local, read-only tool workflows. No model-generated execution."""
from __future__ import annotations

import ast
import math
import operator
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

MAX_STEPS = 6
MAX_COMMAND = 600
MAX_VALUE = 1e15
OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Mod: operator.mod}
TOOLS = ('time', 'system', 'disk', 'battery', 'calculate')
HELP = ('Local read-only workflows (maximum six steps).\n'
        'tool workflow plan: system; disk; time\n'
        'tool workflow run: calculate 17*19; calculate $prev/2; time\n'
        'Tools: time, system, disk, battery, calculate. $prev is the previous numeric result. '
        'No cloud, files, camera or hardware actions. Plan does not execute tools.')


def _expression(text):
    if not text or len(text) > 120 or not re.fullmatch(r'[0-9.()+*/%\- \t$prev]+', text):
        raise ValueError('Invalid arithmetic expression.')
    tree = ast.parse(text.replace('$prev', 'previous').strip(), mode='eval').body
    nodes = list(ast.walk(tree))
    if len(nodes) > 64:
        raise ValueError('Arithmetic expression too complex.')
    def validate(node):
        if isinstance(node, ast.Constant) and type(node.value) in (float, int):
            if abs(node.value) > MAX_VALUE or not math.isfinite(node.value):
                raise ValueError('Number out of range.')
        elif isinstance(node, ast.Name) and node.id == 'previous':
            pass
        elif isinstance(node, ast.BinOp) and type(node.op) in OPS:
            validate(node.left)
            validate(node.right)
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.UAdd, ast.USub)):
            validate(node.operand)
        else:
            raise ValueError('Unsupported arithmetic operation.')
    validate(tree)
    return tree


def _evaluate(node, previous):
    if isinstance(node, ast.Constant):
        value = float(node.value)
    elif isinstance(node, ast.Name):
        value = previous
    elif isinstance(node, ast.UnaryOp):
        value = _evaluate(node.operand, previous) * (-1 if isinstance(node.op, ast.USub) else 1)
    else:
        value = OPS[type(node.op)](_evaluate(node.left, previous), _evaluate(node.right, previous))
    if value is None or not math.isfinite(value) or abs(value) > MAX_VALUE:
        raise ValueError('Missing numeric input or arithmetic result out of range.')
    return value


def parse_workflow(text):
    if len(text) > MAX_COMMAND:
        raise ValueError('Workflow is too long.')
    parts = [part.strip() for part in text.split(';')]
    if not 1 <= len(parts) <= MAX_STEPS or not all(parts):
        raise ValueError('Specify one to six nonempty steps separated by semicolons.')
    steps = []
    for part in parts:
        name, _, arg = part.partition(' ')
        name, arg = name.lower(), arg.strip()
        if name not in TOOLS or (name != 'calculate' and arg):
            raise ValueError('Unknown tool or unexpected arguments. Use tool workflow help.')
        if name == 'calculate':
            tree = _expression(arg)
            if any(isinstance(n, ast.Name) for n in ast.walk(tree)) and (not steps or steps[-1][0] != 'calculate'):
                raise ValueError('$prev requires a preceding calculation.')
        steps.append((name, arg))
    return steps


def _run_tool(name, arg, previous):
    if name == 'calculate':
        number = _evaluate(_expression(arg), previous)
        return f'{number:.12g}', number
    if name == 'time':
        return datetime.now().astimezone().isoformat(timespec='seconds'), None
    if name == 'system':
        return f'Platform: {sys.platform}; Python: {sys.version.split()[0]}', None
    if name == 'disk':
        usage = shutil.disk_usage(Path(__file__).resolve().parent)
        return f'Project disk: {usage.free / 2**30:.1f} GiB free of {usage.total / 2**30:.1f} GiB', None
    if name == 'battery':
        import psutil
        battery = psutil.sensors_battery()
        if battery is None:
            raise ValueError('Battery data unavailable.')
        return f'Battery: {battery.percent:.0f}%; plugged in: {battery.power_plugged}', None
    raise ValueError('Unknown tool.')


def dispatch_workflow(command, authenticated=False):
    """Return None only for unrelated commands; recognized commands never fall back."""
    text = str(command).strip()
    if not re.match(r'^tool\s+workflow\b', text, flags=re.I):
        return None
    def reply(result, status, steps=None):
        return {'result': result, 'route': 'tool_workflow', 'workflow_status': status,
                'workflow_steps': steps or []}
    if not authenticated:
        return reply('Sign in before using local workflows.', 'auth_required')
    if re.fullmatch(r'tool\s+workflow\s+help', text, flags=re.I):
        return reply(HELP, 'help')
    match = re.fullmatch(r'tool\s+workflow\s+(plan|run)\s*:\s*(.*)', text, flags=re.I | re.S)
    if not match:
        return reply(HELP, 'invalid')
    try:
        steps = parse_workflow(match[2])
    except (ValueError, SyntaxError, OverflowError, RecursionError):
        return reply('Invalid workflow. No tools executed.\n' + HELP, 'invalid')
    trace = [{'step': i, 'tool': name, 'argument': arg, 'status': 'planned'}
             for i, (name, arg) in enumerate(steps, 1)]
    if match[1].lower() == 'plan':
        return reply('Preview only — no tools executed.\n' + '\n'.join(
            f'{t["step"]}. {t["tool"]} {t["argument"]}'.rstrip() for t in trace), 'planned', trace)
    previous = None
    failed = False
    for item in trace:
        if failed:
            item['status'] = 'skipped'
            continue
        start = time.monotonic()
        try:
            item['result'], previous = _run_tool(item['tool'], item['argument'], previous)
            item['status'] = 'completed'
        except Exception as exc:
            item['status'] = 'failed'
            item['result'] = 'Tool unavailable or calculation failed (' + type(exc).__name__ + ').'
            failed = True
        item['duration_ms'] = round((time.monotonic() - start) * 1000, 2)
    status = 'failed' if failed else 'completed'
    lines = [f'Local workflow {status}. No cloud requests or automatic retries.']
    lines += [f'{t["step"]}. {t["tool"]} [{t["status"]}]: {t.get("result", "not executed")}' for t in trace]
    return reply('\n'.join(lines), status, trace)
