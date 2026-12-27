import signal
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch, Mock

from ..cli import (
    argparser,
    BATCLI,
    get_config,
    Commands,
    logging,
    argparse,
)


SRC = 'bat.cli'


class ArgparserTests(TestCase):

    def test_argparser(t):
        argparser()


class BATCLITests(TestCase):

    def setUp(t):
        patches = ['exit', 'get_config', ]
        for target in patches:
            patcher = patch(f'{SRC}.{target}', autospec=True)
            setattr(t, target, patcher.start())
            t.addCleanup(patcher.stop)

    def validate_commands(t, commands):
        for cmd in commands:
            with t.subTest(cmd):
                func = '_'.join(cmd.split())
                with patch(f'{SRC}.Commands.{func}', autospec=True) as m_cmd:
                    m_cmd.__name__ = func
                    ARGS = cmd.split()
                    BATCLI(ARGS)
                    args = argparser().parse_args(ARGS)
                    t.get_config.assert_called_with(
                        cli_args=args,
                        config_file_name=args.config_file,
                        config_env=args.config_env,
                    )
                    m_cmd.assert_called_with(
                        t.get_config.return_value
                    )
                    t.exit.assert_called_with(0)

    @patch(f'{SRC}.Commands.set_log_level', autospec=True)
    def test_set_log_level(t, set_log_level):
        args = ['--debug', 'hello', ]
        BATCLI(args)
        set_log_level.assert_called_with(argparser().parse_args(args))
        t.exit.assert_called_with(0)

    def test_missing_command(t):
        '''prints help if no arguments are given
        '''
        # a real parser, so func defaults to the real help closure
        parser = argparser()
        parser.print_help = Mock(wraps=parser.print_help)

        with patch(f'{SRC}.argparser', return_value=parser):
            BATCLI([])

        parser.print_help.assert_called_with()

    @patch('builtins.print')
    def test_command_error(t, print):
        '''prints the error message, and help if a command throws an error
        '''
        exc = Exception()

        def fail(conf):
            raise exc

        args = argparser().parse_args([])
        args.func = fail
        parser = Mock(argparse.ArgumentParser)
        parser.parse_args.return_value = args

        with patch(f'{SRC}.argparser', return_value=parser):
            BATCLI([])

        print.assert_called_with(exc)
        parser.print_help.assert_called_with()

    def test_commands(t):
        commands = [
            'hello',
            'run_functional_tests',
            'run_container_tests',
        ]

        t.validate_commands(commands)

    # TODO: full coverage of CLI arguments that trigger commands


class ConfigurationTests(TestCase):

    @patch.dict('os.environ', BAT_SERVER_HOST='from-env', BAT_SERVER_PORT='8000')
    @patch('bat.server.server.start_api_server')
    def test_server_arguments(t, start):
        args = argparser().parse_args(['server', '--port', '9000', 'start'])
        conf = get_config(cli_args=args)
        args.func(conf)
        start.assert_called_once_with(host='from-env', port='9000', debug=True)

    @patch(f'{SRC}.exit')
    @patch(f'{SRC}.Commands.hello')
    @patch.dict('os.environ', clear=True)
    def test_config_file(t, hello, exit):
        filename = Path(__file__).resolve().parents[2] / 'example.config.yaml'
        BATCLI(['--conf', str(filename), 'hello'])
        conf = hello.call_args.args[0]
        t.assertEqual(conf.example.parameter, 'example_value')
        exit.assert_called_once_with(0)


class CommandsTests(TestCase):

    @patch(f'{SRC}.PROGRAM', 'renamed')
    @patch('subprocess.Popen')
    @patch('os.kill')
    @patch('time.sleep')
    @patch(f'{SRC}.Commands.test')
    def test_runner_commands(t, run, sleep, kill, popen):
        for command, expected in [
            (Commands.run_functional_tests, ['renamed', 'server', 'start']),
            (Commands.run_container_tests, ['docker-compose', 'up']),
        ]:
            with t.subTest(command=command):
                conf = Mock()
                command(conf)
                popen.assert_called_with(expected)
                run.assert_called_with(conf)
                kill.assert_called_with(popen.return_value.pid, signal.SIGTERM)

    @patch('unittest.TextTestRunner')
    @patch('unittest.TestLoader')
    def test_functional_test_discovery(t, loader, runner):
        server_test = argparser().parse_args(['server', 'test']).func
        for command in [server_test, Commands.test]:
            with t.subTest(command=command):
                loader.reset_mock()
                runner.reset_mock()
                command(Mock())
                loader.return_value.discover.assert_called_once_with(
                    'functional_tests', pattern='*_test.py'
                )
                runner.return_value.run.assert_called_once_with(
                    loader.return_value.discover.return_value
                )

    @patch(f'{SRC}.log', autospec=True)
    def test_set_log_level(t, log):
        with t.subTest('default to ERROR'):
            args = argparse.Namespace(loglevel=logging.INFO)
            Commands.set_log_level(args)
            log.setLevel.assert_called_with(logging.INFO)

        with t.subTest('set given value'):
            args = argparse.Namespace(loglevel=logging.INFO)
            Commands.set_log_level(args)
            log.setLevel.assert_called_with(logging.INFO)
