"""Validate the match metadata saved with a recording."""
PRESETS = {"11v11": (100,64), "9v9": (80,50), "7v7": (60,40)}


def validate(data):
    format = data.get("format","11v11")
    if format not in PRESETS:
        raise ValueError("Choose 11v11, 9v9 or 7v7")
    length,width = PRESETS[format]
    result = {"format":format}
    for key in ("team_a","team_b","kit_a","kit_b"):
        value = data.get(key,"")
        if not isinstance(value,str) or len(value)>80:
            raise ValueError("Team and kit names must be at most 80 characters")
        result[key] = value.strip()
    result["length"] = float(data.get("length",length))
    result["width"] = float(data.get("width",width))
    if not 30 <= result["length"] <= 130 or not 20 <= result["width"] <= 100:
        raise ValueError("Pitch dimensions are outside the supported range")
    result["half"] = int(data.get("half",1))
    if result["half"] not in (1,2):
        raise ValueError("Choose first or second half")
    return result
