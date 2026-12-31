"""MCP server (stdio JSON-RPC) for MCPize listing. Stdlib only.

Tools: clean_csv, profile_csv, normalize_phone_id, parse_idr
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cleaner import clean_csv, normalize_phone_id, parse_idr, profile_csv  # noqa: E402

TOOLS = [
    {"name": "clean_csv",
     "description": "Clean messy CSV/TSV text: trim, drop empty/duplicate rows, "
                    "normalize headers, Indonesian phones (+62), IDR amounts, dates to ISO.",
     "inputSchema": {"type": "object", "properties": {
         "csv_text": {"type": "string"},
         "dedupe": {"type": "boolean", "default": True}},
         "required": ["csv_text"]}},
    {"name": "profile_csv",
     "description": "Profile CSV text: per-column nulls, uniques, type, min/max/sum.",
     "inputSchema": {"type": "object", "properties": {
         "csv_text": {"type": "string"}}, "required": ["csv_text"]}},
    {"name": "normalize_phone_id",
     "description": "Normalize an Indonesian phone number to +62 format.",
     "inputSchema": {"type": "object", "properties": {
         "value": {"type": "string"}}, "required": ["value"]}},
    {"name": "parse_idr",
     "description": "Parse an Indonesian Rupiah amount like 'Rp 1.250.000' into a number.",
     "inputSchema": {"type": "object", "properties": {
         "value": {"type": "string"}}, "required": ["value"]}},
]


def call_tool(name, args):
    if name == "clean_csv":
        return clean_csv(args["csv_text"], dedupe=bool(args.get("dedupe", True)))
    if name == "profile_csv":
        return profile_csv(args["csv_text"])
    if name == "normalize_phone_id":
        return {"result": normalize_phone_id(args["value"])}
    if name == "parse_idr":
        return {"result": parse_idr(args["value"])}
    raise ValueError(f"unknown tool: {name}")


def handle(msg):
    method, mid = msg.get("method"), msg.get("id")
    if method == "initialize":
        result = {"protocolVersion": "2024-11-05",
                  "capabilities": {"tools": {}},
                  "serverInfo": {"name": "data-cleaner-id", "version": "1.0.0"}}
    elif method == "tools/list":
        result = {"tools": TOOLS}
    elif method == "tools/call":
        params = msg.get("params", {})
        try:
            out = call_tool(params.get("name"), params.get("arguments", {}))
            result = {"content": [{"type": "text",
                                   "text": json.dumps(out, ensure_ascii=False)}]}
        except Exception as exc:  # surfaced to the client as tool error
            result = {"content": [{"type": "text", "text": f"Error: {exc}"}],
                      "isError": True}
    elif method and method.startswith("notifications/"):
        return None
    else:
        return {"jsonrpc": "2.0", "id": mid,
                "error": {"code": -32601, "message": f"method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        response = handle(json.loads(line))
        if response is not None:
            sys.stdout.write(json.dumps(response) + "\n")
            sys.stdout.flush()


if __name__ == "__main__":
    main()
