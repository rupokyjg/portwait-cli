# portwait-cli

Cron jobs and compose stacks keep racing the services they depend on. This
waits for a TCP port to answer, with a capped backoff so it stops hammering
once the first few probes miss.

## Behavior

- Parses `host:port`, bare `:port` (defaults to 127.0.0.1) and `[::1]:port`.
- Probes with `socket.create_connection`, never more than one socket at a time.
- Delay grows by `--factor` from `--interval` and stops at `--max-interval`.
- Gives up at `--timeout` seconds; the last probe is not retried after that.
- `--json` prints the attempt list, `--log FILE` appends one JSON line per run.
- Exit codes: 0 open, 1 timed out, 2 bad arguments.

## Usage

```sh
python -m portwait db.local:5432 --timeout 30 --interval 0.5
# db.local:5432 open after 2.31s (4 probes)

python -m portwait :8080 --timeout 10 --json --log .portwait.jsonl
```

Sample JSON output:

```json
{
  "host": "127.0.0.1",
  "port": 8080,
  "connected": true,
  "elapsed": 0.512,
  "attempts": [
    {"number": 1, "elapsed": 0.011, "delay": 0.5, "connected": false, "error": "ConnectionRefusedError"}
  ]
}
```

## Caveats

- Wall clock timeouts are approximate; a slow DNS lookup counts against it.
- The log file is appended to, so rotate or truncate it yourself.
- No UDP, no TLS handshake, no command execution after the port opens.

## Tests

```sh
python -m unittest discover -s tests -v
```
