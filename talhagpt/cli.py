"""Interactive terminal interface and application composition root."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .config import (
    AI_PROVIDER,
    ENABLE_VOICE,
    MODEL_NAME,
    OLLAMA_HOST,
    REQUIRE_TOOL_CONFIRM,
    VERSION,
    VISION_MODEL,
)
from .core.agent import Agent
from .infrastructure.logging import configure_logging, get_logger
from .services.conversation_memory import ConversationMemory
from .services.permissions import PermissionManager
from .services.sessions import SessionStore
from .tools.voice import speak

if TYPE_CHECKING:
    from .core.tool_registry import ToolRegistry

logger = get_logger(__name__)

HELP_TEXT = """
Komutlar:
  /help              — bu yardım
  /clear             — bu oturumun sohbet hafızasını temizle
  /status            — model / host / oturum bilgisi
  /tools             — kayıtlı tool listesi
  /permissions       — tool izinleri (allow / ask / deny)
  /allow <tool>      — aracı her zaman çalıştır
  /ask <tool>        — çalıştırmadan önce sor
  /deny <tool>       — aracı engelle
  /sessions          — sohbet oturumlarını listele
  /new [başlık]      — yeni sohbet oturumu
  /switch <id>       — oturum değiştir
  q / exit           — çıkış
