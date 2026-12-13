import httpx
import colorsys, hashlib
import ipaddress
import re
import subprocess
from textual import work
from textual.theme import Theme
from textual.app import App
from textual.screen import ModalScreen, Screen
from textual.widgets import Label, Input, ListItem, ListView, Button, Static
from textual.containers import Vertical, Horizontal, Center, CenterMiddle, VerticalScroll
from datetime import datetime
from rich.markup import escape

# Themes
default_theme = Theme(
    name="midnight",
    primary="#9463FF",
    secondary="#46268a"
)

user_list = ["matteo", "coolboy31"]

def user_color(name: str) -> str:
    hue = hashlib.md5(name.encode()).digest()[0] / 255
    r, g, b = colorsys.hls_to_rgb(hue, 0.65, 0.7)
    return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"

def get_known_network_ips() -> list[str] | None:
    try:
        result = subprocess.run(
            ["arp", "-a"], capture_output=True, text=True, check=False, timeout=3
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None

    addresses: set[str] = set()
    for candidate in re.findall(r"\(([^)]+)\)", result.stdout):
        try:
            addresses.add(ipaddress.ip_address(candidate).compressed)
        except ValueError:
            continue
    return sorted(
        addresses,
        key=lambda address: (
            ipaddress.ip_address(address).version,
            int(ipaddress.ip_address(address)),
        ),
    )

class UserItem(ListItem):
    def __init__(self, name: str):
        super().__init__(Label(name))
        self.username = name

class MessageItem(Static):
    def __init__(self, username: str, message: str, ts: datetime, header: bool = True):
        lines = []
        if header:
            lines.append(
                f"[bold {user_color(username)}]{escape(username)}[/] "
                f"[dim]{ts:%Y-%m-%d %H:%M}[/dim]"
            )
        lines.append(escape(message))
        super().__init__("\n".join(lines), classes="" if header else "cont")
        self.username = username
        self.ts = ts

class NetworkResultsScreen(ModalScreen[None]):
    def __init__(self, addresses: list[str] | None):
        super().__init__()
        self.addresses = addresses

    def compose(self):
        with CenterMiddle():
            with Vertical(id="network-results-box"):
                yield Label("IP addresses in the local neighbor cache", id="network-results-title")
                if self.addresses is None:
                    yield Label("Could not read the local address cache.", id="network-results-empty")
                elif not self.addresses:
                    yield Label("No matching IP addresses found.", id="network-results-empty")
                else:
                    yield Static("\n".join(self.addresses), id="network-results")
                yield Button("Close", id="close-network-results", variant="primary")

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "close-network-results":
            self.dismiss()

class LoginScreen(Screen[tuple[str, str] | None]):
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

        # REMOVE!!! ↓

        if (user == "example") and (pw == "example"):
            self.dismiss(("fake-token", user))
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
    last_msg = None
    username = None
    recipient = None

    def compose(self):
        with Horizontal():
            with Vertical(id="sidebar"):
                yield ListView(id="users")
                with Center():
                    yield Label(id="user")
                    yield Label("made with <3 by matteo!")
            with Vertical(id="main"):
                with Horizontal(id='search_bar'):
                    yield Input(
                        placeholder="Type an IP",
                        max_length=24,
                        type="text",
                        restrict=r"[\x20-\x7E]*",
                        id="search_input"
                    )
                    yield Button("Search!", id="search_button")
                yield VerticalScroll(id="chat")
                with CenterMiddle(id="empty-state"):
                    yield Label("Select a user to start messaging", id="empty")
                yield Input(
                    placeholder="Type a message here...",
                    max_length=500,
                    type="text",
                    restrict=r"[\x20-\x7E]*",
                    id="input"
                )

    def send_message(self, username, message):
        chat = self.query_one("#chat", VerticalScroll)
        now = datetime.now()
        last = self.last_msg
        grouped = (last is not None and last.username == username and (now - last.ts).total_seconds() <300)
        item = MessageItem(username, message, now, header=not grouped)
        self.last_msg = item
        chat.mount(item)
        chat.call_after_refresh(chat.scroll_end, animate=False)

    def on_mount(self):
        self.query_one("#sidebar").border_title = "Tuey"
        self.query_one("#main").border_title = "<user>"
        self.register_theme(default_theme)
        self.theme = "midnight"
        self.push_screen(LoginScreen(), self.on_login)
        self.query_one("#chat").display = False
        self.query_one("#input", Input).disabled = True
        self.update_user_list()
        self.set_interval(1, self.update_user_list)

    def on_button_pressed(self, event: Button.Pressed):
        if event.button.id == "search_button":
            self.search_network_ips()

    def search_network_ips(self):
        query = self.query_one("#search_input", Input).value.strip()
        addresses = get_known_network_ips()
        if addresses is not None and query:
            addresses = [address for address in addresses if query in address]
        self.push_screen(NetworkResultsScreen(addresses))
        
    def on_login(self, result: tuple[str, str] | None):
        if result is None:
            return
        token, username = result
        self.username = username
        self.query_one("#user", Label).update(username)
        self.token = token

    def on_list_view_highlighted(self, event: ListView.Highlighted):
        if event.list_view.id != "users" or event.item is None:
            return
        self.recipient = event.item.username
        self.query_one("#main").border_title = self.recipient
        self.last_msg = None
        self.query_one("#empty-state").display = False
        self.query_one("#chat").display = True
        self.query_one("#input", Input).disabled = False

    def on_input_submitted(self, event: Input.Submitted):
        if event.input.id == "search_input":
            self.search_network_ips()
            return
        if event.input.id != "input" or self.recipient is None:
            return
        message = event.value.strip()
        if not message:
            return
        self.query_one("#input", Input).value = ""
        self.send_message(self.username, message)
        
    def update_user_list(self):
        users = self.query_one("#users", ListView)
        if [item.username for item in users.children] == list(user_list):
            return
        users.clear()
        for name in user_list:
            users.append(UserItem(name))

app = Tuey()
app.run()