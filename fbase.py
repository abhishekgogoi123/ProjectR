import firebase_admin
from firebase_admin import credentials, firestore
from google.api_core import exceptions as google_exceptions

if not firebase_admin._apps:
    cred = credentials.Certificate("firebase_key/gwallet-180a9-firebase-adminsdk-fbsvc-c1fbf88538.json")
    firebase_admin.initialize_app(cred)

db = firestore.client()


def normalize_receipt(raw_data):
    """Standardize the structure of receipts."""
    receipt = {
        "type_of_purchase": raw_data.get("type_of_purchase", "Retail"),
        "establishment_name": raw_data.get("establishment_name", "Unknown Store"),
        "date": raw_data.get("date", ""),
        "total": raw_data.get("total", 0),
        "items": [],
    }

    for item in raw_data.get("items", []):
        receipt["items"].append({
            "name": item.get("item_name") or item.get("name", "Unknown"),  # Check both fields
            "price": item.get("price", 0),
            "quantity": item.get("quantity", 1),
        })
    return receipt

def insert_data(receipt_data, user_id):
    """Save a new receipt to Firestore."""
    try:
        receipt = normalize_receipt(receipt_data)
        doc_ref = db.collection("receipts").add({
            "user_sub": user_id,
            "type_of_purchase": receipt["type_of_purchase"],
            "establishment_name": receipt["establishment_name"],
            "date": receipt["date"],
            "total": receipt["total"],
            "created_at": firestore.SERVER_TIMESTAMP,
        })[1]
        receipt_id = doc_ref.id

        for item in receipt["items"]:
            db.collection("receipts").document(receipt_id).collection("items").add(item)

        print(f"Receipt saved to Firestore: {receipt_id}")
        return receipt_id
    except Exception as e:
        print("Error saving to Firebase:", e)
        return None


# def get_all_receipts():
#     """Fetch all receipts + their items from Firestore."""
#     receipts_ref = db.collection("receipts").order_by("created_at", direction=firestore.Query.DESCENDING)
#     docs = receipts_ref.stream()
#     receipts = []

#     for doc in docs:
#         data = doc.to_dict()
#         items_ref = db.collection("receipts").document(doc.id).collection("items")
#         items = [i.to_dict() for i in items_ref.stream()]
#         data["items"] = items
#         data["id"] = doc.id
#         receipts.append(data)

#     return receipts
def get_all_receipts(user_id):
    """Fetch all receipts + their items from Firestore."""
    # Try the indexed query first (once index is created)
    receipts_ref = (
        db.collection("receipts")
        .where("user_sub", "==", user_id)
        .order_by("created_at", direction=firestore.Query.DESCENDING)
    )
    
    receipts = []
    use_fallback = False
    
    try:
        docs = receipts_ref.stream()
        # Force query execution by trying to get first item
        docs_list = list(docs)
        docs = iter(docs_list)
    except google_exceptions.FailedPrecondition as e:
        # Fallback: fetch without ordering, then sort in Python
        # This works immediately while the index is being created
        if "index" in str(e).lower():
            use_fallback = True
            receipts_ref = (
                db.collection("receipts")
                .where("user_sub", "==", user_id)
            )
            docs = receipts_ref.stream()
        else:
            raise
    except Exception as e:
        # For any other exception, check if it's index-related
        if "index" in str(e).lower() or "FailedPrecondition" in str(type(e).__name__):
            use_fallback = True
            receipts_ref = (
                db.collection("receipts")
                .where("user_sub", "==", user_id)
            )
            docs = receipts_ref.stream()
        else:
            raise

    for doc in docs:
        data = doc.to_dict()
        items_ref = db.collection("receipts").document(doc.id).collection("items")
        
        # Map item_name to name for consistency
        items = []
        for i in items_ref.stream():
            item_data = i.to_dict()
            items.append({
                "name": item_data.get("item_name", item_data.get("name", "Unknown")),
                "price": item_data.get("price", 0),
                "quantity": item_data.get("quantity", 1)
            })
        
        data["items"] = items
        data["id"] = doc.id
        receipts.append(data)

    # Sort by created_at in Python if we used the fallback query
    if use_fallback:
        def get_sort_key(receipt):
            created_at = receipt.get("created_at")
            if created_at is None:
                return 0
            # Handle Firestore Timestamp objects and datetime objects
            if hasattr(created_at, 'timestamp'):
                return created_at.timestamp()
            # Handle numeric timestamps
            try:
                return float(created_at)
            except (ValueError, TypeError):
                return 0
        
        receipts.sort(key=get_sort_key, reverse=True)

    return receipts