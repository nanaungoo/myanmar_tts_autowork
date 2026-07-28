from langdetect import detect

def get_script(char):
    # Simple block check for demo
    if '\u1000' <= char <= '\u109F': return 'myanmar'
    if '\u4E00' <= char <= '\u9FFF': return 'chinese'
    if '\u0E00' <= char <= '\u0E7F': return 'thai'
    if ('a' <= char.lower() <= 'z') or (char in ' .!?,;:'): return 'latin'
    return 'other'

def segment_text(text):
    if not text: return []
    
    segments = []
    current_text = text[0]
    current_script = get_script(text[0])
    
    for char in text[1:]:
        script = get_script(char)
        if script == current_script and script != 'other':
            current_text += char
        else:
            segments.append((current_text.strip(), current_script))
            current_text = char
            current_script = script
    segments.append((current_text.strip(), current_script))
    
    # Filter out empty or space-only segments
    return [s for s in segments if s[0] and not s[0].isspace()]

if __name__ == "__main__":
    test_cases = [
        "Hello world",
        "မင်္ဂလာပါ",
        "Hello world. မင်္ဂလာပါ",
        "你好",
        "สวัสดี"
    ]
    
    for case in test_cases:
        print(f"Original: {case}")
        print(f"Segments: {segment_text(case)}\n")
