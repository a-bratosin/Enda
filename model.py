from kokoro import KPipeline
from IPython.display import display, Audio
import soundfile as sf
from  uuid import uuid4
from fastapi import FastAPI
from pydantic import BaseModel
from pathlib import Path

print("[Python server] loaded libraries")


base_output_folder = Path("./out/")

def tts_pipeline(output_folder, input_text, input_filename=None, sample_rate=None, audio_speed=None):
    
    if input_filename is None:
        output_file = output_folder / f"output_{uuid4()}.wav"
    else:
        output_file = output_folder / f"output_{input_filename}.wav"
    
    if sample_rate is None:
        sample_rate = 24000
    
    if audio_speed is None:
        audio_speed = 1

    pipeline = KPipeline(lang_code='a')
    generator = pipeline(
        input_text, voice='af_heart', # <= change voice here
        speed=audio_speed, split_pattern=r'\n\n'
    )
    with sf.SoundFile(output_file, mode='w', samplerate=sample_rate, channels=1) as file:
        for i, (gs, ps, audio) in enumerate(generator):
            print(i)  # i => index
            print(gs) # gs => graphemes/text
            print(ps) # ps => phonemes
            display(Audio(data=audio, rate=24000, autoplay=i==0))
            file.write(audio)
    
    return output_file

# class for the request body
class Request(BaseModel):
    session_id: str
    text: str
    filename: str
    sample_rate: int | None = None
    audio_speed: float | None = None

app = FastAPI()

@app.post("/generate/")
async def generate_audio(request: Request):
    request_dict = request.model_dump()

    session_output_folder = base_output_folder / f"{request_dict["session_id"]}"
    session_output_folder.mkdir(parents=True, exist_ok=True)

    output_file_path = tts_pipeline(session_output_folder, request_dict["text"], request_dict["filename"], request_dict["sample_rate"], request_dict["audio_speed"])

    response = {}
    response["session_id"] = request_dict["session_id"]
    response["output_path"] = output_file_path

    return response

