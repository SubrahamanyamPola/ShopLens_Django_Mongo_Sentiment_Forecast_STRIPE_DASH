import csv
from django.http import HttpResponse

def queryset_to_csv_response(qs, filename: str, columns: list[str]):
    """
    qs: Django queryset
    columns: list of field lookups, e.g. "user__username"
    """
    resp = HttpResponse(content_type="text/csv")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(resp)
    writer.writerow(columns)
    for obj in qs.select_related():
        row = []
        for col in columns:
            val = obj
            for part in col.split("__"):
                val = getattr(val, part) if val is not None else ""
            row.append(val)
        writer.writerow(row)
    return resp
