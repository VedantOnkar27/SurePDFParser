import pdfplumber
import re
from typing import Dict, List, Any
from .bank_detector import BankDetector
from .field_extractors import FieldExtractor

class UniversalBankParser:
    def __init__(self):
        self.bank_detector = BankDetector()
        self.field_extractor = FieldExtractor()
    
    def parse_statement(self, pdf_path: str) -> Dict[str, Any]:
        try:
            # Extract text from PDF
            text = self._extract_text_from_pdf(pdf_path)
            
            if not text.strip():
                return {"error": "No text could be extracted from PDF", "bank_name": "Unknown", "document_type": "Unknown"}
            
            # Detect bank and document type
            bank_info = self.bank_detector.detect_bank(text)
            
            # Extract all possible fields
            extracted_data = self.field_extractor.extract_all_fields(text, bank_info)
            
            return {
                **extracted_data,
                "bank_name": bank_info.get("bank_name", "Unknown"),
                "document_type": bank_info.get("document_type", "Statement")
            }
            
        except Exception as e:
            return {"error": str(e), "bank_name": "Unknown", "document_type": "Unknown"}
    
    def _extract_text_from_pdf(self, pdf_path: str) -> str:
        text = ""
        try:
            with pdfplumber.open(pdf_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
        except Exception as e:
            raise Exception(f"Failed to extract text from PDF: {str(e)}")
        return text