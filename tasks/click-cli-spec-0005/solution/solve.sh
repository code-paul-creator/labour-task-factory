#!/bin/bash
set -e
APP_DIR="${APP_DIR:-/app}"
mkdir -p "$APP_DIR"
cat > "$APP_DIR/cli.py" << 'PYEOF'
import click


@click.command()
@click.argument("name")
@click.option("-c", "--count", type=click.IntRange(2, 17), default=16, envvar='TOOL_COUNT')
@click.option("--mode", type=click.Choice(['debug', 'plain', 'fast']), default='debug')
@click.option("-t", "--tag", "tags", multiple=True)
@click.option("--sep", default=',')
@click.option("--loud/--quiet", default=False)
def main(name, count, mode, tags, sep, loud):
    joined = sep.join(tags) if tags else "-"
    line = f"{name}|count={count}|mode={mode}|tags={joined}"
    click.echo(line.upper() if loud else line)


if __name__ == "__main__":
    main()
PYEOF
