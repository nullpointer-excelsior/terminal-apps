import click

from .download import download_cmd
from .metadata import metadata_cmd
from .playlist import playlist_cmd
from .transcript import transcript_cmd


@click.group(help="Operaciones con YouTube")
def cli():
    pass


cli.add_command(download_cmd)
cli.add_command(playlist_cmd)
cli.add_command(transcript_cmd)
cli.add_command(metadata_cmd)


if __name__ == "__main__":
    cli()
