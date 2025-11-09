import re
from typing import Dict, Any

class BankDetector:
    def __init__(self):
        self.bank_patterns = {
            "HDFC Bank": [r"HDFC\s*Bank", r"HDFC\s*Credit\s*Card", r"HDFC\s*STATEMENT"],
            "ICICI Bank": [r"ICICI\s*Bank", r"ICICI\s*Credit\s*Card", r"ICICI\s*STATEMENT"],
            "SBI Card": [r"SBI\s*Card", r"State\s*Bank\s*of\s*India", r"SBI\s*CREDIT\s*CARD"],
            "Axis Bank": [r"Axis\s*Bank", r"Axis\s*Credit\s*Card", r"Axis\s*STATEMENT"],
            "Kotak Mahindra Bank": [r"Kotak\s*Mahindra", r"Kotak\s*Bank", r"Kotak\s*Credit\s*Card"],
            "Citibank": [r"Citibank", r"Citi\s*Credit\s*Card", r"Citibank\s*Statement"],
            "Standard Chartered": [r"Standard\s*Chartered", r"SC\s*Credit\s*Card"],
            "HSBC": [r"HSBC", r"HSBC\s*Credit\s*Card", r"HSBC\s*Statement"],
            "American Express": [r"American\s*Express", r"Amex", r"AMEX"],
            "RBL Bank": [r"RBL\s*Bank", r"RBL\s*Credit\s*Card"],
            "Yes Bank": [r"Yes\s*Bank", r"YES\s*BANK", r"Yes\s*Credit\s*Card"],
            "IndusInd Bank": [r"IndusInd\s*Bank", r"IndusInd\s*Credit\s*Card"],
            "SBI Bank": [r"SBI\s*Bank", r"STATE\s*BANK\s*OF\s*INDIA", r"SBIN\d+", r"IFS\s*Code.*SBIN"]
        }
        
        self.document_patterns = {
            "Credit Card Statement": [r"credit\s*card", r"card\s*statement", r"statement\s*of\s*account"],
            "Bank Statement": [r"account\s*statement", r"bank\s*statement", r"statement\s*of\s*account"],
            "Transaction Summary": [r"transaction\s*summary", r"account\s*summary"]
        }
    
    def detect_bank(self, text: str) -> Dict[str, Any]:
        text_upper = text.upper()
        
        # Detect bank
        detected_bank = "Unknown Bank"
        
        for bank_name, patterns in self.bank_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text_upper, re.IGNORECASE):
                    detected_bank = bank_name
                    break
        
        # Detect document type
        doc_type = "Unknown Document"
        for doc_name, patterns in self.document_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text_upper, re.IGNORECASE):
                    doc_type = doc_name
                    break
        
        return {
            "bank_name": detected_bank,
            "document_type": doc_type
        }