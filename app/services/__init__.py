"""Service package exports.

Keep package imports lightweight: importing a focused service such as
`app.services.document_store` must not initialize unrelated LLM/search clients.
Services are loaded lazily when their public names are requested.
"""

from importlib import import_module

__all__ = ["llm_service", "search_service", "research_service"]

_SERVICE_MODULES = {
    "llm_service": "app.services.llm",
    "search_service": "app.services.search",
    "research_service": "app.services.research",
}


def __getattr__(name):
    module_name = _SERVICE_MODULES.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    module = import_module(module_name)
    value = getattr(module, name)
    globals()[name] = value
    return value
