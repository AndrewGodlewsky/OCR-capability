"""Preassigned fictional layout families; never use public benchmark labels for fitting."""

import argparse
import hashlib
import json
from pathlib import Path

import pypdfium2 as pdfium
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen.canvas import Canvas


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def generate_corpus(out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=False)
    cases = []
    for group in range(12):
        family = ("invoice", "packing_list", "shipping_document")[group % 3]
        split = "train" if group < 6 else "calibration" if group < 9 else "test"
        for variant in range(4):
            identifier = f"fictional-{group:02}-{variant}"
            case_dir = out / identifier
            case_dir.mkdir()
            schema = {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "document_number": {
                        "type": "string",
                        "description": "Primary document number, not customer reference",
                    },
                    "sender": {
                        "type": "string",
                        "description": "Company issuing or sending the document",
                    },
                    "recipient": {
                        "type": "string",
                        "description": "Company receiving the goods or invoice",
                    },
                    "purchase_order": {
                        "type": "string",
                        "description": "Purchase order number; null if absent",
                    },
                    "items": {
                        "type": "array",
                        "maxItems": 100,
                        "items": {
                            "type": "object",
                            "additionalProperties": False,
                            "properties": {
                                "sku": {"type": "string"},
                                "description": {"type": "string"},
                                "quantity": {"type": "integer"},
                                "unit_price": {"type": "number"},
                            },
                        },
                    },
                    "total": {
                        "type": "number",
                        "description": "Document grand total, not subtotal or amount paid",
                    },
                },
            }
            rows = [
                {
                    "sku": f"P-{group + 10}{i}",
                    "description": name,
                    "quantity": i + variant + 1,
                    "unit_price": 11.25 + i * 4,
                }
                for i, name in enumerate(("Steel brackets", "Cable ties", "Seal rings"))
            ]
            if variant == 2:
                rows.append(dict(rows[1]))
            subtotal = sum(r["quantity"] * r["unit_price"] for r in rows)
            truth = {
                "document_number": f"DOC-{group:02}{variant}-703",
                "sender": f"Harbor {group} Manufacturing",
                "recipient": f"Orchard {variant} Distribution",
                "purchase_order": None if variant == 3 else f"PO-{group:02}{variant}-814",
                "items": rows,
                "total": round(subtotal + 7.5, 2),
            }
            pdf = case_dir / "document.pdf"
            canvas = Canvas(str(pdf), pagesize=(612, 792), invariant=1)
            x = 30 + (group // 3) * 9
            y = 752 - (group // 3) * 14
            canvas.setFont("Helvetica-Bold", 17)
            canvas.drawString(x, y, family.replace("_", " ").upper())
            canvas.setFont("Helvetica", 10)
            lines = [
                f"Document number: {truth['document_number']}",
                f"Customer reference: REF-{group}{variant}-703",
            ]
            parties = [f"Sender: {truth['sender']}", f"Recipient: {truth['recipient']}"]
            if group % 2:
                parties.reverse()
            lines += parties
            if truth["purchase_order"]:
                lines.append(f"Purchase order: {truth['purchase_order']}")
            else:
                lines.append("Purchase order: not provided")
            lines += ["All addresses and companies in this document are fictional."]
            for line in lines:
                y -= 24
                canvas.drawString(x, y, line)
            y -= 38
            columns = [x, x + 90, x + 300, x + 370]
            for col, label in zip(
                columns, ("SKU", "Description", "Quantity", "Unit price"), strict=True
            ):
                canvas.drawString(col, y, label)
            for row in rows:
                y -= 28
                for col, val in zip(columns, row.values(), strict=True):
                    canvas.drawString(col, y, str(val))
            y -= 44
            for label, val in (
                ("Subtotal", subtotal),
                ("Freight", 7.5),
                ("Grand total", truth["total"]),
                ("Amount paid", 0),
            ):
                canvas.drawString(x + 300, y, f"{label}: {val:.2f}")
                y -= 23
            canvas.save()
            if variant in (1, 3):
                with pdfium.PdfDocument(pdf) as doc:
                    page = doc[0]
                    bitmap = page.render(scale=1.25 if variant == 3 else 2)
                    image = bitmap.to_pil().copy().convert("L")
                    bitmap.close()
                    page.close()
                canvas = Canvas(str(pdf), pagesize=(612, 792), invariant=1)
                canvas.drawImage(ImageReader(image), 0, 0, 612, 792)
                canvas.save()
            write(case_dir / "schema.json", schema)
            write(case_dir / "truth.json", truth)
            cases.append(
                {
                    "id": identifier,
                    "group": f"layout-{group:02}",
                    "split": split,
                    "family": family,
                    "variant": variant,
                    "file": f"{identifier}/document.pdf",
                    "schema": schema,
                    "truth": truth,
                    "pdf_sha256": digest(pdf),
                    "truth_sha256": digest(case_dir / "truth.json"),
                    "schema_sha256": digest(case_dir / "schema.json"),
                }
            )
    manifest = {
        "version": "fictional-v1",
        "purpose": "Synthetic calibration feasibility; not production validation",
        "cases": cases,
    }
    write(out / "manifest.json", manifest)
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    generate_corpus(parser.parse_args().out)
