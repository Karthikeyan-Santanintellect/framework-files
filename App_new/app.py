import os
import time
import logging
from pathlib import Path
from neo4j import GraphDatabase

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def _load_dotenv():
    """Load environment variables from a .env file without requiring python-dotenv.

    Looks for a .env next to this file (App/.env) first, then in the project
    root (framework-files/.env). Existing os.environ values are NOT overridden.
    """
    here = Path(__file__).resolve().parent
    candidates = [here / ".env", here.parent / ".env"]

    # Prefer python-dotenv if it happens to be installed (handles quoting/escapes).
    try:
        from dotenv import load_dotenv as _ld
        for path in candidates:
            if path.exists():
                _ld(path)
        return
    except Exception:
        pass

    for path in candidates:
        if not path.exists():
            continue
        for raw in path.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key = key.strip()
            value = value.strip().strip('"').strip("'")
            if key and key not in os.environ:
                os.environ[key] = value


_load_dotenv()


def _enable_fast_tcp_keepalive():
    """Make the driver's TCP keepalive probe after 30s of silence, not the OS default.

    The driver sets SO_KEEPALIVE, but macOS waits 2 hours before the first probe.
    A long LOAD CSV / MERGE keeps the socket silent for minutes, a home router or
    NAT drops the idle mapping, the server's reply never arrives, and the loader
    hangs forever on the read. Probing every 15s keeps the mapping alive.
    """
    import socket

    if getattr(socket.socket, "_fast_keepalive", False):
        return
    orig_connect = socket.socket.connect

    def connect(self, address):
        if self.family in (socket.AF_INET, socket.AF_INET6) and self.type == socket.SOCK_STREAM:
            for opt, val in (("TCP_KEEPALIVE", 30), ("TCP_KEEPIDLE", 30),
                             ("TCP_KEEPINTVL", 15), ("TCP_KEEPCNT", 8)):
                if hasattr(socket, opt):
                    try:
                        self.setsockopt(socket.IPPROTO_TCP, getattr(socket, opt), val)
                    except OSError:
                        pass
            try:
                self.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
            except OSError:
                pass
        return orig_connect(self, address)

    socket.socket.connect = connect
    socket.socket._fast_keepalive = True


_enable_fast_tcp_keepalive()

# Connection details are read from the environment (.env). The literals below are
# only fallbacks so existing runs keep working if the .env is missing a value.
URL = os.getenv("NEO4J_URI") or "neo4j+ssc://20ec6dbd.databases.neo4j.io"
USER = os.getenv("NEO4J_USERNAME") or "neo4j"
PASSWORD = os.getenv("NEO4J_PASSWORD") or "N3uwyddew5teuQ8ybSQSYOfNamD0LItwavzsJ2gmg34"
DATABASE = os.getenv("NEO4J_DATABASE") or None  # None -> server default (usually "neo4j")


class Neo4jConnect:
    def __init__(self):
        self.database = DATABASE
        self.driver = GraphDatabase.driver(
            URL,
            auth=(USER, PASSWORD),
            notifications_disabled_categories=['UNRECOGNIZED'],
            # Aura silently drops idle connections; without these a loader can
            # reuse a dead pooled socket and hang forever on the read.
            liveness_check_timeout=30,
            max_connection_lifetime=1800,
            connection_timeout=30,
        )

    def _session(self):
        if self.database:
            return self.driver.session(database=self.database)
        return self.driver.session()

    def close(self):
        self.driver.close()

    def check_health(self):
        with self._session() as session:
            try:
                session.run("RETURN 1")
                return True
            except Exception as e:
                return str(e)

    def query(self, query, parameters=None, others=None):
        try:
            with self._session() as session:
                if others:
                    result = session.run(query, **others)
                else:
                    result = session.run(query)
                return [record.data() for record in result]
        except Exception as e:
            print(f"Error executing query: {e}")
            return str(e)
