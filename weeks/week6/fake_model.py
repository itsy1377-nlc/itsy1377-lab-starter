"""Lab 6 Part F, last resort: a FAKE AI model for testing. It is not a real AI.

Use it only when no real model works for you. It runs on your own computer (127.0.0.1),
needs no account and no internet, and costs nothing. It answers in the same OpenAI-compatible
format a real service uses, so your agent's whole real path runs: the address, the key header,
the tool calls and the loop's memory. It picks tools by simple fixed rules, not by thinking:
    1. read_failed_logins with min_count 20 (or the number in Dana's goal)
    2. lookup_ip for each IP that came back
    3. open_ticket for each IP the API calls "malicious"
    4. a short report that starts "FAKE MODEL"
A run with it shows your tools and agent work. It doesn't count as a real model's run in your notes.

Your capstone mission (Week 8) may have no read_failed_logins tool. Then it uses other fixed rules:
    1. each read tool that needs no input, once, in the order your tool list gives them
    2. each read tool that needs one input. It fills in a value that came back before, like an
       ip, a hostname or a username. It does this up to 3 times for each tool.
    3. a short report that starts "FAKE MODEL". It stops after 8 tool calls in all.
A read tool's name starts with a word like read, get, list, lookup, find or check. Its name
has no action word, like lock, send or delete. Its description ends with "Read only." and
doesn't say "action" or "one-way". The fake model never calls any other tool, so it never takes an
action. A person decides those.

How to use it (2 terminals, both in your helper-agent folder, virtual environment on):
    Terminal 1:  python weeks/week6/fake_model.py
    .env:        LLM_BASE_URL=http://127.0.0.1:8765/v1
                 LLM_API_KEY=made-up-key           (any made-up text; never a real key)
                 LLM_MODEL=fake-model
    Terminal 2:  python weeks/week6/lab6_agent.py --brain real
                 (capstone: your mission's own command, with --brain real)
Stop it with Ctrl+C. It uses only Python's standard library.
"""
import argparse
import json
import re
import socketserver
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HOST = "127.0.0.1"  # this computer only. The fake model refuses any other address.
PORT = 8765
MODEL_NAME = "fake-model-for-testing"
NOTICE = "FAKE MODEL for testing, not a real AI. It picks tools by fixed rules."
MAX_BODY = 1_000_000  # bytes. A request bigger than this is refused.


# ---------- The fixed rules ----------

def past_calls(messages):
    """List the agent's earlier tool calls, in order, as (name, args, result)."""
    # Set up: each call's id, so a "tool" message can find the call it answers
    calls = {}
    done = []
    # Repeat for each message
    for message in messages:
        if not isinstance(message, dict):
            continue
        if message.get("role") == "assistant":
            tool_calls = message.get("tool_calls")
            for call in tool_calls if isinstance(tool_calls, list) else []:
                if not isinstance(call, dict) or not isinstance(call.get("function"), dict):
                    continue
                if not isinstance(call.get("id"), str):
                    continue
                function = call["function"]
                try:
                    args = json.loads(function.get("arguments") or "{}")
                except (TypeError, ValueError):
                    args = {}
                if not isinstance(args, dict):
                    args = {}
                calls[call["id"]] = (function.get("name", ""), args)
        elif message.get("role") == "tool" and isinstance(message.get("tool_call_id"), str) \
                and message["tool_call_id"] in calls:
            name, args = calls[message["tool_call_id"]]
            try:
                result = json.loads(message.get("content") or "null")
            except (TypeError, ValueError):
                result = message.get("content")
            done.append((name, args, result))
    return done


def goal_number(messages):
    """Find the number in a goal like "20 or more failed logins". 20 if there's none."""
    for message in messages:
        if isinstance(message, dict) and message.get("role") == "user":
            found = re.search(r"(\d+) or more", str(message.get("content") or ""))
            if found:
                return int(found.group(1))
    return 20


