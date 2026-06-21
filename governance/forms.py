from django import forms


class CSVUploadForm(forms.Form):
    csv_file = forms.FileField(
        label="Archivo CSV de descarte agroindustrial",
        widget=forms.ClearableFileInput(attrs={"accept": ".csv"}),
    )

    def clean_csv_file(self):
        file = self.cleaned_data["csv_file"]
        if not file.name.lower().endswith(".csv"):
            raise forms.ValidationError("Solo se aceptan archivos .csv en esta versión.")
        if file.size > 15 * 1024 * 1024:
            raise forms.ValidationError("El archivo supera el límite de 15 MB.")
        return file
