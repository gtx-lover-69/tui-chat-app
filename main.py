from textual.app import App
from textual.screen import Screen
from textual.widgets import Label, Input, ListItem, ListView
from textual.containers import Vertical, Horizontal, Center, CenterMiddle

class UserItem(ListItem):
    def __init__(self, name: str):
        super().__init__(Label(name))
        self.username = name

class Tuey(App):
    CSS_PATH = "style.tcss"

    def compose(self):
        with Horizontal():
            with Vertical(id="sidebar"):
                yield ListView(
                    UserItem("User1"),
                    UserItem("User2"),
                    id="users"
                )
                with Center():
                    yield Label("made with <3 by matteo!")
            with Vertical(id="main"):
                with Vertical(id="chat"):
                    pass
                yield Input(
                    placeholder="Type a message here...",
                    max_length = 200,
                    type = "text",
                    restrict = r"[a-zA-Z0-9]*"
                )

    def on_mount(self):
        self.query_one("#sidebar").border_title = "Tuey"
        self.query_one("#main").border_title = "<user>"

    def on_list_view_highlighted(self, event: ListView.Highlighted):
        if event.item is not None:
            self.query_one("#main").border_title = event.item.username

    def on_input_submitted(self, event: Input.Submitted):
        pass

    def add_user(self, name: str):
        self.query_one("#users", ListView).append(UserItem(name))

app = Tuey()
app.run()