def next_step(messages, tool_names, specs=None):
    """Pick the next step by the fixed rules. Returns ("tool", name, args) or ("final", text).
    specs maps each tool's name to its spec's "function" part. The mission rules need it."""
    # Get input: what the agent did so far
    done = past_calls(messages)
    read = [result for name, _, result in done if name == "read_failed_logins"]
    looked_up = {str(args.get("ip")): result for name, args, result in done if name == "lookup_ip"}
    ticketed = {str(args.get("title")) for name, args, _ in done if name == "open_ticket"}
    # Rule 1: read the analyzer's list first. No read_failed_logins: the mission rules instead.
    if "read_failed_logins" not in tool_names:
        return mission_step(done, tool_names, specs or {})
    if not read:
        return ("tool", "read_failed_logins", {"min_count": goal_number(messages)})
    flagged = read[-1]
    if not isinstance(flagged, list):
        return ("final", f"read_failed_logins gave back an error, so I stopped: {json.dumps(flagged)[:300]}")
    ips = [str(item.get("ip")) for item in flagged if isinstance(item, dict) and item.get("ip")]
    # Rule 2: look up each IP that came back, once
    if "lookup_ip" in tool_names:
        for ip in ips:
            if ip not in looked_up:
                return ("tool", "lookup_ip", {"ip": ip})
    # Rule 3: one ticket for each IP the API calls malicious
    if "open_ticket" in tool_names:
        for ip in ips:
            answer = looked_up.get(ip)
            if isinstance(answer, dict) and answer.get("reputation") == "malicious":
                if f"Malicious IP {ip}" not in ticketed:
                    details = f"The practice API says {ip} is malicious ({answer.get('category', 'no category')})."
                    return ("tool", "open_ticket", {"title": f"Malicious IP {ip}", "details": details,
                                                    "severity": "high"})
    # Rule 4: the report
    return ("final", report(ips, looked_up, ticketed))


def report(ips, looked_up, ticketed):
    """Build the short report: what the API said about each IP, and what was done."""
    lines = [f"I read {len(ips)} IPs from read_failed_logins."]
    for ip in ips:
        answer = looked_up.get(ip)
        if not isinstance(answer, dict):
            lines.append(f"{ip}: not looked up.")
        elif "reputation" in answer:
            ticket = " I opened a ticket." if f"Malicious IP {ip}" in ticketed else " No ticket."
            lines.append(f"{ip}: the API says {answer['reputation']}.{ticket}")
        else:
            lines.append(f"{ip}: lookup_ip gave back an error: {answer.get('error', 'no error name')}.")
    return " ".join(lines)


# ---------- The mission rules (no read_failed_logins) ----------

NO_READ_TOOL = ("The agent offered no tool named read_failed_logins, so I stopped. "
                "Check TOOL_SPECS in lab6_tools.py (Part E, Step 4).")
NO_MISSION_TOOL = (" For a capstone mission, give the agent a read tool that needs no input. Its name starts "
                   "with a word like read, get or list, and its description ends with \"Read only.\"")
READ_WORDS = {"read", "get", "list", "lookup", "look", "find", "search", "check", "count", "show", "load",
              "fetch", "parse", "compare", "rank", "sort", "score", "match", "view", "query", "summarize",
              "inspect", "review", "examine", "describe", "analyze", "tally"}
# A word like these anywhere in a tool's name or description makes it an action, even after a read word.
# A word like these anywhere in a tool's name makes it an action, even after a read word (like check_and_lock).
ACTION_NAME_WORDS = {"lock", "unlock", "disable", "enable", "delete", "remove", "rid", "send", "notify", "block",
                     "ban", "quarantine", "isolate", "accept", "approve", "deny", "reset", "kill", "write", "create",
                     "mark", "restart", "archive", "revoke", "grant", "forward", "reply", "save", "change",
                     "install", "shutdown", "execute", "exec", "warn", "upload", "pay", "transfer", "launch",
                     "purge", "wipe", "erase", "assign", "escalate", "submit", "publish", "share", "post"}
# The description must end with this sentence, like the course's tool lines (Week 5: "Read tools only look").
# Only a last sentence of its own counts, so "This tool is not read only; it emails." never does.
READ_ONLY = re.compile(r"(?:^|[.!?]\s+)read[- ]only\.?\s*$", re.IGNORECASE)
ACTION_WORDS = re.compile(r"\baction\b|one[- ]way|can'?t be undone|cannot be undone", re.IGNORECASE)
SAME_FACT = [{"ip", "src_ip", "source_ip", "ip_address"}, {"hostname", "host"}, {"username", "user"}]
CALLS_PER_TOOL = 3  # a read tool that needs one input runs for the first 3 values only
MAX_CALLS = 8  # all the tool calls in one run. The course loop stops at 10 steps.
MAX_VALUE = 200  # characters. A longer value that came back is never passed on as an input.


def is_read_tool(name, spec):
    """A read tool: its name starts with a read word and has no action word, and its description ends with the
    sentence "Read only." and doesn't say "action" or "one-way". It fails closed: anything else counts as an
    action, so the fake model never calls it. A tool with no description, or with no "Read only." at its end,
    is never called."""
    if not isinstance(name, str) or not isinstance(spec, dict) or not isinstance(spec.get("description"), str):
        return False
    words = [word.lower() for word in re.findall(r"[A-Za-z][a-z]*", name)]  # read_alerts, readAlerts: read, alerts
    if not words or words[0] not in READ_WORDS or ACTION_NAME_WORDS.intersection(words):
        return False
    return bool(READ_ONLY.search(spec["description"])) and not ACTION_WORDS.search(spec["description"])


