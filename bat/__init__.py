from dataclasses import dataclass

from .example import Config


@dataclass
class ServerConfig:
    host: str = '0.0.0.0'
    port: str = '5000'
    debug: bool = True


@dataclass
class GlobalConfig:
    # example module with configuration dataclass
    example: Config
    server: ServerConfig
