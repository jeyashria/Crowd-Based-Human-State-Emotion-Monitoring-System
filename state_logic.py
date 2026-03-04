def infer_state(emotion):
    global neutral_counter

    if emotion in ["Sad", "Angry", "Fear"]:
        neutral_counter = 0
        return "Discomfort"

    if emotion == "Neutral":
        neutral_counter += 1
        if neutral_counter > 30:
            return "Bored"
        return "Focused"

    neutral_counter = 0
    return "Focused"