def needed_inputs(spec):
    """The names of the inputs a tool must get (its spec's "required" list)."""
    parameters = spec.get("parameters")
    required = parameters.get("required") if isinstance(parameters, dict) else None
    if not isinstance(required, list):
        return []
    return [item for item in required if isinstance(item, str)]


def same_value(value):
    """A value as text, to tell if 2 values are the same: "17" and 17 are, and true and "true" are."""
    return value.strip() if isinstance(value, str) else json.dumps(value)


def is_plain_value(value):
    """Text, a whole number, a number like 9.8, or true/false: a value the fake model may pass on."""
    if isinstance(value, float):
        return value == value and value not in (float("inf"), float("-inf"))  # not NaN, not infinite
    return isinstance(value, (str, int, bool))


def found_values(results, wanted):
    """Every value that came back under a key named like `wanted` (ip, host, user...), in order, once each."""
    keys = {wanted}
    for group in SAME_FACT:
        if wanted in group:
            keys = group
    values = []
    seen = set()

    def walk(item, depth):
        if depth > 3:
            return
        if isinstance(item, list):
            for part in item:
                walk(part, depth + 1)
        elif isinstance(item, dict):
            for key, value in item.items():
                if key in keys and is_plain_value(value):
                    text = same_value(value)
                    if text and len(text) <= MAX_VALUE and text not in seen:
                        seen.add(text)
                        values.append(value.strip() if isinstance(value, str) else value)  # a number stays one
                else:
                    walk(value, depth + 1)

    for result in results:
        walk(result, 0)
    return values


def mission_step(done, tool_names, specs):
    """The mission rules: each read tool with no input, then each read tool with one input. Never an action."""
    # Set up: the read tools the agent offers, in its order
    names = []
    for name in tool_names:
        if isinstance(name, str) and name not in names:
            names.append(name)
    readers = [name for name in names if is_read_tool(name, specs.get(name))]
    if not done and not any(not needed_inputs(specs[name]) for name in readers):
        return ("final", NO_READ_TOOL + (NO_MISSION_TOOL if names else ""))
    if len(done) < MAX_CALLS:
        called = {name for name, _, _ in done}
        # Rule 1: each read tool that needs no input, once
        for name in readers:
            if not needed_inputs(specs[name]) and name not in called:
                return ("tool", name, {})
        # Rule 2: each read tool that needs one input, with values that came back before
        results = [result for _, _, result in done]
        for name in readers:
            inputs = needed_inputs(specs[name])
            if len(inputs) != 1:
                continue
            used = [same_value(args.get(inputs[0])) for tool, args, _ in done if tool == name]
            for value in found_values(results, inputs[0]):
                if len(used) >= CALLS_PER_TOOL:
                    break
                if same_value(value) not in used:
                    return ("tool", name, {inputs[0]: value})
    # Rule 3: the report
    called = {name for name, _, _ in done}
    return ("final", mission_report(done, [name for name in names if name not in called]))


def mission_report(done, not_called):
    """Build the short report: what each read tool gave back, and the tools it didn't call."""
    lines = [f"I made {len(done)} read tool call(s) by fixed rules."]
    for name, args, result in done:
        what = name + (" (" + ", ".join(f"{key} {value}" for key, value in args.items()) + ")" if args else "")
        if isinstance(result, list):
            lines.append(f"{what} gave back {len(result)} item(s).")
        elif isinstance(result, dict) and "blocked" in result:
            lines.append(f"{what} was blocked: {str(result['blocked'])[:120]}.")
        elif isinstance(result, dict) and "error" in result:
            lines.append(f"{what} gave back an error: {str(result['error'])[:60]}.")
        elif isinstance(result, dict):
            lines.append(f"{what} gave back {len(result)} fact(s).")
        else:
            lines.append(f"{what} gave back: {json.dumps(result)[:80]}.")
    if len(done) >= MAX_CALLS:
        lines.append(f"I stopped after {MAX_CALLS} tool calls.")
    if not_called:
        lines.append(f"I called no other tool ({', '.join(not_called)}). A person decides on any action.")
    return " ".join(lines)


