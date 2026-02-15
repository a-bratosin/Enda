
# 3️⃣ Initalize a pipeline
from kokoro import KPipeline
from IPython.display import display, Audio
import soundfile as sf
import torch
from  uuid import uuid4


print("[Python server] loaded libraries")

def tts_pipeline(output_folder, input_text, input_filename=None, sample_rate=24000, audio_speed=1):
    
    if input_filename is None:
        output_file = output_folder + f"/output_{uuid4()}.wav"
    else:
        output_file = output_folder + f"/output_{input_filename}.wav"
    
    pipeline = KPipeline(lang_code='a')
    generator = pipeline(
        text, voice='af_heart', # <= change voice here
        speed=audio_speed, split_pattern=r'\n\n'
    )
    with sf.SoundFile(output_file, mode='w', samplerate=sample_rate, channels=1) as file:
        for i, (gs, ps, audio) in enumerate(generator):
            print(i)  # i => index
            print(gs) # gs => graphemes/text
            print(ps) # ps => phonemes
            display(Audio(data=audio, rate=24000, autoplay=i==0))
            file.write(audio)


with open("soviet_icecream.txt", 'r', encoding="utf-8") as f:
    text = f.read()
    
    tts_pipeline("./", text, "soviet_icecream")