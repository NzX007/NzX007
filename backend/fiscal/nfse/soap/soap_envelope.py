from __future__ import annotations


def build_soap_envelope(payload_xml: str) -> str:
    return f"""<?xml version=\"1.0\" encoding=\"utf-8\"?>
<soap:Envelope xmlns:soap=\"http://schemas.xmlsoap.org/soap/envelope/\">
  <soap:Body>
    {payload_xml}
  </soap:Body>
</soap:Envelope>"""