def chat_reply(request, number):
    """Turn a chat/completions request into a reply in the OpenAI-compatible format."""
    # Get input: the tool names the agent offers
    tool_names = []
    specs = {}
    tools = request.get("tools")
    for spec in tools if isinstance(tools, list) else []:
        # A spec that isn't in the tool_spec shape is skipped, as if the tool weren't offered.
        if isinstance(spec, dict) and isinstance(spec.get("function"), dict):
            tool_names.append(spec["function"].get("name"))
            if isinstance(spec["function"].get("name"), str):
                specs.setdefault(spec["function"]["name"], spec["function"])
    messages = request.get("messages")
    if not isinstance(messages, list):
        messages = []
    # Decide
    step = next_step(messages, tool_names, specs)
    if step[0] == "tool":
        _, name, args = step
        message = {"role": "assistant", "content": f"{NOTICE} Calling {name}.",
                   "tool_calls": [{"id": f"call_fake_{number}", "type": "function",
                                   "function": {"name": name, "arguments": json.dumps(args)}}]}
        finish = "tool_calls"
    else:
        message = {"role": "assistant", "content": f"{NOTICE} Report: {step[1]}"}
        finish = "stop"
    # Return
    return {"id": f"fake-{number}", "object": "chat.completion", "model": MODEL_NAME, "fake_model": NOTICE,
            "choices": [{"index": 0, "message": message, "finish_reason": finish}]}


# ---------- The web server (this computer only) ----------

class FakeModel(BaseHTTPRequestHandler):
    replies = 0  # how many replies so far, for the call ids

    def do_POST(self):
        # Check the address: only .../chat/completions
        if not self.path.rstrip("/").endswith("/chat/completions"):
            return self.send_json(404, error_body("Not found. Set LLM_BASE_URL to the address the fake model printed."))
        # Check the key header is there. Any value works, and it's never shown or saved.
        header = self.headers.get("Authorization", "")
        if not header.startswith("Bearer ") or header[len("Bearer "):].strip() == "":
            return self.send_json(401, error_body("No key header. Put any made-up text in LLM_API_KEY. "
                                                  "Never a real key."))
        # Get input
        try:
            size = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            size = -1
        if size < 0 or size > MAX_BODY:
            return self.send_json(413, error_body("The request is too big or has no size."))
        try:
            request = json.loads(self.rfile.read(size) or b"null")
        except ValueError:
            return self.send_json(400, error_body("The request isn't JSON."))
        if not isinstance(request, dict):
            return self.send_json(400, error_body("The request isn't a chat/completions request."))
        # Answer
        FakeModel.replies += 1
        try:
            reply = chat_reply(request, FakeModel.replies)
        except Exception:  # a safety net: an odd request gets an answer, never a dropped connection
            return self.send_json(400, error_body("The fake model couldn't read this request."))
        return self.send_json(200, reply)

    def do_GET(self):
        self.send_json(404, error_body("The fake model answers only POST .../chat/completions."))

    def send_json(self, status, body):
        data = json.dumps(body).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, form, *args):
        pass  # the standard log is replaced by log_request below

    def log_request(self, code="-", size="-"):
        # One short line per request. It never shows a header, so it never shows the key.
        print(f"fake model: {self.command} {self.path.split('?')[0]} -> {code}", flush=True)


def error_body(text):
    return {"error": {"message": f"{NOTICE} {text}"}}


class LocalServer(ThreadingHTTPServer):
    """A server that skips the look-up of this computer's name, so a Mac never asks about local networks."""

    def server_bind(self):
        socketserver.TCPServer.server_bind(self)
        self.server_name = HOST
        self.server_port = self.server_address[1]


def make_server(host=HOST, port=PORT):
    """Make the fake model's server. It refuses any address but 127.0.0.1."""
    if host != HOST:
        raise ValueError(f"The fake model runs on {HOST} only (this computer), not on {host!r}.")
    return LocalServer((HOST, port), FakeModel)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Lab 6: a fake AI model for testing (not a real AI)")
    parser.add_argument("--host", default=HOST, help="must be 127.0.0.1 (this computer only)")
    parser.add_argument("--port", type=int, default=PORT, help=f"the port to use (default {PORT}; 0 picks a free one)")
    options = parser.parse_args(argv)
    if not 0 <= options.port <= 65535:
        print(f"The port must be a number from 0 to 65535, not {options.port}.")
        return 2
    try:
        server = make_server(options.host, options.port)
    except ValueError as error:
        print(error)
        return 2
    except OSError as error:
        print(f"Can't start on port {options.port} ({type(error).__name__}). Try --port with another number.")
        return 1
    base_url = f"http://{HOST}:{server.server_port}/v1"
    print(NOTICE, flush=True)
    print(f"It runs on this computer only: {base_url}", flush=True)
    print(f"In .env: LLM_BASE_URL={base_url}  LLM_API_KEY=made-up-key  LLM_MODEL=fake-model", flush=True)
    print("Any made-up key works. Never use a real key here.", flush=True)
    print("Then, in another terminal: python weeks/week6/lab6_agent.py --brain real   (Ctrl+C stops this)",
          flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nFake model stopped.")
    finally:
        server.server_close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
