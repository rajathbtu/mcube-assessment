import re
from datetime import datetime
from typing import List, Dict
import pdfplumber
import pytesseract
from PIL import Image
import cv2
import numpy as np
import pdf2image
import PyPDF2

class DocumentParser:
    def extract_text_from_pdf(self, path: str, scanned: bool = False) -> str:
        if scanned:
            pages = pdf2image.convert_from_path(path)
            text = ""
            for page in pages:
                img = cv2.cvtColor(np.array(page), cv2.COLOR_RGB2GRAY)
                img = cv2.medianBlur(img, 3)
                text += pytesseract.image_to_string(img, config="--psm 6") + "\n"
            return text
        try:
            text = ""
            with pdfplumber.open(path) as pdf:
                for p in pdf.pages:
                    text += p.extract_text() or ""
            return text
        except Exception:
            try:
                reader = PyPDF2.PdfReader(path)
                return "".join(p.extract_text() or "" for p in reader.pages)
            except Exception:
                return ""

    def extract_structured_data(self, text: str, fn: str) -> List[Dict]:
        recs = []
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        prop = "Unknown Property"
        for l in lines:
            if "malibu bay" in l.lower():
                prop = "Malibu Bay"
            if re.search(r"\d{2}-\d{3}", l):   # Any row with unit number
                r = self._parse(l, prop, fn)
                if r:
                    recs.append(r)
        return recs

    def _parse(self, line: str, prop: str, fn: str) -> Dict:
        # This regex is simple: capture 2 digits, a dash, 3 digits, e.g. 01-101
        unit_m = re.search(r"\b\d{2}-\d{3}\b", line)
        unit = unit_m.group() if unit_m else ""

        # Find the first MBL code (simple word match)
        utype_m = re.search(r"\bMBL[A-Z0-9]+\b", line)
        utype = utype_m.group() if utype_m else ""

        # Find the first 3-4 digit number > 500 (for sqft)
        sqft_m = re.search(r"\b([5-9]\d{2,3})\b", line)
        sqft = int(sqft_m.group(1)) if sqft_m else 0

        # Find rent or amount like 1,511.00
        rent_m = re.search(r"([0-9,]+\.00)", line)
        rent = float(rent_m.group(1).replace(",", "")) if rent_m else 0.0

        # Find the first "Lastname, Firstname" pattern or the word 'VACANT'
        name_m = re.search(r"[A-Za-z]+,\s*[A-Za-z]+", line)
        tenant = name_m.group() if name_m else ("VACANT" if "vacant" in line.lower() else "")

        # Extract up to 4 date patterns (could be lease_start, lease_end, move_in, move_out)
        all_dates = re.findall(r"\d{1,2}/\d{1,2}/\d{4}", line)
        lease_start = all_dates[0] if len(all_dates) > 0 else None
        lease_end = all_dates[1] if len(all_dates) > 1 else None
        move_in = all_dates[2] if len(all_dates) > 2 else None
        move_out = all_dates[3] if len(all_dates) > 3 else None

        if unit and utype:
            return {
                "unit": unit,
                "unit_type": utype,
                "area_sqft": sqft,
                "tenant_name": tenant,
                "rent": rent,
                "total_amount": rent,
                "lease_start": lease_start,
                "lease_end": lease_end,
                "move_in_date": move_in,
                "move_out_date": move_out,
                "property_name": prop,
                "source_file": fn,
                "extracted_at": datetime.now().isoformat(),
            }
        return None
