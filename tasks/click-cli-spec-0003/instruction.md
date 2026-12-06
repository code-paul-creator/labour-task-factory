# Implement a CLI with `click`

The `click` library is installed in this environment. Write a command-line program in
`/app/cli.py` built with `click` (a single `@click.command()`; no subcommands). It is
run as `python /app/cli.py [OPTIONS] NAME`.

## Interface

- Argument `NAME`: exactly one required positional argument.
- `-c` / `--count INTEGER`: an integer in the inclusive range **1 to 15**.
  Default **15**. If the option is not given on the command line, the value of the
  environment variable `FACTORY_COUNT` is used when it is set. A command-line value always wins
  over the environment variable, and the environment variable wins over the default.
- `--mode TEXT`: one of `plain`, `eco`, `debug` (case-sensitive).
  Default `debug`.
- `-t` / `--tag TEXT`: may be repeated; tags are kept in the order given.
- `--sep TEXT`: separator used to join tags. Default `+`.
- `--loud` / `--quiet`: boolean flag pair, default `--quiet`. If both are given, the last one wins.

## Output

On success, print exactly one line to stdout and exit with code 0:

```
NAME|count=COUNT|mode=MODE|tags=TAGS
```

`TAGS` is the tags joined with the separator, or a single `-` if no tags were given. With `--loud`,
the **entire** line is upper-cased.

Example (illustrative): `python /app/cli.py heidi --count 15 -t blue --loud` prints
`HEIDI|COUNT=15|MODE=DEBUG|TAGS=BLUE`.

## Errors

Any invalid usage (out-of-range or non-integer count, whether given on the command line or via the
environment variable; invalid mode; missing or extra `NAME`; unknown option; option missing its
value) must exit with code **2** and print nothing to stdout.
