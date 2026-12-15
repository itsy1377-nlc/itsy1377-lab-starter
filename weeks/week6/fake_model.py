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

How to use it (2 terminals, both in your helper-agent folder, virtual environment on):
    Terminal 1:  python weeks/week6/fake_model.py
    .env:        LLM_BASE_URL=http://127.0.0.1:8765/v1
                 LLM_API_KEY=made-up-key           (any made-up text; never a real key)
                 LLM_MODEL=fake-model
    Terminal 2:  python weeks/week6/lab6_agent.py --brain real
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


def next_step(messages, tool_names):
    """Pick the next step by the fixed rules. Returns ("tool", name, args) or ("final", text)."""
    # Get input: what the agent did so far
    done = past_calls(messages)
    read = [result for name, _, result in done if name == "read_failed_logins"]
    looked_up = {str(args.get("ip")): result for name, args, result in done if name == "lookup_ip"}
    ticketed = {str(args.get("title")) for name, args, _ in done if name == "open_ticket"}
    # Rule 1: read the analyzer's list first
    if "read_failed_logins" not in tool_names:
        return ("final", "The agent offered no tool named read_failed_logins, so I stopped. "
                         "Check TOOL_SPECS in lab6_tools.py (Part E, Step 4).")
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


def chat_reply(request, number):
    """Turn a chat/completions request into a reply in the OpenAI-compatible format."""
    # Get input: the tool names the agent offers
    tool_names = []
    tools = request.get("tools")
    for spec in tools if isinstance(tools, list) else []:
        # A spec that isn't in the tool_spec shape is skipped, as if the tool weren't offered.
        if isinstance(spec, dict) and isinstance(spec.get("function"), dict):
            tool_names.append(spec["function"].get("name"))
    messages = request.get("messages")
    if not isinstance(messages, list):
        messages = []
    # Decide
    step = next_step(messages, tool_names)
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
