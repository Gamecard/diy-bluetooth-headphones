# SPDX-License-Identifier: GPL-3.0-or-later
import json, os, subprocess, sys
PROJEKT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))  # Wurzel des Repos
class MCP:
    def __init__(self):
        self.p = subprocess.Popen(["solidcraft-mcp","--headless","--allow-path",PROJEKT],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, bufsize=1)
        self.i = 0
        self.req("initialize", {"protocolVersion":"2024-11-05","capabilities":{},"clientInfo":{"name":"cli","version":"1"}})
        self.p.stdin.write(json.dumps({"jsonrpc":"2.0","method":"notifications/initialized"})+"\n")
    def req(self, method, params):
        self.i += 1
        self.p.stdin.write(json.dumps({"jsonrpc":"2.0","id":self.i,"method":method,"params":params})+"\n"); self.p.stdin.flush()
        while True:
            line = self.p.stdout.readline()
            if not line: raise RuntimeError("server closed")
            m = json.loads(line)
            if m.get("id") == self.i: return m
    def call(self, name, args):
        r = self.req("tools/call", {"name":name,"arguments":args})
        if "error" in r: return {"error": r["error"]}
        out=[]
        for c in r["result"].get("content",[]):
            out.append(c.get("text") if c["type"]=="text" else f"<{c['type']}>")
        return "\n".join(out)
if __name__ == "__main__":
    m = MCP()
    tools = m.req("tools/list", {})["result"]["tools"]
    print(len(tools), "Tools:", ", ".join(t["name"] for t in tools))
