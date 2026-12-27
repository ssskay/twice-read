"""Asks an AI model one question about some pictures, through a command-line program you are signed in to.

Claude models go through `claude`, OpenAI models through `codex`. For any other model, name a command in job.json:
    "commands": {"gemini-3-pro": ["my-script", "{prompt_file}", "{pictures}"]}
The command must print the model's answer and nothing else. {pictures} becomes one argument for each picture.

Every question runs in its own empty folder that holds only the pictures, so a model cannot see the other typing,
the finished text or the list of planted mistakes."""
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import tempfile
import time

PAID_KEYS = ("ANTHROPIC_API_KEY", "ANTHROPIC_AUTH_TOKEN", "OPENAI_API_KEY")
COMPANIES = (("claude", "Anthropic"), ("gpt", "OpenAI"), ("gemini", "Google"), ("grok", "xAI"), ("qwen", "Alibaba"), ("llama", "Meta"))


def company(model):
    return next((name for start, name in COMPANIES if model.startswith(start)), model.split("-")[0])


def sha(text):
    return hashlib.sha256(text.encode()).hexdigest()


def on_battery():
    """True on a Mac laptop that is not plugged in. Set ON_BATTERY=ok to run anyway."""
    if not shutil.which("pmset") or os.environ.get("ON_BATTERY") == "ok":
        return False
    return "discharging" in subprocess.run(["pmset", "-g", "batt"], capture_output=True, text=True).stdout


def ask(model, prompt, pictures, commands=None, minutes=12):
    """Returns (answer, record). The record says what was asked, when, and how many tokens it took."""
    if on_battery():
        print("waiting for the power cable", flush=True)
    while on_battery():
        time.sleep(60)
    env = {k: v for k, v in os.environ.items() if k not in PAID_KEYS}  # plan sign-ins only, never a paid key by accident
    folder = tempfile.mkdtemp(prefix="twice-read-")
    record = {"model": model, "company": company(model), "prompt_sha256": sha(prompt), "start": _now()}
    try:
        local = []
        for p in pictures:
            local.append(os.path.join(folder, os.path.basename(p)))
            shutil.copy(p, local[-1])
        names = ", ".join(os.path.basename(p) for p in local)
        run = lambda command, text: subprocess.run(command, input=text, capture_output=True, text=True, timeout=minutes * 60, cwd=folder, env=env)
        if commands and model in commands:
            path = os.path.join(folder, "prompt.txt")
            with open(path, "w", encoding="utf-8") as f:
                f.write(prompt)
            command = []
            for part in commands[model]:
                command += local if part == "{pictures}" else [part.replace("{prompt_file}", path)]
            answer = _good(run(command, None)).stdout
        elif model.startswith("claude"):
            answer = _claude(model, "The pictures are in this folder: %s. Open every one before you answer.\n\n%s" % (names, prompt), run, record)
        elif model.startswith("gpt"):
            answer = _codex(model, "The pictures are attached, in this order: %s.\n\n%s" % (names, prompt), local, folder, run, record)
        else:
            raise RuntimeError('no program is known for %s. Name one under "commands" in job.json.' % model)
        if not answer.strip():
            raise RuntimeError("empty answer")
        record["answer_sha256"] = sha(answer)
        return answer.strip(), record
    finally:
        record["end"] = _now()
        shutil.rmtree(folder, ignore_errors=True)


def _claude(model, prompt, run, record):
    command = ["claude", "-p", "--model", model, "--safe-mode", "--strict-mcp-config", "--tools", "Read", "--allowedTools", "Read(./**)", "--no-session-persistence", "--output-format", "json"]
    reply = json.loads(_good(run(command, prompt)).stdout)
    if isinstance(reply, list):
        reply = [r for r in reply if r.get("type") == "result"][-1]
    if reply.get("is_error"):
        raise RuntimeError("claude: " + str(reply.get("result"))[:200])
    if not any(m.startswith(model) for m in reply.get("modelUsage", {})):
        raise RuntimeError("asked for %s and got %s" % (model, sorted(reply.get("modelUsage", {}))))
    usage = reply.get("usage", {})
    record["tokens_in"] = sum(usage.get(k) or 0 for k in ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens"))
    record["tokens_out"] = usage.get("output_tokens")
    return reply.get("result", "")


def _codex(model, prompt, pictures, folder, run, record):
    answer = os.path.join(folder, "answer.txt")
    command = ["codex", "exec", "--ignore-user-config", "-m", model, "--effort", "medium", "--web-search", "disabled", "--no-read-memories", "--no-subagents"]
    command += ["-s", "read-only", "--skip-git-repo-check", "-C", folder, "--json"]
    for p in pictures:
        command += ["-i", p]
    events = [json.loads(line) for line in _good(run(command + ["-o", answer, "-"], prompt)).stdout.splitlines() if line.startswith("{")]
    usage = [e for e in events if e["type"] == "turn.completed"][-1]["usage"]
    record["tokens_in"], record["tokens_out"] = usage["input_tokens"], usage["output_tokens"]
    with open(answer, encoding="utf-8") as f:
        return f.read()


def _good(done):
    if "unknown option" in (done.stderr or ""):
        raise RuntimeError("%s is too old for this. Update it. (%s)" % (done.args[0], done.stderr.strip()[-120:]))
    if done.returncode:
        raise RuntimeError((done.stderr or done.stdout).strip()[-300:] or "the program stopped with code %d" % done.returncode)
    return done


def as_json(answer):
    """The JSON object in an answer, also when the model put words or a code fence around it."""
    m = re.search(r"\{.*\}", answer, re.S)
    if not m:
        raise ValueError("no JSON in the answer")
    return json.loads(m.group())


def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
