use adc_core::audit::sign::Ed25519Verifier;
use adc_core::audit::verify::{verify_chain, VerifyError};
use std::path::PathBuf;
use std::process::ExitCode;

const USAGE: &str =
    "usage: adc-core verify --db <audit.db> (--pubkey <hex> | --pubkey-file <path>)";

fn arg(args: &[String], name: &str) -> Option<String> {
    args.iter()
        .position(|a| a == name)
        .and_then(|i| args.get(i + 1))
        .cloned()
}

fn verify(args: &[String]) -> ExitCode {
    let (Some(db), pk) = (arg(args, "--db"), arg(args, "--pubkey")) else {
        eprintln!("{USAGE}");
        return ExitCode::from(2);
    };
    let pk =
        pk.or_else(|| arg(args, "--pubkey-file").and_then(|p| std::fs::read_to_string(p).ok()));
    let Some(verifier) = pk.as_deref().and_then(Ed25519Verifier::from_hex) else {
        eprintln!("invalid or missing public key\n{USAGE}");
        return ExitCode::from(2);
    };
    match verify_chain(&PathBuf::from(db), &verifier) {
        Ok(n) => {
            println!("OK: {n} entries verified");
            ExitCode::SUCCESS
        }
        Err(VerifyError::Db(e)) => {
            eprintln!("ERROR: {e}");
            ExitCode::from(2)
        }
        Err(e) => {
            eprintln!("TAMPERED: {e}");
            ExitCode::from(1)
        }
    }
}

fn main() -> ExitCode {
    let args: Vec<String> = std::env::args().skip(1).collect();
    match args.first().map(String::as_str) {
        Some("verify") => verify(&args),
        _ => {
            eprintln!("{USAGE}");
            ExitCode::from(2)
        }
    }
}
