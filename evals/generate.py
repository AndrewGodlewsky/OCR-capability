"""Generate fictional source documents and truth before running any extractor."""

import json
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


def field(title, kind="string", **extra):
    return {"type": kind, "title": title, "description": f"Printed {title.lower()}.", **extra}


def closed(properties):
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def example(kind="invoice", rows=3):
    shared = {"currency": field("Currency"), "totalAmount": field("Grand Total", "number")}
    if kind == "invoice":
        props = {
            "invoiceNumber": field("Invoice Number"),
            "invoiceDate": field("Invoice Date", format="date"),
            "supplier": closed({"name": field("Supplier Name")}),
            **shared,
        }
        truth = {
            "invoiceNumber": "INV-00042",
            "invoiceDate": "2026-11-18",
            "supplier": {"name": "Harbor Parts Co."},
            "currency": "USD",
            "totalAmount": rows * 30,
        }
    elif kind == "packing-list":
        props = {
            "packingListNumber": field("Packing List Number"),
            "shipTo": field("Ship To"),
            "packageCount": field("Package Count", "integer"),
        }
        truth = {
            "packingListNumber": "PK-00271",
            "shipTo": "Westport Warehouse",
            "packageCount": rows,
        }
    else:
        props = {
            "shipmentNumber": field("Shipment Number"),
            "carrier": field("Carrier"),
            "grossWeight": field("Gross Weight", "number"),
            "weightUnit": field("Weight Unit"),
        }
        truth = {
            "shipmentNumber": "SHP-09172",
            "carrier": "Seabird Freight",
            "grossWeight": 125.5,
            "weightUnit": "kg",
        }
    item = closed(
        {
            "sku": field("SKU"),
            "description": field("Description"),
            "quantity": field("Quantity", "integer"),
            "unitPrice": field("Unit Price", "number"),
            "lineTotal": field("Line Total", "number"),
        }
    )
    props["lineItems"] = {
        "type": "array",
        "title": "Line Items",
        "description": "Every printed item row, in order.",
        "maxItems": 1000,
        "items": item,
    }
    truth["lineItems"] = [
        {
            "sku": f"A-{i % 3:02d}",
            "description": f"Steel bracket type {i + 1}",
            "quantity": 2,
            "unitPrice": 15,
            "lineTotal": 30,
        }
        for i in range(rows)
    ]
    return closed(props), truth


def make_pdf(path, schema, truth, extra_lines=(), variant="native"):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    c = canvas.Canvas(str(path), pagesize=letter, invariant=1)
    c.setTitle("Fictional document for extraction testing")
    xcols = [42, 116, 330, 403, 485]

    def header():
        c.setFillColor(colors.HexColor("#153d4b"))
        c.setFont("Helvetica-Bold", 18)
        c.drawString(42, 748, "HARBOR / document laboratory")
        c.setFont("Helvetica", 9)
        c.drawString(42, 728, "SYNTHETIC TEST DOCUMENT - NOT A REAL TRANSACTION")
        c.setFillColor(colors.black)

    def table_header(y):
        c.setFillColor(colors.HexColor("#e4edef"))
        c.rect(38, y - 7, 535, 24, fill=1, stroke=0)
        c.setFillColor(colors.black)
        c.setFont("Helvetica-Bold", 10)
        for x, title in zip(xcols, ["SKU", "Description", "Quantity", "Unit Price", "Line Total"]):
            c.drawString(x, y, title)

    header()
    y = 691

    def values(node, obj):
        for key, spec in node["properties"].items():
            if key not in obj or spec["type"] == "array":
                continue
            if spec["type"] == "object":
                yield from values(spec, obj[key])
            else:
                yield f"{spec['title']}: {obj[key]}"

    c.setFont("Helvetica", 11)
    for line in [*values(schema, truth), *extra_lines]:
        c.drawString(42, y, line)
        y -= 23
    y -= 25
    table_header(y)
    y -= 29
    for row in truth.get("lineItems", []):
        if y < 65:
            c.showPage()
            header()
            y = 685
            table_header(y)
            y -= 29
        c.setFont("Helvetica", 10)
        for x, v in zip(xcols, row.values()):
            c.drawString(x, y, str(v))
        c.setStrokeColor(colors.HexColor("#cedbdd"))
        c.line(38, y - 8, 573, y - 8)
        y -= 25
    c.save()
    if variant != "native":
        import pypdfium2 as pdfium

        doc = pdfium.PdfDocument(str(path))
        images = []
        for page in doc:
            bitmap = page.render(scale=2.5)
            images.append(bitmap.to_pil().copy())
            bitmap.close()
            page.close()
        doc.close()
        c = canvas.Canvas(str(path), pagesize=letter, invariant=1)
        for im in images:
            if variant == "mixed":
                # Native header over raster body reproduces the important routing edge case.
                c.setFont("Helvetica", 9)
                c.drawString(42, 770, "Native routing header - image content below")
                c.drawImage(ImageReader(im), 0, 0, width=612, height=752)
            else:
                c.drawImage(ImageReader(im), 0, 0, width=612, height=792)
            c.showPage()
        c.save()


def generate(root=Path("examples")):
    manifest = []
    for kind in ["invoice", "packing-list", "shipping-document"]:
        schema, truth = example(kind)
        (root / "schemas").mkdir(parents=True, exist_ok=True)
        (root / "truth").mkdir(parents=True, exist_ok=True)
        (root / "schemas" / f"{kind}.json").write_text(json.dumps(schema, indent=2) + "\n")
        (root / "truth" / f"{kind}.json").write_text(json.dumps(truth, indent=2) + "\n")
        for variant in ["native", "scanned", "mixed"]:
            name = f"{kind}-{variant}.pdf"
            make_pdf(root / "pdfs" / name, schema, truth, variant=variant)
            manifest.append(
                {
                    "pdf": f"pdfs/{name}",
                    "schema": f"schemas/{kind}.json",
                    "truth": f"truth/{kind}.json",
                    "variant": variant,
                }
            )
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")


if __name__ == "__main__":
    generate()
