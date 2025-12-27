from django import forms
from .models import Review

class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ["rating", "text"]
        widgets = {
            "rating": forms.NumberInput(attrs={"min":1,"max":5,"class":"form-control"}),
            "text": forms.Textarea(attrs={"rows":3,"class":"form-control"})
        }
