from argparse import Namespace

from batconf import (
    Configuration, EnvSource, NamespaceSource, SourceList, YamlSource,
)
from batconf.sources.types import FileSourceP
from batconf.types import ConfigP

from bat import GlobalConfig


def get_config(
    config_class: type[ConfigP] = GlobalConfig,
    cli_args: Namespace | None = None,
    config_file: FileSourceP | None = None,
    config_file_name: str | None = None,
    config_env: str | None = None,
) -> Configuration:
    if config_file is None:
        config_file = YamlSource(
            config_file_name or 'config.yaml', config_env=config_env
        )
    sources = SourceList([
        NamespaceSource(cli_args) if cli_args is not None else None,
        EnvSource(),
        config_file,
    ])
    return Configuration(sources, config_class, path='bat')
