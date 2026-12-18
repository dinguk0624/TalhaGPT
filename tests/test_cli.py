from talhagpt.cli import TalhaGPTCLI
from talhagpt.services.permissions import PermissionManager


class Registry:
    def list_tools(self):
        return ["read_file"]


class Agent:
    memory = None


def test_cli_handles_help_and_exit(monkeypatch, capsys, tmp_path):
    answers = iter(["/help", "q"])
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    cli = TalhaGPTCLI(
        registry=Registry(),
        permissions=PermissionManager(file_path=str(tmp_path / "permissions.json")),
        agent=Agent(),
        memory=None,
        sessions=None,
    )

    cli.run()

    output = capsys.readouterr().out
    assert "Komutlar:" in output
    assert "Shutting down TalhaGPT" in output
