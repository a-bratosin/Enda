use axum::{
    extract::{Path, State},
    http::StatusCode,
    response::{Html, IntoResponse},
    routing::{get, post},
    Json, Router,
};
use reqwest::Client;
use serde::{Deserialize, Serialize};
use std::sync::Arc;
use tower_http::services::ServeDir;
use uuid::Uuid;

const PYTHON_API_URL: &str = "http://127.0.0.1:8000";

// --- Data Models ---

#[derive(Deserialize)]
struct FrontendGenerateRequest {
    session_id: String,
    text: String,
    filename: String,
    sample_rate: Option<u32>,
    audio_speed: Option<f32>,
}

#[derive(Serialize)]
struct PythonGenerateRequest {
    session_id: String,
    job_id: String,
    text: String,
    filename: String,
    sample_rate: Option<u32>,
    audio_speed: Option<f32>,
}

#[derive(Serialize)]
struct FrontendGenerateResponse {
    job_id: String,
}

struct AppState {
    http_client: Client,
}

// --- Main Server ---

#[tokio::main]
async fn main() {
    let state = Arc::new(AppState {
        http_client: Client::new(),
    });

    let app = Router::new()
        .route("/", get(serve_index))
        .route("/api/generate", post(handle_generate))
        .route("/api/status/:session_id/:job_id", get(handle_status))
        // Serve the Python output directory statically so the frontend can access the .wav files
        .nest_service("/out", ServeDir::new("../out"))
        .with_state(state);

    let listener = tokio::net::TcpListener::bind("0.0.0.0:3000").await.unwrap();
    println!("Axum server running on http://127.0.0.1:3000");
    axum::serve(listener, app).await.unwrap();
}

// --- Handlers ---

// Generates a new session ID per connection and injects it into the HTML
async fn serve_index() -> Html<String> {
    let session_id = Uuid::new_v4().to_string();
    let html = include_str!("../index.html").replace("{{SESSION_ID}}", &session_id);
    Html(html)
}

// Receives payload from frontend, generates job_id, and forwards to Python
async fn handle_generate(
    State(state): State<Arc<AppState>>,
    Json(payload): Json<FrontendGenerateRequest>,
) -> Result<Json<FrontendGenerateResponse>, StatusCode> {
    let job_id = Uuid::new_v4().to_string();

    let python_request = PythonGenerateRequest {
        session_id: payload.session_id.clone(),
        job_id: job_id.clone(),
        text: payload.text,
        filename: payload.filename,
        sample_rate: payload.sample_rate,
        audio_speed: payload.audio_speed,
    };

    let url = format!("{}/generate/", PYTHON_API_URL);
    let res = state
        .http_client
        .post(&url)
        .json(&python_request)
        .send()
        .await
        .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    if !res.status().is_success() {
        return Err(StatusCode::BAD_GATEWAY);
    }

    Ok(Json(FrontendGenerateResponse { job_id }))
}

// Proxies the status request directly to the Python backend
async fn handle_status(
    State(state): State<Arc<AppState>>,
    Path((session_id, job_id)): Path<(String, String)>,
) -> Result<impl IntoResponse, StatusCode> {
    let url = format!("{}/status/{}/{}", PYTHON_API_URL, session_id, job_id);
    
    let res = state
        .http_client
        .get(&url)
        .send()
        .await
        .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    let status_json: serde_json::Value = res
        .json()
        .await
        .map_err(|_| StatusCode::INTERNAL_SERVER_ERROR)?;

    Ok(Json(status_json))
}
