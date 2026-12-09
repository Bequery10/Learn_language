import tesserocr

# Reuses a single API instance for maximum speed
with tesserocr.PyTessBaseAPI() as api:
    api.SetImageFile("clean_image.png")
    print(api.GetUTF8Text().strip())
