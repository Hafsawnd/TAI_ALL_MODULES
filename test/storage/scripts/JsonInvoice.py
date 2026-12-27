import json
import random
import sys
import time

def main():

    id_user = "sys.argv[1]"
    file_path = "sys.argv[1]" 
    file_name = "sys.argv[1]"


    invoice_info = {
        'id_user' : id_user,
        'path' : file_path,
        'fileName' : file_name,
        'supplier_name' : "supplier_name_test",
        'numero_invoice' : "inv" + str(int(time.time())),
        'ICE' : "tststststststst",
        'amount' : str(random.randint(10000, 100000)),
        'designation' : "designation_test",
        'currency' : "EUR",
        'status' : "pending",
        'date_invoice' : "2024-01-01"
    }
    
    print(json.dumps(invoice_info))

if __name__ == "__main__":
    main()