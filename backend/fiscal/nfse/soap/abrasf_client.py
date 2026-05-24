from __future__ import annotations

from typing import Any

from zeep import Client
from zeep.exceptions import Fault


class AbrasfSoapClient:
    def __init__(self, wsdl_url: str):
        self.wsdl_url = wsdl_url
        self.client = Client(wsdl=wsdl_url)

    def has_operation(self, operation_name: str) -> bool:
        for service in self.client.wsdl.services.values():
            for port in service.ports.values():
                if operation_name in port.binding._operations:  # noqa: SLF001
                    return True
        return False

    def call(self, operation_name: str, *args: Any, **kwargs: Any) -> Any:
        operation = getattr(self.client.service, operation_name)
        return operation(*args, **kwargs)

    def safe_call(self, operation_name: str, *args: Any, **kwargs: Any) -> dict[str, Any]:
        try:
            response = self.call(operation_name, *args, **kwargs)
            return {
                "ok": True,
                "status": "PASS",
                "response": str(response),
            }
        except Fault as fault:
            return {
                "ok": False,
                "status": "FAIL",
                "response": str(fault),
            }
        except Exception as exc:
            return {
                "ok": False,
                "status": "FAIL",
                "response": str(exc),
            }
