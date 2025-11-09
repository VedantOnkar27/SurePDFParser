from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
import pandas as pd
import os
import tempfile
from parsers.base_parser import UniversalBankParser
import uvicorn

app = FastAPI(title="Universal Bank Statement Parser")

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

parser = UniversalBankParser()

@app.post("/api/parse-statement")
async def parse_bank_statement(file: UploadFile = File(...)):
    try:
        if not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")
        
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as temp_file:
            content = await file.read()
            temp_file.write(content)
            temp_path = temp_file.name
        
        result = parser.parse_statement(temp_path)
        os.unlink(temp_path)
        
        return {
            "success": True,
            "data": result,
            "bank_detected": result.get("bank_name", "Unknown"),
            "document_type": result.get("document_type", "Statement")
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")

@app.post("/api/export-csv")
async def export_to_csv(data: dict):
    try:
        transactions = data.get("transactions", [])
        if transactions:
            df = pd.DataFrame(transactions)
            temp_dir = tempfile.gettempdir()
            csv_path = os.path.join(temp_dir, "bank_statement_export.csv")
            df.to_csv(csv_path, index=False)
            return FileResponse(csv_path, media_type='text/csv', filename="bank_statement_export.csv")
        else:
            raise HTTPException(status_code=400, detail="No transactions to export")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error exporting CSV: {str(e)}")

@app.post("/api/export-excel")
async def export_to_excel(data: dict):
    try:
        temp_dir = tempfile.gettempdir()
        excel_path = os.path.join(temp_dir, "bank_statement_export.xlsx")
        
        with pd.ExcelWriter(excel_path, engine='openpyxl') as writer:
            transactions = data.get("transactions", [])
            if transactions:
                df_transactions = pd.DataFrame(transactions)
                df_transactions.to_excel(writer, sheet_name='Transactions', index=False)
            
            summary_data = {k: [v] for k, v in data.items() if k != "transactions" and v}
            if summary_data:
                df_summary = pd.DataFrame(summary_data)
                df_summary.to_excel(writer, sheet_name='Summary', index=False)
        
        return FileResponse(
            excel_path, 
            media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            filename="bank_statement_export.xlsx"
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error exporting Excel: {str(e)}")

@app.get("/")
async def root():
    return {"message": "Universal Bank Statement Parser API"}

@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "Bank Statement Parser API"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)