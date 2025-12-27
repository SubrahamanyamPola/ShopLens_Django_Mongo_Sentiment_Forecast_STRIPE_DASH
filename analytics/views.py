from django.shortcuts import render
from orders.models import OrderItem, Order
from utils.forecasting import forecast_series
from collections import defaultdict
import datetime as dt

def sales_forecast(request):
    # aggregate monthly sales amount
    sums = defaultdict(float)
    for oi in OrderItem.objects.select_related("order").all():
        if oi.order and oi.order.created_at:
            key = oi.order.created_at.strftime("%Y-%m-01")
            sums[key] += float(oi.price) * oi.quantity
    hist = sorted(sums.items())
    fc = forecast_series(hist, periods=6, freq="MS") if hist else []
    return render(request, "analytics/forecast.html", {"history": hist, "forecast": fc})
