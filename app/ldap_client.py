from __future__ import annotations

from typing import Any, Dict, List

from ldap3 import ALL, SUBTREE, Connection, Server
from ldap3.core.exceptions import LDAPExceptionError
from ldap3.utils.conv import escape_filter_chars

from .config import AppConfig


class LDAPClient:
    """Клиент для обращения к каталогу LDAP."""

    def __init__(self, config: AppConfig) -> None:
        self.config = config

    def search(
        self, query: str, match_type: str, search_attributes: List[str]
    ) -> List[Dict[str, Any]]:
        if not query:
            return []

        if not self.config.ldap_base_dn:
            raise ValueError(
                "Базовый DN для поиска не задан. Укажите переменную окружения LDAP_BASE_DN."
            )

        attributes = [attribute for attribute in search_attributes if attribute]
        if not attributes:
            return []

        escaped_query = escape_filter_chars(query)
        pattern = escaped_query if match_type == "exact" else f"*{escaped_query}*"
        search_filter = self._build_search_filter(attributes, pattern)

        server = Server(
            self.config.ldap_server,
            port=self.config.ldap_port,
            use_ssl=self.config.ldap_use_ssl,
            get_info=ALL,
        )

        fetch_attributes = sorted(
            {attribute for attribute, _ in self.config.result_fields} | {"givenName", "sn"}
        )

        try:
            with Connection(
                server,
                user=self.config.ldap_bind_dn or None,
                password=self.config.ldap_bind_password or None,
                auto_bind=True,
            ) as connection:
                connection.search(
                    search_base=self.config.ldap_base_dn,
                    search_filter=search_filter,
                    search_scope=SUBTREE,
                    attributes=fetch_attributes,
                )
                return [entry.entry_attributes_as_dict for entry in connection.entries]
        except LDAPExceptionError as exc:  # pragma: no cover - библиотека сообщает детали ошибки
            raise exc

    def _build_search_filter(self, attributes: List[str], pattern: str) -> str:
        unique_attributes = sorted(set(attributes))
        attribute_filters = "".join(f"({attribute}={pattern})" for attribute in unique_attributes)
        attributes_filter = f"(|{attribute_filters})"

        base_filter = self.config.ldap_object_filter or "(objectClass=person)"
        if not base_filter.startswith("("):
            base_filter = f"({base_filter})"

        return f"(&{base_filter}{attributes_filter})"
