from __future__ import annotations

from typing import Any, Dict, List

from flask import Flask, render_template, request
from ldap3.core.exceptions import LDAPExceptionError

from .config import AppConfig
from .ldap_client import LDAPClient


def configure_routes(app: Flask, ldap_client: LDAPClient, settings: AppConfig) -> None:
    available_fields = [
        {"key": key, "label": field.label}
        for key, field in settings.search_fields.items()
    ]
    default_fields = [field["key"] for field in available_fields]

    @app.route("/", methods=["GET"])
    def index() -> str:
        raw_match_type = request.args.get("match_type", "partial")
        match_type = "exact" if raw_match_type == "exact" else "partial"

        query = request.args.get("query", "").strip()
        selected_fields = request.args.getlist("fields") or default_fields
        selected_fields = [
            field_key for field_key in selected_fields if field_key in settings.search_fields
        ]
        if not selected_fields:
            selected_fields = default_fields[:]

        results: List[Dict[str, Any]] = []
        error: str | None = None

        if query:
            search_attributes = []
            for field_key in selected_fields:
                search_attributes.extend(settings.search_fields[field_key].attributes)

            try:
                raw_results = ldap_client.search(
                    query=query, match_type=match_type, search_attributes=search_attributes
                )
                results = [
                    _prepare_entry(entry, settings.result_fields)
                    for entry in raw_results
                ]
                results = [entry for entry in results if entry["fields"]]
            except ValueError as exc:
                error = str(exc)
            except LDAPExceptionError as exc:
                error = f"Не удалось выполнить запрос к LDAP: {exc}"

        return render_template(
            "index.html",
            query=query,
            match_type=match_type,
            available_fields=available_fields,
            selected_fields=selected_fields,
            results=results,
            error=error,
        )


def _prepare_entry(entry: Dict[str, Any], result_fields: List[tuple[str, str]]) -> Dict[str, Any]:
    def _first_value(key: str) -> str | None:
        value = entry.get(key)
        if isinstance(value, (list, tuple)):
            filtered = [str(item) for item in value if item]
            if not filtered:
                return None
            return ", ".join(filtered)
        if value in (None, "", []):
            return None
        return str(value)

    display_name = _first_value("displayName")
    if not display_name:
        parts = [_first_value("givenName"), _first_value("sn")]
        display_name = " ".join(part for part in parts if part)
        if not display_name:
            display_name = None

    fields = []
    if display_name:
        fields.append({"label": "ФИО", "value": display_name})

    for attribute, label in result_fields:
        if attribute == "displayName":
            continue
        value = _first_value(attribute)
        if value:
            fields.append({"label": label, "value": value})

    return {"fields": fields}
