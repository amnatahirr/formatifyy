# Trained models (Drive)

Bari model files git mein nahi hain. Download karne ka tareeqa:

1. Zip download karein: https://drive.google.com/file/d/1q91CGl56C3COHVQuua_J2vOMSOeesGzp/view?usp=sharing
2. Repo ke root (formatifyy) mein extract karein. Yeh files banni chahiyen:
   - brain/ml/models/image_rel_v1.joblib   (image relevance, git mein bhi hai)
   - brain/ml/models/para_rel_v1/          (paragraph relevance, poora folder: 6 files)
3. Zip check karne ke liye SHA256:
   20349FC422F8FCDBA0178A25AE5D16BA8A8C5CFDFDC70B547C58FCEE67A900BB
   (PowerShell: Get-FileHash formatify_models.zip)

Image relevance ko Tesseract program chahiye (Windows: UB-Mannheim build).
Image relevance local mode: $env:ENGINE = "local"
