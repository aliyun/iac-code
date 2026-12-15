fn main() -> Result<(), Box<dyn std::error::Error>> {
    let protoc = protoc_bin_vendored::protoc_bin_path()?;
    std::env::set_var("PROTOC", protoc);

    tonic_build::configure()
        .file_descriptor_set_path(
            std::path::PathBuf::from(std::env::var("OUT_DIR")?).join("a2a_descriptor.bin"),
        )
        .build_client(true)
        .build_server(true)
        .compile_protos(&["proto/a2a_jsonrpc.proto", "proto/a2a.proto"], &["proto"])?;
    println!("cargo:rerun-if-changed=proto/a2a_jsonrpc.proto");
    println!("cargo:rerun-if-changed=proto/a2a.proto");
    Ok(())
}
