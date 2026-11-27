import requests
import xml.etree.ElementTree as ET

from config import ITEMS_URL, ORDERS_SOAP_URL

SOAP_XML_PAYLOAD = """<soapenv:Envelope
xmlns:soapenv="http://schemas.xmlsoap.org/soap/envelope/"
xmlns:ser="http://localhost:5000/service">
    <soapenv:Header/>
    <soapenv:Body>
        <ser:list_orders/>
    </soapenv:Body>
</soapenv:Envelope>"""


def fetch_items():
    """Fetch item data from the REST endpoint."""
    print(f"Fetching items from {ITEMS_URL}...")
    response = requests.get(ITEMS_URL, timeout=10)
    response.raise_for_status()
    return response.json()


def fetch_orders_soap():
    """Fetch and parse all order records returned by the SOAP endpoint."""
    print(f"Fetching orders from {ORDERS_SOAP_URL}...")
    response = requests.post(
        ORDERS_SOAP_URL,
        headers={"Content-Type": "text/xml"},
        data=SOAP_XML_PAYLOAD.encode("utf-8"),
        timeout=10,
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)
    namespaces = {
        "soapenv": "http://schemas.xmlsoap.org/soap/envelope/",
        "ser": "http://localhost:5000/service",
    }
    orders_xml = root.findall(".//ser:OrderSchema", namespaces)
    orders = []

    for order_elem in orders_xml:
        def get_text(tag):
            elem = order_elem.find(f"ser:{tag}", namespaces)
            return elem.text.strip() if elem is not None and elem.text else None

        orders.append({
            "id": get_text("id"),
            "sku_id": get_text("sku_id"),
            "sku_name": get_text("sku_name"),
            "quantity": get_text("quantity"),
            "unit_price": get_text("unit_price"),
            "total_price": get_text("total_price"),
            "currency": get_text("currency"),
            "status": get_text("status"),
            "transaction_date": get_text("transaction_date"),
        })

    return orders
