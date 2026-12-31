from errbot import BotPlugin, botcmd
from errbot.backends.base import Identifier

BAR_WIDTH = 15


def drawbar(value: int, max_: int) -> str:
    if max_:
        value_in_chr = int(round(value * BAR_WIDTH / max_))
    else:
        value_in_chr = 0
    return f"[{'█' * value_in_chr}{'▒' * (BAR_WIDTH - value_in_chr)}]"


def _voter_id(identifier: Identifier) -> str:
    """Return a pickle- and JSON-safe string identifier for a voter."""
    return str(getattr(identifier, "aclattr", None) or identifier.person)


class PollEntry:
    """Data object representing a poll that can be pickled."""

    def __init__(self) -> None:
        self._options: dict[str, int] = {}
        self._has_voted: list[str | Identifier] = []

    @property
    def options(self) -> dict[str, int]:
        return self._options

    @property
    def has_voted(self) -> list[str | Identifier]:
        return self._has_voted

    def __str__(self) -> str:
        total_votes = sum(self._options.values())

        lines = []
        for index, option in enumerate(sorted(self._options.keys()), start=1):
            votes = self._options[option]
            lines.append(f"{drawbar(votes, total_votes)} {index}. {option} ({votes} votes)")

        return "\n".join(lines)


class Poll(BotPlugin):
    def activate(self) -> None:
        super().activate()

        if "current_poll" not in self:
            self["current_poll"] = None
        if "polls" not in self:
            self["polls"] = {}

    @botcmd
    def poll_new(self, _, title: str) -> str:
        """Create a new poll.
        usage: !poll new <poll_title>
        """
        if not title:
            return "usage: !poll new <poll_title>"

        if title in self["polls"]:
            return "A poll with that title already exists."

        with self.mutable("polls") as polls:
            polls[title] = PollEntry()

        if not self["current_poll"]:
            self["current_poll"] = title

        return "Poll created. Use !poll option to add options."

    @botcmd
    def poll_remove(self, _, title: str) -> str:
        """Remove a poll."""
        if not title:
            return "usage: !poll remove <poll_title>"

        with self.mutable("polls") as polls:
            try:
                del polls[title]
            except KeyError:
                return "That poll does not exist. Use !poll list to see all polls."

        if self["current_poll"] == title:
            self["current_poll"] = None

        return "Poll removed."

    @botcmd
    def poll_list(self, _, args: str) -> str:
        """List all polls."""
        if self["polls"]:
            current_poll = self["current_poll"]
            entries = [f"{title} *" if title == current_poll else title for title in self["polls"]]
            return "All Polls:\n" + "\n".join(entries)
        return "No polls found. Use !poll new to add one."

    @botcmd
    def poll_start(self, _, title: str) -> str:
        """Start a saved poll."""
        if self["current_poll"]:
            return f'"{self["current_poll"]}" is currently running, use !poll end to finish it.'

        if not title:
            return "usage: !poll start <poll_title>"

        if title not in self["polls"]:
            return "Poll not found. Use !poll list to see all polls."

        self.reset_poll(title)
        self["current_poll"] = title

        return f"{title}:\n{self['polls'][title]}"

    @botcmd
    def poll_end(self, _, args: str) -> str:
        """Stop the currently running poll."""
        current_poll = self["current_poll"]
        if not current_poll:
            return "There is no active Poll."

        result = f"Poll finished, final results:\n{self['polls'][current_poll]}"

        self.reset_poll(current_poll)
        self["current_poll"] = None
        return result

    @botcmd
    def poll_option(self, _, option: str) -> str:
        """Add an option to the currently running poll."""
        current_poll = self["current_poll"]
        if not current_poll:
            return "No active poll. Use !poll start to start a poll."

        if not option:
            return "usage: !poll option <poll_option>"

        with self.mutable("polls") as polls:
            poll = polls[current_poll]

            if option in poll.options:
                return "Option already exists. Use !poll to see all options."

            poll.options[option] = 0

            return f"{current_poll}:\n{poll}"

    @botcmd
    def poll(self, _, args: str) -> str:
        """Show the currently running poll."""
        current_poll = self["current_poll"]

        if not current_poll:
            return "No active poll. Use !poll start to start a poll."

        return f"{current_poll}:\n{self['polls'][current_poll]}"

    @botcmd
    def vote(self, msg, index: str) -> str:
        """Vote for the currently running poll."""
        current_poll = self["current_poll"]
        if not current_poll:
            return "No active poll. Use !poll start to start a poll."

        if not index:
            return "usage: !vote <option_number>"

        if not index.isdigit():
            return "Please vote using the numerical index of the option."

        with self.mutable("polls") as polls:
            poll = polls[current_poll]
            if not poll.options:
                return "This poll has no options. Use !poll option to add options."

            choice = int(index)
            if choice > len(poll.options) or choice < 1:
                return f"Please choose a number between 1 and {len(poll.options)} (inclusive)."

            option = sorted(poll.options.keys())[choice - 1]

            voter = _voter_id(msg.frm)
            if voter in poll.has_voted or msg.frm in poll.has_voted:
                return "You have already voted."

            poll.has_voted.append(voter)
            poll.options[option] += 1

            return f"{current_poll}:\n{poll}"

    def reset_poll(self, title: str) -> None:
        with self.mutable("polls") as polls:
            poll = polls[title]
            for option in poll.options:
                poll.options[option] = 0
            poll.has_voted.clear()
