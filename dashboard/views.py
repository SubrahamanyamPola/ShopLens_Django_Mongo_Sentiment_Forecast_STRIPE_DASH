from django.shortcuts import render
from django.contrib.admin.views.decorators import staff_member_required
from utils.mongo import get_mongo
from datetime import datetime

@staff_member_required
def mongo_admin(request):
    db = get_mongo()
    counts = {}
    for coll in ["users","categories","products","reviews","orders","order_items","addresses"]:
        counts[coll] = db[coll].count_documents({})
    # orders by status
    pipeline = [ {"$group": {"_id": "$status", "count": {"$sum": 1}}} ]
    status_data = list(db["orders"].aggregate(pipeline))
    # monthly sales (sum of order_items price*qty joined via app side)
    # For demo, compute monthly total from 'orders' total_amount
    pipeline2 = [
        {"$project": {"month": {"$substr": ["$created_at", 0, 7]}, "total_amount": 1}},
        {"$group": {"_id": "$month", "sum": {"$sum": "$total_amount"}}},
        {"$sort": {"_id": 1}}
    ]
    monthly = list(db["orders"].aggregate(pipeline2))
    return render(request, "dashboard/mongo_admin.html", {
        "counts": counts,
        "status_data": status_data,
        "monthly": monthly,
    })
