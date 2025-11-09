import re
from typing import Dict, List, Any
from datetime import datetime

class FieldExtractor:
    def extract_all_fields(self, text: str, bank_info: Dict) -> Dict[str, Any]:
        text_upper = text.upper()
        
        return {
            # Account Information
            "account_holder_name": self._extract_account_holder(text),
            "account_number": self._extract_account_number(text),
            "card_number_last4": self._extract_card_last4(text),
            
            # Statement Period
            "statement_date": self._extract_statement_date(text),
            "statement_period": self._extract_statement_period(text),
            "due_date": self._extract_due_date(text),
            
            # Financial Summary
            "total_amount_due": self._extract_total_due(text),
            "minimum_amount_due": self._extract_minimum_due(text),
            "credit_limit": self._extract_credit_limit(text),
            "available_credit": self._extract_available_credit(text),
            "previous_balance": self._extract_previous_balance(text),
            "payments_credits": self._extract_payments_credits(text),
            "purchases_advances": self._extract_purchases_advances(text),
            
            # Rewards and Charges
            "reward_points": self._extract_reward_points(text),
            "late_fee": self._extract_late_fee(text),
            "interest_charges": self._extract_interest_charges(text),
            
            # Transactions
            "transactions": self._extract_transactions(text),
            
            # Additional Fields
            "gst_amount": self._extract_gst(text),
            "fuel_surcharge": self._extract_fuel_surcharge(text)
        }
    
    def _extract_account_holder(self, text: str) -> str:
        patterns = [
            r"Dear\s+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)",
            r"Customer\s+Name[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)",
            r"Cardholder[:\s]+([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)"
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return ""
    
    def _extract_account_number(self, text: str) -> str:
        patterns = [
            r"Account\s+No[:\s]+(\d+)",
            r"Account\s+Number[:\s]+(\d+)",
            r"Card\s+No[:\s]+\d+\s+(\d{4})"
        ]
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        return ""
    
    def _extract_card_last4(self, text: str) -> str:
        match = re.search(r"Card\s+No[:\s]+\d+\s+(\d{4})", text)
        return match.group(1) if match else ""
    
    def _extract_statement_date(self, text: str) -> str:
        date_patterns = [
            r"Statement\s+Date[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"Date[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"Generated\s+on[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})"
        ]
        for pattern in date_patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        return ""
    
    def _extract_total_due(self, text: str) -> str:
        patterns = [
            r"Total\s+Amount\s+Due[^\d]*([\d,]+\.?\d*)",
            r"Total\s+Due[^\d]*([\d,]+\.?\d*)",
            r"Amount\s+Due[^\d]*([\d,]+\.?\d*)"
        ]
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
        return ""
    
    def _extract_transactions(self, text: str) -> List[Dict[str, str]]:
        transactions = []
        lines = text.split('\n')
        
        for i, line in enumerate(lines):
            line = line.strip()
            
            # Skip empty lines
            if not line:
                continue
                
            # Look for date patterns (DD-MM-YYYY, DD/MM/YYYY, or DD Month YYYY)
            date_match = re.search(r'(\d{1,2}[-/]\d{1,2}[-/]\d{2,4})', line)
            if not date_match:
                # Try alternative date format: "03 May 2018"
                date_match = re.search(r'(\d{1,2}\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})', line, re.IGNORECASE)
            
            if date_match:
                date_str = date_match.group(1)
                
                # Look for amount patterns - try different formats
                amount_match = None
                amount_patterns = [
                    r'([\d,]+\.\d{2})\s*$',  # Amount with decimals at end
                    r'\s([\d,]+\.\d{2})\s',  # Amount with decimals in middle
                    r'(\d+)\s*$',  # Whole number amount at end
                    r'\s(\d+)\s',  # Whole number in middle
                ]
                
                for pattern in amount_patterns:
                    amount_match = re.search(pattern, line)
                    if amount_match:
                        break
                
                if amount_match:
                    amount = amount_match.group(1)
                    
                    # Extract description - everything between date and amount
                    date_end = date_match.end()
                    amount_start = amount_match.start()
                    
                    description = ""
                    if amount_start > date_end:
                        description = line[date_end:amount_start].strip()
                    else:
                        # If amount comes before or overlaps, try to extract from context
                        description = self._extract_description_from_context(lines, i, date_str)
                    
                    # Clean up the description
                    description = self._clean_description(description)
                    
                    # Determine transaction type
                    txn_type = self._determine_transaction_type(description, amount, line)
                    
                    transaction = {
                        "date": date_str,
                        "description": description,
                        "amount": amount,
                        "type": txn_type
                    }
                    transactions.append(transaction)
        
        return transactions

    def _extract_description_from_context(self, lines: List[str], current_index: int, date_str: str) -> str:
        """Extract description by looking at surrounding lines"""
        description = ""
        
        # Look at current line (without the date and amount)
        current_line = lines[current_index]
        # Remove date from current line
        current_line_clean = current_line.replace(date_str, "").strip()
        
        # Remove common amount patterns to get description
        current_line_clean = re.sub(r'[\d,]+\.?\d*\s*$', '', current_line_clean).strip()
        
        if current_line_clean:
            description = current_line_clean
        
        # If still no description, look at next line
        if not description and current_index + 1 < len(lines):
            next_line = lines[current_index + 1].strip()
            # Only use next line if it doesn't look like another transaction
            if next_line and not re.search(r'\d{1,2}[-/]\d{1,2}[-/]\d{2,4}', next_line):
                description = next_line
        
        return description

    def _clean_description(self, description: str) -> str:
        """Clean and format the description"""
        if not description:
            return "Transaction"
        
        # Remove extra whitespace
        description = re.sub(r'\s+', ' ', description).strip()
        
        # Remove pipe characters and other table artifacts
        description = description.replace('|', '').strip()
        
        # Remove common noise words but keep meaningful content
        noise_words = ['cr', 'dr', 'debit', 'credit']
        words = description.split()
        filtered_words = []
        
        for word in words:
            clean_word = word.strip(' ,.-')
            if clean_word and clean_word.lower() not in noise_words:
                filtered_words.append(clean_word)
        
        result = ' '.join(filtered_words)
        
        # If description is too short or just numbers, provide generic description
        if len(result) < 2 or (len(result) < 5 and any(c.isdigit() for c in result)):
            return "Payment/Transfer"
        
        return result

    def _determine_transaction_type(self, description: str, amount: str, original_line: str = "") -> str:
        """Determine if transaction is debit or credit based on context"""
        description_lower = description.lower()
        line_lower = original_line.lower()
        
        # Keywords that typically indicate credits
        credit_keywords = ['salary', 'interest', 'refund', 'deposit', 'by transfer', 'credit', 'cr']
        
        # Keywords that typically indicate debits  
        debit_keywords = ['withdrawal', 'payment', 'purchase', 'charge', 'fee', 'debit', 'to transfer', 'dr']
        
        # Check line for explicit indicators first
        if any(keyword in line_lower for keyword in credit_keywords):
            return "CREDIT"
        elif any(keyword in line_lower for keyword in debit_keywords):
            return "DEBIT"
        
        # Then check description
        if any(keyword in description_lower for keyword in credit_keywords):
            return "CREDIT"
        elif any(keyword in description_lower for keyword in debit_keywords):
            return "DEBIT"
        
        # Default based on common patterns
        if 'by' in description_lower:
            return "CREDIT"
        elif 'to' in description_lower:
            return "DEBIT"
        
        # Final fallback
        return "CREDIT" if len(description) < 10 else "DEBIT"
        
    def _extract_minimum_due(self, text: str) -> str:
        match = re.search(r"Minimum\s+Amount\s+Due[^\d]*([\d,]+\.?\d*)", text, re.IGNORECASE)
        return match.group(1) if match else ""
    
    def _extract_credit_limit(self, text: str) -> str:
        match = re.search(r"Credit\s+Limit[^\d]*([\d,]+\.?\d*)", text, re.IGNORECASE)
        return match.group(1) if match else ""
    
    def _extract_available_credit(self, text: str) -> str:
        match = re.search(r"Available\s+Credit\s+Limit[^\d]*([\d,]+\.?\d*)", text, re.IGNORECASE)
        return match.group(1) if match else ""
    
    def _extract_statement_period(self, text: str) -> str:
        match = re.search(r"Statement\s+Period[:\s]+([^\n]+)", text, re.IGNORECASE)
        return match.group(1).strip() if match else ""
    
    def _extract_due_date(self, text: str) -> str:
        patterns = [
        # Standard patterns with different date formats
            r"Due\s+Date[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"Payment\s+Due\s+Date[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"Last\s+Date[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"Pay\s+by[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
        
        # With "DD Month YYYY" format
            r"Due\s+Date[:\s]+(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})",
            r"Payment\s+Due\s+Date[:\s]+(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})",
            r"Last\s+Date[:\s]+(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})",
        
        # Without "Date" keyword
            r"Due\s+on[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"Pay\s+by[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"Pay\s+before[:\s]+(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
        
        # For SBI Card specific format
            r"Payment\s+Due[:\s]+(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})",
        
        # Look for date near "due" keywords
            r"(?:Due|Payment)[^:\n]*?(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
            r"(?:Due|Payment)[^:\n]*?(\d{1,2}\s+(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s+\d{4})"
        ]
    
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return match.group(1)
    
        return ""
    
    def _extract_previous_balance(self, text: str) -> str:
        match = re.search(r"Previous\s+Balance[^\d]*([\d,]+\.?\d*)", text, re.IGNORECASE)
        return match.group(1) if match else ""
    
    def _extract_payments_credits(self, text: str) -> str:
        match = re.search(r"Payments[/\s]*Credits[^\d]*([\d,]+\.?\d*)", text, re.IGNORECASE)
        return match.group(1) if match else ""
    
    def _extract_purchases_advances(self, text: str) -> str:
        match = re.search(r"Purchases[/\s]*Advances[^\d]*([\d,]+\.?\d*)", text, re.IGNORECASE)
        return match.group(1) if match else ""
    
    def _extract_reward_points(self, text: str) -> str:
        match = re.search(r"Reward\s+Points[^\d]*([\d,]+)", text, re.IGNORECASE)
        return match.group(1) if match else ""
    
    def _extract_late_fee(self, text: str) -> str:
        match = re.search(r"Late\s+Fee[^\d]*([\d,]+\.?\d*)", text, re.IGNORECASE)
        return match.group(1) if match else ""
    
    def _extract_interest_charges(self, text: str) -> str:
        match = re.search(r"Interest\s+Charges[^\d]*([\d,]+\.?\d*)", text, re.IGNORECASE)
        return match.group(1) if match else ""
    
    def _extract_gst(self, text: str) -> str:
        match = re.search(r"GST[^\d]*([\d,]+\.?\d*)", text, re.IGNORECASE)
        return match.group(1) if match else ""
    
    def _extract_fuel_surcharge(self, text: str) -> str:
        match = re.search(r"Fuel\s+Surcharge[^\d]*([\d,]+\.?\d*)", text, re.IGNORECASE)
        return match.group(1) if match else ""