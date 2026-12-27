from argparse import Namespace
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import Mock, patch

from ..conf import get_config


@dataclass
class Module:
    arg_1: str = 'dataclass default'
    arg_2: str = 'another default'


@dataclass
class Schema:
    module: Module


EXAMPLE_CONFIG_YAML = '''
batconf:
    default_env: example

example:
    bat:
        module:
            arg_1: from file

alt:
    bat:
        module:
            arg_1: from alt
'''


class GetConfigTests(TestCase):

    def setUp(t):
        directory = TemporaryDirectory()
        t.addCleanup(directory.cleanup)
        t.filename = str(Path(directory.name) / 'test.yaml')
        Path(t.filename).write_text(EXAMPLE_CONFIG_YAML, encoding='utf-8')
        env = patch.dict('os.environ', clear=True)
        env.start()
        t.addCleanup(env.stop)

    def test_default_values(t):
        conf = get_config(Schema, config_file_name=t.filename)
        t.assertEqual(conf.module.arg_2, 'another default')

    def test_arg_cli_args(t):
        cli_args = Namespace(**{'bat.module.arg_1': 'from CLI'})
        with patch.dict('os.environ', BAT_MODULE_ARG_1='from env'):
            conf = get_config(
                Schema, cli_args=cli_args, config_file_name=t.filename
            )
            t.assertEqual(conf.module.arg_1, 'from CLI')

    def test_env(t):
        with patch.dict('os.environ', BAT_MODULE_ARG_1='from env'):
            conf = get_config(Schema, config_file_name=t.filename)
            t.assertEqual(conf.module.arg_1, 'from env')

    def test_arg_config_file(t):
        config_file = Mock()
        config_file.get.return_value = 'injected'
        conf = get_config(Schema, config_file=config_file)
        t.assertEqual(conf.module.arg_1, 'injected')
        config_file.get.assert_called_once_with('arg_1', 'bat.module')

    def test_arg_config_file_name(t):
        conf = get_config(Schema, config_file_name=t.filename)
        t.assertEqual(conf.module.arg_1, 'from file')

    def test_arg_config_env(t):
        conf = get_config(Schema, config_file_name=t.filename, config_env='alt')
        t.assertEqual(conf.module.arg_1, 'from alt')

    def test__getattr__missing_attribute(t):
        conf = get_config(Schema, config_file_name=t.filename)
        with t.assertRaises(AttributeError):
            conf._sir_not_appearing_in_this_film
