use serde_json::{json, Value};
use std::io::{Read, Write};
use std::net::{TcpStream, ToSocketAddrs};
use std::time::Duration;

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct ClientError(pub String);

impl std::fmt::Display for ClientError {
    fn fmt(&self, f: &mut std::fmt::Formatter<'_>) -> std::fmt::Result {
        f.write_str(&self.0)
    }
}

/// Lesende Inferenz gegen einen Modell-Endpoint.
pub trait LlmClient {
    fn endpoint(&self) -> &str;
    fn generate(&self, model: &str, prompt: &str) -> Result<String, ClientError>;
    fn embed(&self, model: &str, input: &str) -> Result<Vec<f32>, ClientError>;
}

/// Duenner Ollama-Client: nur /api/generate und /api/embed, nur http, HTTP/1.0 ohne Streaming.
pub struct OllamaClient {
    endpoint: String,
    timeout: Duration,
}

impl OllamaClient {
    pub fn new(endpoint: &str, timeout: Duration) -> Self {
        Self {
            endpoint: endpoint.trim_end_matches('/').to_string(),
            timeout,
        }
    }

    fn post(&self, path: &str, body: &Value) -> Result<Value, ClientError> {
        let err = |e: &dyn std::fmt::Display| ClientError(e.to_string());
        let authority = self
            .endpoint
            .strip_prefix("http://")
            .ok_or_else(|| ClientError("only http endpoints supported".into()))?;
        let addr = authority
            .to_socket_addrs()
            .map_err(|e| err(&e))?
            .next()
            .ok_or_else(|| ClientError("unresolvable endpoint".into()))?;
        let mut s = TcpStream::connect_timeout(&addr, self.timeout).map_err(|e| err(&e))?;
        s.set_read_timeout(Some(self.timeout))
            .map_err(|e| err(&e))?;
        s.set_write_timeout(Some(self.timeout))
            .map_err(|e| err(&e))?;
        let body = body.to_string();
        let req = format!(
            "POST {path} HTTP/1.0\r\nHost: {authority}\r\nContent-Type: application/json\r\nContent-Length: {}\r\n\r\n{body}",
            body.len()
        );
        s.write_all(req.as_bytes()).map_err(|e| err(&e))?;
        let mut raw = Vec::new();
        s.read_to_end(&mut raw).map_err(|e| err(&e))?;
        let text = String::from_utf8_lossy(&raw);
        let (head, payload) = text
            .split_once("\r\n\r\n")
            .ok_or_else(|| ClientError("malformed response".into()))?;
        if !head.lines().next().unwrap_or("").contains(" 200") {
            return Err(ClientError(format!(
                "http status: {}",
                head.lines().next().unwrap_or("")
            )));
        }
        serde_json::from_str(payload).map_err(|e| err(&e))
    }
}

impl LlmClient for OllamaClient {
    fn endpoint(&self) -> &str {
        &self.endpoint
    }

    fn generate(&self, model: &str, prompt: &str) -> Result<String, ClientError> {
        let v = self.post(
            "/api/generate",
            &json!({"model": model, "prompt": prompt, "stream": false, "think": false,
                    "options": {"num_predict": 64, "temperature": 0, "seed": 0}}),
        )?;
        v["response"]
            .as_str()
            .map(str::to_string)
            .ok_or_else(|| ClientError("missing response field".into()))
    }

    fn embed(&self, model: &str, input: &str) -> Result<Vec<f32>, ClientError> {
        let v = self.post("/api/embed", &json!({"model": model, "input": input}))?;
        v["embeddings"][0]
            .as_array()
            .map(|a| {
                a.iter()
                    .filter_map(|x| x.as_f64())
                    .map(|x| x as f32)
                    .collect()
            })
            .ok_or_else(|| ClientError("missing embeddings field".into()))
    }
}
