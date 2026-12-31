# Data Cleaner ID — Indonesian CSV Cleaner MCP Server
[![MCPize](https://mcpize.com/badge/@wbl8767/data-cleaner-id)](https://mcpize.com/mcp/data-cleaner-id)

MCP tools for AI agents working with messy Indonesian business data.
Input is CSV/TSV text you already own — no scraping, no external calls.

## Connect via MCPize

Connect this MCP server to Claude Code using the MCPize CLI.

```bash
npx mcpize install data-cleaner-id --client claude-code
```

Or connect at: **https://mcpize.com/mcp/data-cleaner-id**

## Tools

- `clean_csv` — trim cells, drop empty/duplicate rows, snake_case headers,
  Indonesian phones to +62, IDR amounts (`Rp 1.250.000`) to numbers,
  dates to ISO. Comma, semicolon, tab, or pipe separated.
- `profile_csv` — per-column nulls, uniques, inferred type, min/max/sum.
- `normalize_phone_id` — `0812-3456-7890` → `+6281234567890`.
- `parse_idr` — `Rp 1.250.000` → `1250000`.

## Example (synthetic data)

Input:

```csv
Nama;No HP;Total;Tanggal
Budi;0812-3456-7890;Rp 1.250.000;31/12/2026
Budi;0812-3456-7890;Rp 1.250.000;31/12/2026
```

`clean_csv` returns one deduplicated row with headers
`nama,no_hp,total,tanggal`, phone `+6281234567890`, total `1250000`,
date `2026-12-31`.

## Pricing

Free 100 requests/day. Pro $9/month. Pay-per-call (x402 USDC):
clean_csv $0.01, profile_csv $0.005, normalize_phone_id / parse_idr $0.001.

Built with AI assistance; all examples are synthetic.