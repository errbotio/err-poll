import importlib.metadata
from pathlib import Path

import pytest
from errbot.utils import entry_point_plugins, find_roots

from poll.poll import BAR_WIDTH, PollEntry, drawbar

pytest_plugins = ["errbot.backends.test"]


class TestPackaging:
    def test_entry_point_registered(self):
        eps = importlib.metadata.entry_points(group="errbot.plugins")
        names = [ep.name for ep in eps]
        assert "poll" in names

        ep = next(ep for ep in eps if ep.name == "poll")
        plugin_cls = ep.load()
        assert plugin_cls.__name__ == "Poll"

    def test_entry_point_discovers_plug_file(self):
        paths = entry_point_plugins("errbot.plugins")
        plug_files = [Path(p) / "poll.plug" for p in paths if (Path(p) / "poll.plug").exists()]
        assert plug_files, "Expected poll.plug to be discoverable via errbot.plugins entry point"

    def test_repo_root_discovers_plug_file(self):
        repo_root = Path(__file__).resolve().parent.parent
        roots = find_roots(str(repo_root))
        expected = str(repo_root / "src" / "poll")
        assert expected in roots


class TestHelpers:
    @pytest.mark.parametrize(
        ("value", "max_", "expected"),
        [
            (0, 0, "[" + "▒" * BAR_WIDTH + "]"),
            (0, 5, "[" + "▒" * BAR_WIDTH + "]"),
            (5, 5, "[" + "█" * BAR_WIDTH + "]"),
            (1, 3, "[" + "█" * 5 + "▒" * 10 + "]"),
        ],
    )
    def test_drawbar(self, value, max_, expected):
        assert drawbar(value, max_) == expected

    def test_poll_entry_str_sorted_options(self):
        entry = PollEntry()
        entry.options["Sushi"] = 2
        entry.options["Pizza"] = 1
        rendered = str(entry)
        lines = rendered.splitlines()
        assert len(lines) == 2
        assert lines[0] == f"{drawbar(1, 3)} 1. Pizza (1 votes)"
        assert lines[1] == f"{drawbar(2, 3)} 2. Sushi (2 votes)"


class TestPollCommands:
    def test_plugin_loads_and_shows_in_status(self, testbot):
        testbot.push_message("!status plugins")
        assert "Poll" in testbot.pop_message()

    def test_commands_when_no_polls_exist(self, testbot):
        testbot.push_message("!poll list")
        assert testbot.pop_message() == "No polls found. Use !poll new to add one."

        testbot.push_message("!poll")
        assert testbot.pop_message() == "No active poll. Use !poll start to start a poll."

        testbot.push_message("!poll option Pizza")
        assert testbot.pop_message() == "No active poll. Use !poll start to start a poll."

        testbot.push_message("!vote 1")
        assert testbot.pop_message() == "No active poll. Use !poll start to start a poll."

        testbot.push_message("!poll end")
        assert testbot.pop_message() == "There is no active Poll."

    def test_poll_new_and_list(self, testbot):
        testbot.push_message("!poll new")
        assert testbot.pop_message() == "usage: !poll new <poll_title>"

        testbot.push_message("!poll new Lunch")
        assert testbot.pop_message() == "Poll created. Use !poll option to add options."

        testbot.push_message("!poll new Lunch")
        assert testbot.pop_message() == "A poll with that title already exists."

        testbot.push_message("!poll new Dinner")
        assert testbot.pop_message() == "Poll created. Use !poll option to add options."

        testbot.push_message("!poll list")
        listing = testbot.pop_message()
        assert listing == "All Polls:\nLunch *\nDinner"

    def test_poll_option_and_show(self, testbot):
        testbot.push_message("!poll new Lunch")
        testbot.pop_message()

        testbot.push_message("!poll option")
        assert testbot.pop_message() == "usage: !poll option <poll_option>"

        testbot.push_message("!poll option Sushi")
        response = testbot.pop_message()
        assert "Lunch:" in response
        assert "1. Sushi (0 votes)" in response

        testbot.push_message("!poll option Sushi")
        assert testbot.pop_message() == "Option already exists. Use !poll to see all options."

        testbot.push_message("!poll option Pizza")
        response = testbot.pop_message()
        assert "1. Pizza (0 votes)" in response
        assert "2. Sushi (0 votes)" in response

        testbot.push_message("!poll")
        shown = testbot.pop_message()
        assert shown == response

    def test_vote_validation_and_duplicate_voter(self, testbot):
        testbot.push_message("!poll new Lunch")
        testbot.pop_message()

        testbot.push_message("!vote")
        assert testbot.pop_message() == "usage: !vote <option_number>"

        testbot.push_message("!vote pizza")
        assert testbot.pop_message() == "Please vote using the numerical index of the option."

        testbot.push_message("!vote 1")
        assert testbot.pop_message() == "This poll has no options. Use !poll option to add options."

        testbot.push_message("!poll option Pizza")
        testbot.pop_message()
        testbot.push_message("!poll option Sushi")
        testbot.pop_message()

        testbot.push_message("!vote 0")
        assert testbot.pop_message() == "Please choose a number between 1 and 2 (inclusive)."

        testbot.push_message("!vote 3")
        assert testbot.pop_message() == "Please choose a number between 1 and 2 (inclusive)."

        testbot.push_message("!vote 2")
        voted = testbot.pop_message()
        assert "1. Pizza (0 votes)" in voted
        assert "2. Sushi (1 votes)" in voted
        assert drawbar(1, 1) in voted

        testbot.push_message("!vote 1")
        assert testbot.pop_message() == "You have already voted."

    def test_poll_end_and_restart(self, testbot):
        testbot.push_message("!poll new Lunch")
        testbot.pop_message()
        testbot.push_message("!poll option Pizza")
        testbot.pop_message()
        testbot.push_message("!vote 1")
        testbot.pop_message()

        testbot.push_message("!poll start Lunch")
        assert testbot.pop_message() == '"Lunch" is currently running, use !poll end to finish it.'

        testbot.push_message("!poll end")
        ended = testbot.pop_message()
        assert "Poll finished, final results:" in ended
        assert "1. Pizza (1 votes)" in ended

        testbot.push_message("!poll start")
        assert testbot.pop_message() == "usage: !poll start <poll_title>"

        testbot.push_message("!poll start Unknown")
        assert testbot.pop_message() == "Poll not found. Use !poll list to see all polls."

        testbot.push_message("!poll start Lunch")
        restarted = testbot.pop_message()
        assert "Lunch:" in restarted
        assert "1. Pizza (0 votes)" in restarted

        # Previous voter should be able to vote again after restart
        testbot.push_message("!vote 1")
        assert "1. Pizza (1 votes)" in testbot.pop_message()

    def test_poll_remove(self, testbot):
        testbot.push_message("!poll remove")
        assert testbot.pop_message() == "usage: !poll remove <poll_title>"

        testbot.push_message("!poll remove Missing")
        assert testbot.pop_message() == "That poll does not exist. Use !poll list to see all polls."

        testbot.push_message("!poll new Lunch")
        testbot.pop_message()
        testbot.push_message("!poll new Dinner")
        testbot.pop_message()

        testbot.push_message("!poll remove Dinner")
        assert testbot.pop_message() == "Poll removed."

        # Removing the currently active poll clears current_poll cleanly
        testbot.push_message("!poll remove Lunch")
        assert testbot.pop_message() == "Poll removed."

        testbot.push_message("!poll")
        assert testbot.pop_message() == "No active poll. Use !poll start to start a poll."

        testbot.push_message("!poll list")
        assert testbot.pop_message() == "No polls found. Use !poll new to add one."
