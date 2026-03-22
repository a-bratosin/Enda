from kokoro import KPipeline
from IPython.display import display, Audio
import soundfile as sf
from  uuid import uuid4
from fastapi import FastAPI, BackgroundTasks
from pydantic import BaseModel
from pathlib import Path

print("[Python server] loaded libraries")

base_output_folder = Path("./out/")
pipeline = KPipeline(lang_code='a')


# class for the initial request body
class Request(BaseModel):
    session_id: str
    job_id: str
    text: str
    filename: str
    sample_rate: int | None = None
    audio_speed: float | None = None

# class for the progress request body
class JobStatus(BaseModel):
    status: str
    progress: int = 0
    total_chunks: int = 0
    processed_chunks: int = 0
    output_path: str | None = None
    

def tts_task(output_folder, input_text, input_filename=None, sample_rate=None, audio_speed=None):
    
    if sample_rate is None:
        sample_rate = 24000
    
    if audio_speed is None:
        audio_speed = 1

    if input_filename is None:
        output_file = output_folder / f"output_{uuid4()}.wav"
    else:
        output_file = output_folder / f"output_{input_filename}.wav"
    
    status_file = output_folder / "status.json"
    # the number of chunks is used to estimate progress
    input_text = input_text.strip() # Remove leading/trailing whitespace first
    if input_text:
        total_chunks = input_text.count('\n\n') + 1
    else:
        total_chunks = 0

    # initialize current status object
    current_status = JobStatus(
        status="processing", 
        total_chunks=total_chunks,
        processed_chunks=0,
        progress=0
    )

    status_file.write_text(current_status.model_dump_json())

    try:
        generator = pipeline(
            input_text, voice='af_heart', # <= change voice here
            speed=audio_speed, split_pattern=r'\n\n'
        )

        with sf.SoundFile(output_file, mode='w', samplerate=sample_rate, channels=1) as file:
            for i, (gs, ps, audio) in enumerate(generator):
                current_status.processed_chunks = i + 1

                if total_chunks > 0:
                    current_status.progress = min(int((current_status.processed_chunks / total_chunks) * 100), 99)
                else:
                    current_status.progress = 0
                

                status_file.write_text(current_status.model_dump_json())

                file.write(audio)
        
        current_status.status = "complete"
        current_status.progress = 100
        current_status.output_path = output_file.name # Path object value
        status_file.write_text(current_status.model_dump_json())

    except Exception as e:
        current_status.status = "error"
        print(f"Error in TTS task: {e}")
        status_file.write_text(current_status.model_dump_json())




app = FastAPI()


@app.post("/generate/")
async def generate_audio(request: Request, background_tasks: BackgroundTasks):
    job_folder = base_output_folder / request.session_id / request.job_id
    job_folder.mkdir(parents=True, exist_ok=True)

    # Offload to background task
    background_tasks.add_task(
        tts_task,
        output_folder = job_folder,
        input_text = request.text,
        input_filename = request.filename,
        sample_rate = request.sample_rate,
        audio_speed = request.audio_speed
    )

    return {
        "session_id": request.session_id,
        "job_id": request.job_id
    }

@app.get("/status/{session_id}/{job_id}", response_model=JobStatus)
async def check_status(session_id: str, job_id: str):
    status_file = base_output_folder / session_id / job_id / "status.json"

    if not status_file.exists():
        return JobStatus(status="not_found")

    try:
        content = status_file.read_text()
        return JobStatus.model_validate_json(content)
    except Exception:
        return JobStatus(status="error_reading_file")