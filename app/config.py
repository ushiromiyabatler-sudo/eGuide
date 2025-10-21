import os
from dataclasses import dataclass, field
from typing import Dict, List, Tuple


def _str_to_bool(value: str) -> bool:
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class SearchField:
    label: str
    attributes: List[str]


@dataclass(frozen=True)
class AppConfig:
    ldap_server: str
    ldap_port: int
    ldap_use_ssl: bool
    ldap_bind_dn: str
    ldap_bind_password: str
    ldap_base_dn: str
    ldap_object_filter: str
    search_fields: Dict[str, SearchField] = field(default_factory=dict)
    result_fields: List[Tuple[str, str]] = field(default_factory=list)


def get_settings() -> AppConfig:
    search_fields = {
        "surname": SearchField(label="Фамилия", attributes=["sn", "displayName"]),
        "name": SearchField(label="Имя", attributes=["givenName", "displayName"]),
        "phone": SearchField(
            label="Телефон", attributes=["telephoneNumber", "mobile", "ipPhone"]
        ),
    }

    result_fields = [
        ("displayName", "ФИО"),
        ("mail", "Email"),
        ("ipPhone", "Телефон внутренний"),
        ("telephoneNumber", "Телефон внешний"),
        ("mobile", "Телефон мобильный"),
    ]

    return AppConfig(
        ldap_server=os.getenv("LDAP_SERVER", "ldap://localhost"),
        ldap_port=int(os.getenv("LDAP_PORT", "389")),
        ldap_use_ssl=_str_to_bool(os.getenv("LDAP_USE_SSL", "false")),
        ldap_bind_dn=os.getenv("LDAP_BIND_DN", ""),
        ldap_bind_password=os.getenv("LDAP_BIND_PASSWORD", ""),
        ldap_base_dn=os.getenv("LDAP_BASE_DN", ""),
        ldap_object_filter=os.getenv("LDAP_OBJECT_FILTER", "(objectClass=person)"),
        search_fields=search_fields,
        result_fields=result_fields,
    )
