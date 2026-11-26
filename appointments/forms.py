import datetime as dt

from django import forms


class BookingForm(forms.Form):
    reason = forms.CharField(
        max_length=255,
        required=False,
        label="Reason for visit (optional)",
        widget=forms.Textarea(attrs={"rows": 2}),
    )


class ReportRangeForm(forms.Form):
    MAX_DAYS = 92

    date_from = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))
    date_to = forms.DateField(widget=forms.DateInput(attrs={"type": "date"}))

    def clean(self):
        cleaned = super().clean()
        start, end = cleaned.get("date_from"), cleaned.get("date_to")
        if start and end:
            if end < start:
                raise forms.ValidationError("End date is before start date.")
            if (end - start) > dt.timedelta(days=self.MAX_DAYS):
                raise forms.ValidationError(f"Pick a range of {self.MAX_DAYS} days or less.")
        return cleaned
