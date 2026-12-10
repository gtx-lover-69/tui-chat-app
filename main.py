import httpx
import os
import subprocess
from textual import work
from textual.theme import Theme
from textual.app import App
from textual.screen import Screen
from textual.widgets import Label, Input, ListItem, ListView, Button
from textual.containers import Vertical, Horizontal, Center, CenterMiddle

# Themes
default_theme = Theme(
    name="midnight",
    primary="#9463FF",
    secondary="#46268a"
)

class UserItem(ListItem):
    def __init__(self, name: str):
        super().__init__(Label(name))
        self.username = name

class LoginScreen(Screen[str]):
    mode = "login"
    
    def compose(self):
        with CenterMiddle():
            with Vertical(id="login-box"):
                yield Label("Welcome to Tuey!", id="title")
                yield Input(placeholder="Username", id="username", max_length=32)
                yield Input(placeholder="Password", password=True, id="password")
                yield Input(placeholder="Confirm password", password=True, id="confirm")
                yield Label("", id="alert")
                with Horizontal():
                    yield Button("Log in", id="submit", variant="primary")
                    yield Button("Sign up", id="switch")

    def _on_mount(self, event):
        self.query_one("#confirm").display = False
        self.query_one("#username").focus()
        # self.check_server()

    def set_mode(self, mode: str):
        self.mode = mode
        signup = mode == 'signup'
        self.query_one("#confirm").display = signup
        self.query_one("#submit", Button).label = "Sign up" if signup else "Log in"
        self.query_one("#switch", Button).label = "Log in" if signup else "Sign up"
        self.show_alert("","")

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "switch":
            self.set_mode("login" if self.mode == "signup" else "signup")
        else:
            self.submit()

    def on_input_submitted(self, event: Input.Submitted):
        order = ['username','password','confirm'] if self.mode == "signup" else ['username', 'password']
        i = order.index(event.input.id)
        if i < len(order) - 1: 
            self.query_one(f"#{order[i + 1]}").focus()
        else:
            self.submit()

    def submit(self):
        user = self.query_one("#username", Input).value.strip()
        pw = self.query_one("#password", Input).value
        if not user or not pw:
            return self.show_alert("Enter a username and password.","error")
        if self.mode == "signup" and pw != self.query_one("#confirm", Input).value:
            return self.show_alert("Passwords don't match.","error")
        self.query_one("#submit", Button).disabled = True

        if (user == "example") and (pw == "example"):
            self.dismiss("fake-token")  
        else:
            self.show_alert("Wrong username or password.", "error")
            self.query_one("#submit", Button).disabled = False

        # self.authenticate(self.mode, user, pw) 

    def show_alert(self, msg: str, kind: str = "alert"):
        alert = self.query_one("#alert", Label)
        alert.styles.color = "#d64a4a" if kind == "error" else "#ecaf2b"
        alert.update(msg)

    @work(exclusive=True)
    async def check_server(self):
        self.show_alert("Connecting to server...")
        try:
            async with httpx.AsyncClient(base_url=SERVER, timeout=3) as c:
                r = await c.get("/health")
            if r.status_code == 200:
                self.show_alert("")
                return
        except httpx.HTTPError:
            pass
        self.show_alert("Can't reach the server.", "error")

class Tuey(App):
    CSS_PATH = "style.tcss"

    def compose(self):
        with Horizontal():
            with Vertical(id="sidebar"):
                yield ListView(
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
                    restrict = r"[a-zA-Z0-9]*",
                    id="input"
                )

    def on_mount(self):
        self.query_one("#sidebar").border_title = "Tuey"
        self.query_one("#main").border_title = "<user>"
        self.register_theme(default_theme)
        self.theme = "midnight"
        self.push_screen(LoginScreen(), self.on_login)
        
    def on_login(self, token: str | None):
        self.token = token

    def on_list_view_highlighted(self, event: ListView.Highlighted):
        if event.item is not None:
            self.query_one("#main").border_title = event.item.username

    def on_input_submitted(self, event: Input.Submitted):
        message = event.value
        self.query_one("#input").value = ""

    def update_user_list(self, name: str):
        self.query_one("#users", ListView).append(UserItem(name))

app = Tuey()
app.run()