""".strip()


class TalhaGPTCLI:
    """Own the state and command handling for one interactive session."""

    def __init__(
        self,
        registry: ToolRegistry,
        permissions: PermissionManager,
        agent: Agent,
        memory: ConversationMemory | None,
        sessions: SessionStore | None,
    ) -> None:
        self.registry = registry
        self.permissions = permissions
        self.agent = agent
        self.memory = memory
        self.sessions = sessions

    def run(self) -> None:
        self._show_welcome()

        while True:
            try:
                user_input = input("\nYou: ").strip()
            except (KeyboardInterrupt, EOFError):
                print("\n\nShutting down TalhaGPT...")
                logger.info("TalhaGPT shutdown initiated by user")
                return

            if not user_input:
                continue
            if user_input.casefold() in {"q", "exit", "quit"}:
                print("Shutting down TalhaGPT...")
                logger.info("TalhaGPT shutdown initiated")
                return
            if self._handle_command(user_input):
                continue
            self._handle_message(user_input)

    def _show_welcome(self) -> None:
        logger.info(
            "Starting TalhaGPT %s with provider %s and model %s",
            VERSION,
            AI_PROVIDER,
            MODEL_NAME,
        )
        print(f"\n🤖 TalhaGPT v{VERSION}")
        print(f"   Provider: {AI_PROVIDER}")
        print(f"   Model: {MODEL_NAME}")
        print(f"   Vision: {VISION_MODEL}")
        if self.sessions is not None:
            print(
                f"   Oturum: {self.sessions.current_id()} "
                f"({self.sessions.current_title()})"
            )
        print("   Hazır. /help yazabilirsin. Çıkmak için q.")
        print("=" * 40)
        logger.info("TalhaGPT startup complete")

        if ENABLE_VOICE:
            try:
                error = speak("TalhaGPT is ready.")
                if error:
                    print(error)
            except Exception:
                logger.exception("Startup voice message failed")
                print("[Voice Error]: Startup voice message failed.")

    def _handle_command(self, user_input: str) -> bool:
        command = user_input.casefold()

        if command in {"/help", "help", "?"}:
            print(HELP_TEXT)
        elif command in {"/clear", "/reset"}:
            self._clear_memory()
        elif command == "/status":
            self._show_status()
        elif command == "/tools":
            self._show_tools()
        elif command == "/permissions":
            self._show_permissions()
        elif command.startswith("/allow "):
            self._set_policy(user_input[7:], "allow")
        elif command.startswith("/ask "):
            self._set_policy(user_input[5:], "ask")
        elif command.startswith("/deny "):
            self._set_policy(user_input[6:], "deny")
        elif command == "/sessions":
            self._show_sessions()
        elif command == "/new" or command.startswith("/new "):
            self._create_session(user_input[4:].strip())
        elif command.startswith("/switch "):
            self._switch_session(user_input[8:].strip())
        else:
            return False

        return True

    def _clear_memory(self) -> None:
        if self.memory is None:
            print("Hafıza yok.")
            return
        try:
            self.memory.clear()
            print("🧹 Bu oturumun hafızası temizlendi.")
        except Exception:
            logger.exception("Failed to clear conversation memory")
            print("[Memory Error]: Hafıza temizlenemedi.")

    def _show_status(self) -> None:
        print(f"TalhaGPT v{VERSION}")
        print(f"Provider: {AI_PROVIDER}")
        print(f"Model: {MODEL_NAME}")
        print(f"Vision: {VISION_MODEL}")
        if AI_PROVIDER == "ollama":
            print(f"Host:  {OLLAMA_HOST}")
        print(f"Tool confirm: {REQUIRE_TOOL_CONFIRM}")
        if self.sessions is not None:
            print(
                f"Oturum: {self.sessions.current_id()} "
                f"({self.sessions.current_title()})"
            )
        if self.memory is not None:
            try:
                print(f"Memory messages: {self.memory.count()}")
            except Exception:
                logger.exception("Failed to count conversation messages")
                print("Memory messages: unavailable")

    def _show_tools(self) -> None:
        print("Tools:")
        for name in sorted(self.registry.list_tools()):
            print(f"  • {name}")

    def _show_permissions(self) -> None:
        print("Tool izinleri:")
        for name, policy in self.permissions.list_policies(
            self.registry.list_tools()
        ).items():
            print(f"  {name}: {policy}")

    def _set_policy(self, tool_name: str, policy: str) -> None:
        name = tool_name.strip()
        if name not in self.registry.list_tools():
            print(f"Bilinmeyen tool: {name}")
            print("Kayıtlı: " + ", ".join(sorted(self.registry.list_tools())))
            return
        print(self.permissions.set_policy(name, policy))

    def _show_sessions(self) -> None:
        if self.sessions is None:
            print("Oturum yöneticisi yok.")
            return

        current = self.sessions.current_id()
        print("Oturumlar:")
        for item in self.sessions.list_sessions():
            mark = "*" if item.get("id") == current else " "
            print(
                f" {mark} {item.get('id')}  —  {item.get('title')}  "
                f"({item.get('updated_at', '')})"
            )

    def _create_session(self, title: str) -> None:
        if self.sessions is None:
            print("Oturum yöneticisi yok.")
            return
        try:
            session_id = self.sessions.create(title or None)
            self._activate_current_session()
            print(
                f"🆕 Yeni oturum: {session_id} "
                f"({self.sessions.current_title()})"
            )
        except Exception:
            logger.exception("Failed to create a conversation session")
            print("[Session Error]: Yeni oturum oluşturulamadı.")

    def _switch_session(self, target: str) -> None:
        if self.sessions is None:
            print("Oturum yöneticisi yok.")
            return
        try:
            session_id = self.sessions.switch(target)
        except Exception:
            logger.exception("Failed to switch conversation session")
            print("[Session Error]: Oturum değiştirilemedi.")
            return
        if not session_id:
            print(f"Oturum bulunamadı: {target}")
            return

        self._activate_current_session()
        print(f"↔️  Oturum: {session_id} ({self.sessions.current_title()})")

    def _activate_current_session(self) -> None:
        self.memory = self.sessions.memory
        self.agent.memory = self.memory

    def _handle_message(self, user_input: str) -> None:
        logger.debug("User input: %s", user_input)
        print("\n🤖 TalhaGPT: ", end="", flush=True)

        try:
            result = self.agent.run(
                [{"role": "user", "content": user_input}],
                on_token=lambda token: print(token, end="", flush=True),
            )
        except Exception:
            logger.exception("Agent request failed")
            print("\n[Agent Error]: İstek işlenemedi.")
            return

        if self.sessions is not None:
            try:
                self.sessions.touch()
            except Exception:
                logger.exception("Failed to update session activity")

        print()
        logger.debug("Agent response: %s", result)

        if ENABLE_VOICE:
            try:
                error = speak(result)
                if error:
                    print(error)
            except Exception:
                logger.exception("Voice output failed")
                print("[Voice Error]: Yanıt seslendirilemedi.")

    def _confirm_tool(self, tool_name: str, arguments: dict) -> bool:
        print(f"\n⚠️  Tool izni: {tool_name}({arguments})")
        try:
            answer = input("   [e=evet / h=hayır / a=her zaman]: ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print()
            return False

        if answer in {"a", "always", "her zaman", "herzaman"}:
            print(self.permissions.set_policy(tool_name, "allow"))
            return True
        return answer in {"e", "evet", "y", "yes"}


def create_application() -> TalhaGPTCLI | None:
    """Build application services and wire the CLI dependencies."""
    permissions = PermissionManager()
    sessions = None
    try:
        sessions = SessionStore()
        memory = sessions.memory
        logger.info("Session %s initialized", sessions.current_id())
    except Exception:
        logger.exception("Session storage initialization failed")
        try:
            memory = ConversationMemory(max_history=12)
        except Exception:
            logger.exception("Conversation memory initialization failed")
            memory = None

    try:
        from .tools.registry import create_tool_registry

        registry = create_tool_registry()
        agent = Agent(
            model_name=MODEL_NAME,
            tool_registry=registry,
            max_steps=4,
            memory=memory,
            on_confirm=None,
            require_confirm=REQUIRE_TOOL_CONFIRM,
            permissions=permissions,
        )
    except ValueError as error:
        logger.exception("Application configuration is invalid")
        print(f"[Configuration Error]: {error}")
        return None
    except Exception:
        logger.exception("Application services could not be initialized")
        return None

    cli = TalhaGPTCLI(registry, permissions, agent, memory, sessions)
    if REQUIRE_TOOL_CONFIRM:
        agent.on_confirm = cli._confirm_tool
    return cli


def main() -> None:
    try:
        configure_logging()
        application = create_application()
        if application is not None:
            application.run()
        else:
            print("[Startup Error]: TalhaGPT başlatılamadı. Ayrıntılar logs/ dizininde.")
    except KeyboardInterrupt:
        print("\nShutting down TalhaGPT...")
        logger.info("TalhaGPT shutdown interrupted")
    except Exception:
        logger.exception("Unhandled application error")
        print("[Critical Error]: TalhaGPT beklenmeyen bir hatayla durdu.")
        raise
